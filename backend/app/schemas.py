from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=64)


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class UserOut(BaseModel):
    id: int
    username: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    title: str | None = None


class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=255)


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    reasoning: str = ""
    model: str = ""
    thinking: int = 0
    web_search: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatIn(BaseModel):
    conversation_id: int | None = None
    content: str = Field(min_length=1)
    model: str = "flash"
    thinking: bool = False
    web_search: bool = False


class ModelInfo(BaseModel):
    id: str
    name: str
    desc: str
    supports_thinking: bool


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""


SearchResultList = list[SearchResult]
ChatRole = Literal["user", "assistant"]
