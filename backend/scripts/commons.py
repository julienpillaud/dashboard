from pathlib import Path

import httpx2

from app.core.context import Context
from app.core.settings import Settings
from app.infrastructure.mongo.resource import MongoResource
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory

project_path = Path(__file__).parents[1]


def get_settings(database: str) -> Settings:
    return Settings(_env_file=project_path / ".env", mongo_database=database)


async def get_context(database: str) -> Context:
    settings = get_settings(database=database)
    http_client = httpx2.AsyncClient(timeout=settings.http_client_timeout)
    resource = await MongoResource.from_settings(settings)
    return Context(
        uow=MongoUnitOfWork(resource),
        tactill_factory=TactillClientFactory(http_client=http_client),
        http_client=http_client,
    )
