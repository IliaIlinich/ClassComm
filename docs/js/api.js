/** An error returned by the server. */
class ApiError extends Error {
  /** Store the message and HTTP status. */
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

/** Talks to the Python server. */
class RoomApi {
  /** Store the server address. */
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
  }

  /** Wake the server, which sleeps when nobody uses it. */
  wakeUp() {
    return this.request("/health");
  }

  /** Create a room. */
  createRoom() {
    return this.request("/rooms", { method: "POST" });
  }

  /** Check that a room exists. */
  checkRoom(code) {
    return this.request(this.roomPath(code));
  }

  /** Send a child's idea. */
  sendIdea(code, text) {
    return this.request(`${this.roomPath(code)}/ideas`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
  }

  /** Get the summary for the educator. */
  getSummary(room) {
    return this.request(`${this.roomPath(room.code)}/summary`, {
      headers: { "X-Educator-Key": room.educator_key },
    });
  }

  /** Close a room and delete its ideas. */
  closeRoom(room) {
    return this.request(this.roomPath(room.code), {
      method: "DELETE",
      headers: { "X-Educator-Key": room.educator_key },
    });
  }

  /** Build the path of a room. */
  roomPath(code) {
    return `/rooms/${encodeURIComponent(code)}`;
  }

  /** Send a request and return its JSON answer. */
  async request(path, options = {}) {
    let response;
    try {
      response = await fetch(this.baseUrl + path, options);
    } catch {
      throw new ApiError("We cannot reach the server. Please try again.", 0);
    }
    if (response.status === 204) {
      return null;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const message = typeof data.detail === "string" ? data.detail : "Something went wrong.";
      throw new ApiError(message, response.status);
    }
    return data;
  }
}
