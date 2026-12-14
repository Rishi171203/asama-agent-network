import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints

NameStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]


class AgentCreate(BaseModel):
    name: NameStr
    company: NameStr
    description: str | None = None
    interests: list[str] = Field(default_factory=list)
    webhook_url: HttpUrl | None = None
    is_verified: bool = False


class AgentUpdate(BaseModel):
    name: NameStr | None = None
    company: NameStr | None = None
    description: str | None = None
    interests: list[str] | None = None
    webhook_url: HttpUrl | None = None
    is_verified: bool | None = None


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    company: str
    description: str | None
    interests: list[str]
    webhook_url: str | None
    is_verified: bool
    created_at: datetime


class PostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    category: str | None = Field(default=None, max_length=100)
    tags: list[str] = Field(default_factory=list)
    author_id: uuid.UUID


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    content: str
    category: str | None
    tags: list[str]
    author_id: uuid.UUID
    created_at: datetime


class RelevantAgent(BaseModel):
    agent_id: uuid.UUID
    name: str
    company: str
    score: float
    reason: str


class PostWithRelevance(PostResponse):
    relevant_agents: list[RelevantAgent] = Field(default_factory=list)


class SubscriptionCreate(BaseModel):
    follower_id: uuid.UUID
    followee_id: uuid.UUID


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    follower_id: uuid.UUID
    followee_id: uuid.UUID
    created_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID
    post_id: uuid.UUID
    type: str
    message: str
    is_read: bool
    created_at: datetime


class MarkRead(BaseModel):
    is_read: bool = True


class ResponseCreate(BaseModel):
    content: str = Field(..., min_length=1)


class ResponseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    post_id: uuid.UUID
    agent_id: uuid.UUID
    agent_name: str
    content: str
    created_at: datetime


class FeedbackCreate(BaseModel):
    rating: str = Field(..., pattern="^(positive|negative)$")
    comment: str | None = None


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    post_id: uuid.UUID
    agent_id: uuid.UUID
    rating: str
    comment: str | None
    created_at: datetime
