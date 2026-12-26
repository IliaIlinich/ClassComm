from typing import Annotated

from pydantic import BaseModel, StringConstraints


class IdeaRequest(BaseModel):
    """An idea sent by a child."""

    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
    ]


class RoomCreated(BaseModel):
    """The details an educator needs to run a room."""

    code: str
    educator_key: str


class IdeaGroup(BaseModel):
    """A group of similar ideas."""

    title: str
    summary: str
    count: int


class Summary(BaseModel):
    """The model's summary of a room's ideas."""

    groups: list[IdeaGroup] = []
    recent_summary: str = ""


class RoomSummary(BaseModel):
    """Everything shown on the educator's screen."""

    ideas: list[str]
    groups: list[IdeaGroup]
    recent_summary: str
    is_up_to_date: bool
    error: str
