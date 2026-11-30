/** Typed Fetch API client for Meri Yojana Saathi backend. */

async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),
  startCall: (payload) => request("/api/call/start", { method: "POST", body: JSON.stringify(payload) }),
  sendTurn: (payload) => request("/api/call/turn", { method: "POST", body: JSON.stringify(payload) }),
  sendDtmf: (payload) => request("/api/call/dtmf", { method: "POST", body: JSON.stringify(payload) }),
  dropCall: (sessionId) => request("/api/call/drop", { method: "POST", body: JSON.stringify({ session_id: sessionId }) }),
  resumeCall: (phoneNumber) => request("/api/call/resume", { method: "POST", body: JSON.stringify({ phone_number: phoneNumber }) }),
  deleteData: (sessionId) => request("/api/call/delete-data", { method: "POST", body: JSON.stringify({ session_id: sessionId }) }),
  testConnector: (connector) => request("/api/connectors/test", { method: "POST", body: JSON.stringify({ connector }) }),
};
