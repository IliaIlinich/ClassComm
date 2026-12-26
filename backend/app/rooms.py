import secrets
import time

from app.models import RoomSummary, Summary
from app.summarizer import Summarizer, SummaryError

CODE_CHARACTERS = "BCDFGHJKMNPQRSTVWXYZ23456789"  # No vowels or lookalikes.
CODE_LENGTH = 5
MAX_IDEAS = 500
MAX_ROOMS = 100
RECENT_SECONDS = 5 * 60
ROOM_LIFETIME_SECONDS = 2 * 60 * 60


class RoomLimitError(Exception):
    """Raised when a room or the server is full."""


class Room:
    """A classroom that collects ideas and their latest summary."""

    def __init__(self, code: str) -> None:
        self.code = code
        self.educator_key = secrets.token_urlsafe(24)
        self._ideas: list[str] = []
        self._idea_times: list[float] = []
        self._summary = Summary()
        self._summarized_count = 0
        self._error = ""
        self._last_used_at = time.monotonic()

    @property
    def has_new_ideas(self) -> bool:
        """Check whether some ideas are not summarized yet."""
        return len(self._ideas) > self._summarized_count

    @property
    def is_expired(self) -> bool:
        """Check whether the room has been unused for too long."""
        return time.monotonic() - self._last_used_at > ROOM_LIFETIME_SECONDS

    def mark_used(self) -> None:
        """Keep the room open for longer."""
        self._last_used_at = time.monotonic()

    def is_educator(self, key: str) -> bool:
        """Check the educator's secret key."""
        return secrets.compare_digest(key.encode(), self.educator_key.encode())

    def add_idea(self, text: str) -> None:
        """Store a new idea."""
        if len(self._ideas) >= MAX_IDEAS:
            raise RoomLimitError("This room is full.")
        self._ideas.append(text)
        self._idea_times.append(time.monotonic())

    def get_summary(self) -> RoomSummary:
        """Return the data for the educator's screen."""
        has_recent_ideas = self._count_recent(self._summarized_count) > 0
        return RoomSummary(
            ideas=self._ideas,
            groups=self._summary.groups,
            recent_summary=self._summary.recent_summary if has_recent_ideas else "",
            is_up_to_date=not self.has_new_ideas,
            error=self._error,
        )

    async def update_summary(self, summarizer: Summarizer) -> None:
        """Summarize the ideas, keeping the old summary if it fails."""
        ideas = self._ideas.copy()
        try:
            self._summary = await summarizer.summarize(
                ideas, self._count_recent(len(ideas))
            )
            self._summarized_count = len(ideas)
            self._error = ""
        except SummaryError as error:
            self._error = str(error)

    def _count_recent(self, total: int) -> int:
        """Count the recent ideas among the first ones in the room."""
        oldest = time.monotonic() - RECENT_SECONDS
        return sum(sent_at > oldest for sent_at in self._idea_times[:total])


class RoomManager:
    """Creates, finds and removes rooms kept in memory."""

    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}

    def create(self) -> Room:
        """Create a room with an unused code."""
        self._remove_expired()
        if len(self._rooms) >= MAX_ROOMS:
            raise RoomLimitError("Too many rooms are open. Please try again later.")
        code = self._generate_code()
        while code in self._rooms:
            code = self._generate_code()
        self._rooms[code] = Room(code)
        return self._rooms[code]

    def find(self, code: str) -> Room | None:
        """Find an open room by its code."""
        self._remove_expired()
        room = self._rooms.get(code.upper())
        if room:
            room.mark_used()
        return room

    def close(self, room: Room) -> None:
        """Delete a room and all of its ideas."""
        self._rooms.pop(room.code, None)

    def _remove_expired(self) -> None:
        """Delete rooms that are no longer used."""
        self._rooms = {
            code: room for code, room in self._rooms.items() if not room.is_expired
        }

    @staticmethod
    def _generate_code() -> str:
        """Generate a random code that is easy to read."""
        return "".join(secrets.choice(CODE_CHARACTERS) for _ in range(CODE_LENGTH))
