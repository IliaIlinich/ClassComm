// The address of the Python server. Change the Render address to your own.
const API_URL = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://localhost:8000"
  : "https://classcomm-api.onrender.com";
