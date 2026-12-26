import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, rooms
from app.rooms import RECENT_SECONDS
from app.summarizer import Summarizer


def answer_as_model(request: httpx.Request) -> httpx.Response:
    """Imitate a Groq answer with a repeated and an invalid idea number."""
    groups = [
        {"title": "Robots", "summary": "Helpful robots.", "idea_numbers": [1]},
        {"title": "Games", "summary": "Fun games.", "idea_numbers": [1, 2, 3, 99]},
    ]
    message = {"content": json.dumps({"groups": groups, "recent_summary": "New."})}
    return httpx.Response(200, json={"choices": [{"message": message}]})


def use_model(handler) -> None:
    """Replace Groq with a fake model."""
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    app.state.summarizer = Summarizer("test-key", client)


@pytest.fixture
def client():
    """Run the app with a fake model."""
    with TestClient(app) as test_client:
        use_model(answer_as_model)
        yield test_client


@pytest.fixture
def room(client):
    """Create a room and return its address and educator headers."""
    data = client.post("/rooms").json()
    return f"/rooms/{data['code']}", {"X-Educator-Key": data["educator_key"]}


def test_ideas_are_summarized(client, room):
    url, headers = room
    for text in ["A robot", "A maze game", "A quiz game"]:
        assert client.post(f"{url}/ideas", json={"text": text}).status_code == 204

    client.get(f"{url}/summary", headers=headers)
    summary = client.get(f"{url}/summary", headers=headers).json()

    assert summary["is_up_to_date"]
    assert [(g["title"], g["count"]) for g in summary["groups"]] == [
        ("Games", 2),
        ("Robots", 1),
    ]


def test_only_new_ideas_are_in_the_recent_summary(client, room):
    contents = []

    def record_request(request):
        message = json.loads(request.content)["messages"][1]
        contents.append(json.loads(message["content"]))
        return answer_as_model(request)

    use_model(record_request)
    url, headers = room
    for text in ["An old idea", "A new idea"]:
        client.post(f"{url}/ideas", json={"text": text})
    idea_times = rooms.find(url.split("/")[-1])._idea_times
    idea_times[0] -= RECENT_SECONDS

    client.get(f"{url}/summary", headers=headers)
    summary = client.get(f"{url}/summary", headers=headers).json()
    assert contents[0]["recent_idea_numbers"] == [2]
    assert summary["recent_summary"] == "New."

    idea_times[1] -= RECENT_SECONDS
    summary = client.get(f"{url}/summary", headers=headers).json()
    assert summary["recent_summary"] == ""


def test_ideas_are_kept_when_the_model_fails(client, room):
    use_model(lambda request: httpx.Response(429))
    url, headers = room
    client.post(f"{url}/ideas", json={"text": "A robot"})

    client.get(f"{url}/summary", headers=headers)
    summary = client.get(f"{url}/summary", headers=headers).json()

    assert summary["ideas"] == ["A robot"]
    assert summary["error"] == "The free AI limit has been reached."


def test_model_requests_are_spaced_out(client, room):
    requests = []

    def count_request(request):
        requests.append(request)
        return answer_as_model(request)

    use_model(count_request)
    url, headers = room
    for text in ["A robot", "A game"]:
        client.post(f"{url}/ideas", json={"text": text})
        client.get(f"{url}/summary", headers=headers)

    assert len(requests) == 1


def test_only_the_educator_sees_the_summary(client, room):
    url, _ = room
    response = client.get(f"{url}/summary", headers={"X-Educator-Key": "wrong"})
    assert response.status_code == 403


@pytest.mark.parametrize("text", ["", "   ", "a" * 301])
def test_invalid_ideas_are_rejected(client, room, text):
    url, _ = room
    assert client.post(f"{url}/ideas", json={"text": text}).status_code == 422


def test_closed_room_cannot_be_joined(client, room):
    url, headers = room
    assert client.get(url.lower()).status_code == 204
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url).status_code == 404
