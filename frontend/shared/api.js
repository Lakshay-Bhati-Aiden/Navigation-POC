// Shared helper: calls the backend API and turns every failure into an Error.
// FastAPI serves both the pages and the API, so paths like "/api/records"
// go to the same server: no CORS setup needed, and cookies are sent automatically.

async function apiRequest(path, method = "GET", body) {
  const options = { method };
  if (body !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch (networkError) {
    throw new Error("Cannot reach the server. Is Uvicorn running?");
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(readErrorMessage(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

function readErrorMessage(data, status) {
  if (data && typeof data.detail === "string") return data.detail;
  if (data && Array.isArray(data.detail)) return data.detail.map((e) => e.msg).join("; ");
  return `Request failed (${status})`;
}
