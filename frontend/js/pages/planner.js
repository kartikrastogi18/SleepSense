// Bedtime planner: sleep happens in ~90-minute cycles. Waking at the end of a
// cycle (light sleep) feels easier than waking in the middle of deep sleep.
// Bedtime = wake-up time - (cycles x 90 min) - time needed to fall asleep.
import { $, downloadBlob, esc, store, toast } from "../ui.js";
import { t } from "../i18n.js";

const CYCLE = 90;
const OPTIONS = [
  { cycles: 6, tag: "Most rest", tone: "good" },
  { cycles: 5, tag: "Recommended", tone: "good" },
  { cycles: 4, tag: "Minimum, only if you must", tone: "warn" },
];

// Evening routine, in minutes before bedtime
const ROUTINE = [
  { before: 8 * 60, icon: "&#9749;", title: "Last tea, coffee or energy drink", text: "Caffeine keeps working for 6 hours or more." },
  { before: 3 * 60, icon: "&#127835;", title: "Last big meal", text: "A full stomach and spicy food make it harder to fall asleep." },
  { before: 2 * 60, icon: "&#127939;", title: "Finish intense exercise", text: "Exercise helps sleep, but not right before bed." },
  { before: 60, icon: "&#128245;", title: "Screens off, dim the lights", text: "Bright screens delay melatonin, your body's sleep hormone." },
  { before: 30, icon: "&#128214;", title: "Wind down", text: "Warm shower, reading, light stretching or slow breathing." },
  { before: 0, icon: "&#128564;", title: "Lights out", text: "Keep the room dark, cool and quiet." },
];

let state = { mode: "wake", wake: "07:00", latency: 15, choice: 5 };
let initialised = false;

const toMin = (hhmm) => { const [h, m] = hhmm.split(":").map(Number); return h * 60 + m; };
const wrap = (m) => ((m % 1440) + 1440) % 1440;
const hhmm = (m) => `${String(Math.floor(wrap(m) / 60)).padStart(2, "0")}:${String(wrap(m) % 60).padStart(2, "0")}`;
function fmt(m) {
  const mm = wrap(m), h = Math.floor(mm / 60), min = String(mm % 60).padStart(2, "0");
  return `${h % 12 || 12}:${min} ${h < 12 ? "AM" : "PM"}`;
}
const nowMin = () => { const d = new Date(); return d.getHours() * 60 + d.getMinutes(); };
const hours = (cycles) => (cycles * CYCLE) / 60;

export function initPlanner() {
  if (initialised) return;
  initialised = true;
  state = { ...state, ...(store.get("planner") || {}) };
  const form = $("#planForm");
  form.addEventListener("input", (e) => {
    const el = e.target;
    if (el.name === "mode") state.mode = el.value;
    if (el.name === "wake" && el.value) state.wake = el.value;
    if (el.name === "latency") state.latency = Math.max(0, Math.min(90, Number(el.value) || 0));
    store.set("planner", state);
    if (el.name === "mode") renderForm();
    renderResult();
  });
  $("#planResult").addEventListener("click", (e) => {
    const card = e.target.closest("[data-cycles]");
    if (card) { state.choice = Number(card.dataset.cycles); store.set("planner", state); renderResult(); }
    if (e.target.closest("#icsBtn")) downloadReminder();
  });
}

export function showPlanner() {
  renderForm();
  renderResult();
}

function renderForm() {
  $("#planForm").innerHTML = `
    <h3>${esc(t("Your plan"))}</h3>
    <div class="seg wide" role="radiogroup">
      <label><input type="radio" name="mode" value="wake" ${state.mode === "wake" ? "checked" : ""}><span>${esc(t("I need to wake up at..."))}</span></label>
      <label><input type="radio" name="mode" value="now" ${state.mode === "now" ? "checked" : ""}><span>${esc(t("I'm going to bed now"))}</span></label>
    </div>
    ${state.mode === "wake" ? `
      <label>${esc(t("Wake-up time"))}<input type="time" name="wake" value="${state.wake}" required></label>` : `
      <p class="small muted">${esc(t("We'll show the best times to set your alarm, counting from now."))}</p>`}
    <label>${esc(t("Minutes you usually need to fall asleep"))}
      <input type="number" name="latency" min="0" max="90" step="5" value="${state.latency}"></label>
    <p class="small muted">${esc(t("Most people need 10-20 minutes."))}</p>
    <div class="notice small">${esc(t("Keep the same wake-up time on weekends too (within an hour). A fixed wake-up time is the strongest signal for your body clock."))}</div>`;
}

function personalTip() {
  const p = store.get("profile");
  if (!p) return "";
  const h = p.sleep_duration;
  if (h >= 7) return `<div class="notice small">${esc(t("Your last check: {h} hours of sleep. That's in the healthy range, so focus on keeping the times regular.", { h: h.toFixed(1) }))}</div>`;
  return `<div class="notice warn small">${esc(t("Your last check: only {h} hours of sleep. Don't jump to the new bedtime in one go: move your bedtime 15 minutes earlier every 3-4 nights until you reach it.", { h: h.toFixed(1) }))}</div>`;
}

function renderResult() {
  const box = $("#planResult");
  const lat = state.latency;
  if (state.mode === "now") {
    const start = nowMin() + lat;
    box.innerHTML = `
      <div class="card fade-in">
        <h3>${esc(t("Set your alarm for one of these times"))}</h3>
        <p class="small muted">${esc(t("If you go to bed now ({now}) and fall asleep in about {lat} minutes:", { now: fmt(nowMin()), lat }))}</p>
        <div class="cycle-grid">${OPTIONS.map((o) => `
          <div class="cycle-card ${o.cycles === 5 ? "best" : ""}">
            <span class="pill-tag ${o.tone}">${esc(t(o.tag))}</span>
            <b class="time">${fmt(start + o.cycles * CYCLE)}</b>
            <span class="small muted">${esc(t("{h} hours · {c} cycles", { h: hours(o.cycles), c: o.cycles }))}</span>
          </div>`).join("")}</div>
      </div>
      ${personalTip()}
      <p class="small muted">${esc(t("Sleep cycles last 80-120 minutes depending on the person, so treat these times as a guide."))}</p>`;
    return;
  }

  const wake = toMin(state.wake);
  const bedFor = (c) => wake - c * CYCLE - lat;
  const bed = bedFor(state.choice);
  box.innerHTML = `
    <div class="card fade-in">
      <h3>${esc(t("Best bedtimes to wake up at {w}", { w: fmt(wake) }))}</h3>
      <p class="small muted">${esc(t("Tap a bedtime to see your evening routine for it."))}</p>
      <div class="cycle-grid">${OPTIONS.map((o) => `
        <button type="button" class="cycle-card ${o.cycles === state.choice ? "best" : ""}" data-cycles="${o.cycles}" aria-pressed="${o.cycles === state.choice}">
          <span class="pill-tag ${o.tone}">${esc(t(o.tag))}</span>
          <b class="time">${fmt(bedFor(o.cycles))}</b>
          <span class="small muted">${esc(t("{h} hours · {c} cycles", { h: hours(o.cycles), c: o.cycles }))}</span>
        </button>`).join("")}</div>
    </div>

    ${personalTip()}

    <div class="card fade-in">
      <h3>${esc(t("Your evening routine for a {b} bedtime", { b: fmt(bed) }))}</h3>
      <ol class="timeline">${ROUTINE.map((r) => `
        <li><span class="tl-time">${fmt(bed - r.before)}</span><span class="tl-icon" aria-hidden="true">${r.icon}</span>
          <span><b>${esc(t(r.title))}</b><span class="small muted">${esc(t(r.text))}</span></span></li>`).join("")}
        <li class="tl-wake"><span class="tl-time">${fmt(wake)}</span><span class="tl-icon" aria-hidden="true">&#9728;&#65039;</span>
          <span><b>${esc(t("Wake up"))}</b><span class="small muted">${esc(t("Get daylight within 30 minutes. Morning light sets your body clock."))}</span></span></li>
      </ol>
      <div class="actions" style="margin-top:1rem">
        <button class="btn primary" id="icsBtn">${esc(t("Add a nightly reminder to my calendar"))}</button>
      </div>
      <p class="small muted" style="margin-top:.5rem">${esc(t("Downloads a calendar file (.ics) with a daily \"screens off\" reminder 1 hour before bed. Open it to add it to Google Calendar, Outlook or your phone."))}</p>
    </div>
    <p class="small muted">${esc(t("Sleep cycles last 80-120 minutes depending on the person, so treat these times as a guide."))}</p>`;
}

function downloadReminder() {
  const bed = toMin(state.wake) - state.choice * CYCLE - state.latency;
  const remind = wrap(bed - 60);
  const start = new Date();
  start.setHours(Math.floor(remind / 60), remind % 60, 0, 0);
  if (start < new Date()) start.setDate(start.getDate() + 1);
  const p = (n) => String(n).padStart(2, "0");
  const local = `${start.getFullYear()}${p(start.getMonth() + 1)}${p(start.getDate())}T${p(start.getHours())}${p(start.getMinutes())}00`;
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const summary = t("Screens off: bedtime at {b}", { b: fmt(bed) });
  const desc = t("Dim the lights and wind down. Lights out at {b}, wake up at {w}.", { b: fmt(bed), w: fmt(toMin(state.wake)) });
  const esc_ = (s) => s.replace(/[\\;,]/g, (c) => `\\${c}`);
  const ics = [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//SleepSense//Bedtime planner//EN", "CALSCALE:GREGORIAN",
    "BEGIN:VEVENT", `UID:sleepsense-${Date.now()}@localhost`, `DTSTAMP:${stamp}`, `DTSTART:${local}`,
    "DURATION:PT30M", "RRULE:FREQ=DAILY", `SUMMARY:${esc_(summary)}`, `DESCRIPTION:${esc_(desc)}`,
    "BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:${esc_(summary)}`, "TRIGGER:PT0M", "END:VALARM",
    "END:VEVENT", "END:VCALENDAR", "",
  ].join("\r\n");
  downloadBlob(new Blob([ics], { type: "text/calendar" }), `sleepsense-bedtime-${hhmm(bed).replace(":", "")}.ics`);
  toast(t("Calendar reminder downloaded"));
}
