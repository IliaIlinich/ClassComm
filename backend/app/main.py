import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import IdeaRequest, RoomCreated, RoomSummary
from app.rooms import Room, RoomLimitError, RoomManager
from app.summarizer import Summarizer


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Share one HTTP client while the server is running."""
    async with httpx.AsyncClient() as client:
        app.state.summarizer = Summarizer(os.getenv("GROQ_API_KEY", ""), client)
        yield


app = FastAPI(title="ClassComm", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("ALLOWED_ORIGIN", "http://localhost:5500")],
    allow_methods=["*"],
    allow_headers=["*"],
)
rooms = RoomManager()


async def get_room(code: str) -> Room:
    """Find a room or return a 404 error."""
    room = rooms.find(code)
    if room is None:
        raise HTTPException(404, "We could not find this room.")
    return room


async def get_educator_room(
    room: Annotated[Room, Depends(get_room)],
    x_educator_key: Annotated[str, Header()],
) -> Room:
    """Find a room and check that the educator owns it."""
    if not room.is_educator(x_educator_key):
        raise HTTPException(403, "Only the educator can do this.")
    return room


@app.get("/health")
async def check_health() -> dict[str, str]:
    """Show that the server is awake."""
    return {"status": "ok"}


@app.post("/rooms", status_code=201)
async def create_room() -> RoomCreated:
    """Create a room for an educator."""
    try:
        room = rooms.create()
    except RoomLimitError as error:
        raise HTTPException(503, str(error)) from error
    return RoomCreated(code=room.code, educator_key=room.educator_key)


@app.get("/rooms/{code}", status_code=204)
async def check_room(room: Annotated[Room, Depends(get_room)]) -> None:
    """Check that a room exists before a child joins."""


@app.post("/rooms/{code}/ideas", status_code=204)
async def add_idea(
    idea: IdeaRequest, room: Annotated[Room, Depends(get_room)]
) -> None:
    """Add a child's idea to a room."""
    try:
        room.add_idea(idea.text)
    except RoomLimitError as error:
        raise HTTPException(409, str(error)) from error


@app.get("/rooms/{code}/summary")
async def get_summary(
    room: Annotated[Room, Depends(get_educator_room)],
    background_tasks: BackgroundTasks,
) -> RoomSummary:
    """Return the current summary and refresh it when needed."""
    summarizer = app.state.summarizer
    if room.has_new_ideas and summarizer.try_reserve():
        background_tasks.add_task(room.update_summary, summarizer)
    return room.get_summary()


@app.delete("/rooms/{code}", status_code=204)
async def close_room(room: Annotated[Room, Depends(get_educator_room)]) -> None:
    """Close a room and delete its ideas."""
    rooms.close(room)
