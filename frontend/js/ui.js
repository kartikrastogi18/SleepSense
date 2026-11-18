// Shared UI helpers: formatting, small components, chart theming, local storage.
import { t } from "./i18n.js";

export const CLASSES = ["None", "Insomnia", "Sleep Apnea"];

// Reading a label always returns it in the current language
const translated = (obj) => new Proxy(obj, { get: (o, k) => (o[k] === undefined ? undefined : t(o[k])) });

export const CLASS_LABEL = translated({ None: "No disorder", Insomnia: "Insomnia", "Sleep Apnea": "Sleep Apnea" });

export const FEATURE_LABEL = translated({
  Gender: "Gender", Age: "Age", Occupation: "Occupation", "Sleep Duration": "Sleep duration",
  "Quality of Sleep": "Sleep quality", "Physical Activity Level": "Physical activity",
  "Stress Level": "Stress level", "BMI Category": "BMI category", "Systolic BP": "Systolic BP",
  "Diastolic BP": "Diastolic BP", "Heart Rate": "Heart rate", "Daily Steps": "Daily steps",
});

// " hrs" -> " घंटे" (keeps the leading space)
export const unit = (u = "") => (u.trim() ? (u.startsWith(" ") ? " " : "") + t(u.trim()) : u);

export const FIELD_FORMAT = {
  sleep_duration: (v) => Number(v).toFixed(1),
  daily_steps: (v) => Number(v).toLocaleString("en-IN"),
};

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export const pct = (p, d = 1) => `${(p * 100).toFixed(d)}%`;
export const classKey = (c) => `c-${c.replace(/\s+/g, "-")}`;

export function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
export const classColor = (c) => cssVar({ None: "--none", Insomnia: "--insomnia", "Sleep Apnea": "--apnea" }[c] || "--primary");

// ---------- toast ----------
let toastTimer;
export function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2800);
}

// ---------- forms ----------
const NUMERIC = new Set(["age", "sleep_duration", "sleep_quality", "activity", "stress",
  "systolic", "diastolic", "heart_rate", "daily_steps"]);

export function readForm(form) {
  const data = {};
  for (const el of form.elements) {
    if (!el.name) continue;
    data[el.name] = NUMERIC.has(el.name) ? Number(el.value) : el.value;
  }
  return data;
}

export function fillForm(form, data) {
  for (const [k, v] of Object.entries(data)) {
    const el = form.elements.namedItem(k);
    if (el) el.value = v;
  }
  syncOutputs(form);
}

// Shows the current value next to each slider
export function syncOutputs(root) {
  $$("output[data-for]", root).forEach((out) => {
    const input = root.querySelector(`[name="${out.dataset.for}"]`);
    if (!input) return;
    const fmt = FIELD_FORMAT[input.name] || ((v) => v);
    out.textContent = fmt(input.value) + unit(out.dataset.unit);
  });
}

export function bindOutputs(root) {
  root.addEventListener("input", (e) => { if (e.target.type === "range") syncOutputs(root); });
  syncOutputs(root);
}

// ---------- small components ----------
export function barRows(items) {
  // items: [{label, value (0..1), text, color}]
  return `<div class="bars">${items.map((it) => `
    <div class="bar-row">
      <span>${esc(it.label)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(0, Math.min(1, it.value)) * 100}%;--c:${it.color || "var(--primary)"}"></div></div>
      <span class="num">${esc(it.text)}</span>
    </div>`).join("")}</div>`;
}

export function scoreRing(score, label) {
  const r = 52, c = 2 * Math.PI * r;
  const color = score >= 80 ? "var(--good)" : score >= 65 ? "var(--primary)" : score >= 50 ? "var(--insomnia)" : "var(--bad)";
  return `
    <div class="ring" style="--rc:${color}" title="Sleep Health Score">
      <svg viewBox="0 0 120 120"><circle class="track" cx="60" cy="60" r="${r}" fill="none" stroke-width="11"/>
        <circle class="value" cx="60" cy="60" r="${r}" fill="none" stroke-width="11"
          stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - score / 100)}"/></svg>
      <div class="label"><b>${score}</b><span>${esc(label)}</span></div>
    </div>`;
}

export function statCard(k, v, s = "") {
  return `<div class="stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div>${s ? `<div class="s">${esc(s)}</div>` : ""}</div>`;
}

export function setBusy(btn, busy, text) {
  if (busy) {
    btn.dataset.label = btn.innerHTML;
    btn.innerHTML = `<span class="spinner"></span><span>${esc(text || "Working...")}</span>`;
    btn.disabled = true;
  } else {
    btn.innerHTML = btn.dataset.label || btn.innerHTML;
    btn.disabled = false;
  }
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ---------- charts ----------
const charts = new Map();

export function renderChart(canvasId, config) {
  charts.get(canvasId)?.destroy();
  const canvas = document.getElementById(canvasId);
  if (!canvas || !window.Chart) return null;
  const text = cssVar("--muted");
  const grid = cssVar("--border");
  Chart.defaults.color = text;
  Chart.defaults.borderColor = grid;
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  config.options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 500 },
    ...config.options,
  };
  const chart = new Chart(canvas, config);
  charts.set(canvasId, chart);
  return chart;
}

export const redrawAll = () => charts.forEach((ch) => ch.update());

// ---------- local storage (per-browser conveniences) ----------
export const store = {
  get(key, fallback = null) {
    try { const v = localStorage.getItem("sleepsense." + key); return v ? JSON.parse(v) : fallback; } catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem("sleepsense." + key, JSON.stringify(value)); } catch { /* storage unavailable */ }
  },
};

export const today = () => {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
