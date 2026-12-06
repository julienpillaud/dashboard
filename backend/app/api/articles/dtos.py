from pydantic import BaseModel


class ArticleColorDTO(BaseModel):
    code: str
    label: str


class ArticleTasteDTO(BaseModel):
    code: str
    label: str
