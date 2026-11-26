// Thin wrapper around fetch() for the SleepSense backend.
const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(BASE + path, options);
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") msg = body.detail;
      else if (Array.isArray(body.detail)) {
        // Pydantic validation errors -> readable message
        msg = body.detail.map((d) => {
          const field = (d.loc || []).filter((x) => x !== "body" && x !== "person").join(".");
          return (field ? `${field}: ` : "") + d.msg.replace(/^Value error, /, "");
        }).join("; ");
      }
    } catch { /* not JSON */ }
    throw new Error(msg);
  }
  if (res.status === 204) return null;
  const type = res.headers.get("content-type") || "";
  return type.includes("application/json") ? res.json() : res.blob();
}

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  meta: () => request("/meta"),
  model: () => request("/model"),
  insights: () => request("/insights"),
  predict: (person, explain = true) => request(`/predict?explain=${explain}`, json("POST", person)),
  report: (person) => request("/report", json("POST", person)),
  screening: (answers) => request("/screening", json("POST", answers)),
  batch: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request("/predict/batch", { method: "POST", body: fd });
  },
  diaryList: () => request("/diary"),
  diaryAdd: (entry) => request("/diary", json("POST", entry)),
  diaryDelete: (id) => request(`/diary/${id}`, { method: "DELETE" }),
  consultAI: (payload) => request("/ai-consultant", json("POST", payload)),
};
