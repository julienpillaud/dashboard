import datetime
import itertools
import uuid
from collections import defaultdict

from cleanstack import EntityId

from app.domain.articles.entities.articles import Article
from app.domain.categories.entities import Category, LabelFormat
from app.domain.categories.use_cases import get_categories
from app.domain.context import ContextProtocol
from app.domain.exceptions import NotFoundError
from app.domain.labels.entities import (
    ArticleQuantity,
    Label,
    LabelBatch,
    LabelBatchInput,
    LabelBatchResult,
    LabelExclusion,
    LabelExclusionReason,
    LabelSheet,
    ResolvedArticle,
)
from app.domain.stores.entities import Store


async def get_label_batches(context: ContextProtocol, /) -> list[LabelBatch]:
    return await context.label_batch_repository.get_all()


async def get_label_batch(
    context: ContextProtocol,
    /,
    batch_id: EntityId,
) -> LabelBatch:
    label_batch = await context.label_batch_repository.get_by_id(batch_id)
    if not label_batch:
        raise NotFoundError("Label batch not found")

    return label_batch


async def create_label_batch(
    context: ContextProtocol,
    /,
    data: LabelBatchInput,
) -> LabelBatchResult:
    store = await context.store_repository.get_by_id(data.store_id)
    if not store:
        raise NotFoundError("Store not found")

    categories = await get_categories(context)
    articles = await context.article_repository.get_by_ids(
        [item.article_id for item in data.items]
    )

    included, excluded = resolve_items(
        items=data.items,
        articles=articles,
        categories=categories,
    )
    articles_by_format = split_by_format(included)

    sheets = []
    for label_format, items in articles_by_format.items():
        labels = build_labels(items, store=store)
        chunks = itertools.batched(labels, label_format.capacity, strict=False)
        for chunk in chunks:
            sheets.append(LabelSheet(label_format=label_format, labels=chunk))

    label_batch = LabelBatch(
        id=uuid.uuid7(),
        store_id=store.id,
        store_name=store.name,
        created_at=datetime.datetime.now(datetime.UTC),
        sheets=sheets,
    )
    await context.label_batch_repository.save(label_batch)
    return LabelBatchResult(
        batch=label_batch,
        excluded=excluded,
    )


def resolve_items(
    items: list[ArticleQuantity],
    articles: list[Article],
    categories: list[Category],
) -> tuple[list[ResolvedArticle], list[LabelExclusion]]:
    included = []
    excluded = []
    articles_map = {article.id: article for article in articles}
    categories_map = {category.name: category for category in categories}

    for item in items:
        article = articles_map.get(item.article_id)
        if not article:
            excluded.append(
                LabelExclusion(
                    article_id=item.article_id,
                    article_name=None,
                    reason=LabelExclusionReason.ARTICLE_NOT_FOUND,
                )
            )
            continue

        category = categories_map.get(article.category)
        if not category:
            excluded.append(
                LabelExclusion(
                    article_id=article.id,
                    article_name=article.name,
                    reason=LabelExclusionReason.CATEGORY_NOT_FOUND,
                )
            )
            continue

        included.append(
            ResolvedArticle(
                article=article,
                quantity=item.quantity,
                label_format=category.label_format,
            )
        )

    return included, excluded


def split_by_format(
    items: list[ResolvedArticle],
    /,
) -> dict[LabelFormat, list[ResolvedArticle]]:
    result: defaultdict[LabelFormat, list[ResolvedArticle]] = defaultdict(list)
    for item in items:
        result[item.label_format].append(item)

    return result


def build_labels(items: list[ResolvedArticle], /, store: Store) -> list[Label]:
    labels = []
    for item in items:
        article = item.article
        price = article.store_mapping[str(store.id)].pos.price
        for _ in range(item.quantity):
            labels.append(
                Label(
                    article_id=article.id,
                    name=article.name,
                    price=price,
                    details=article.details,
                )
            )
    return labels
