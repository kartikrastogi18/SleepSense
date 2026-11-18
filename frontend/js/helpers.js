// Input helpers that make the form easy for people who don't know their numbers:
//  - a live "what does this value mean" label under each field
//  - short questionnaires for the subjective scores (stress, sleep quality)
//  - a bedtime -> sleep hours calculator and a tap-along pulse counter
// A form opts in with placeholders:  <div class="field-meta" data-meta-for="stress"></div>
import { $, $$, esc, syncOutputs } from "./ui.js";
import { getLang, t } from "./i18n.js";

// ---------- what a value means ----------
// Each rule returns [tone, English text]; tone is good | ok | warn | bad. Text is translated when shown.
export const LEVELS = {
  // The model does not use age (see ml/preprocess.py), so any adult age works.
  age: (v) => (!v ? null : v < 18 ? ["bad", "SleepSense is for adults aged 18 and over."]
    : v > 100 ? ["bad", "Please enter an age up to 100."] : null),
  sleep_duration: (v) => (v < 6 ? ["bad", "Too short. Adults need 7-9 hours."]
    : v < 7 ? ["warn", "A bit short. Aim for 7-9 hours."]
      : v <= 9 ? ["good", "Healthy range (7-9 hours)."]
        : ["warn", "Longer than usual. Check if you feel rested."]),
  sleep_quality: (v) => (v <= 3 ? ["bad", "Poor: hard to fall or stay asleep, wake up tired."]
    : v <= 5 ? ["warn", "Fair: often restless, not fully rested."]
      : v <= 7 ? ["ok", "Good: mostly sleep well, sometimes restless."]
        : ["good", "Excellent: fall asleep easily, wake up refreshed."]),
  stress: (v) => (v <= 2 ? ["good", "Very low: calm and relaxed most days."]
    : v <= 4 ? ["good", "Low: occasional pressure, easy to handle."]
      : v <= 6 ? ["ok", "Moderate: regular pressure, mostly manageable."]
        : v <= 8 ? ["warn", "High: often tense, worried or overwhelmed."]
          : ["bad", "Very high: constantly overwhelmed."]),
  activity: (v) => (v < 30 ? ["warn", "Below the healthy minimum (about 30 min/day)."]
    : v <= 60 ? ["good", "Active. Walking, sport, gym, cycling all count."]
      : ["good", "Very active."]),
  daily_steps: (v) => (v < 5000 ? ["warn", "Sedentary. Your phone's Health / Fit app shows your steps."]
    : v < 7500 ? ["ok", "Lightly active. Check your phone's Health / Fit app."]
      : v < 10000 ? ["good", "Fairly active."]
        : ["good", "Very active (10,000+)."]),
  heart_rate: (v) => (!v ? null : v < 60 ? ["ok", "Low resting rate (common in fit people)."]
    : v <= 100 ? ["good", "Normal resting range (60-100)."]
      : ["bad", "High for resting. See a doctor if this is at rest."]),
  bp: (s, d) => (!s || !d ? null
    : s <= 120 && d <= 80 ? ["good", "Normal blood pressure."]
      : s < 130 && d <= 80 ? ["ok", "Elevated. Keep an eye on it."]
        : s < 140 && d < 90 ? ["warn", "High (stage 1)."]
          : ["bad", "High (stage 2). Please see a doctor."]),
};

const lvlHtml = (lvl) => (lvl ? `<span class="lvl ${lvl[0]}">${esc(t(lvl[1]))}</span>` : "");

const HELP_BUTTON = {
  stress: "Not sure? Answer 4 quick questions",
  sleep_quality: "Not sure? Answer 4 quick questions",
  sleep_duration: "Calculate from bedtime",
  heart_rate: "Measure it now",
  bp: "Don't know it?",
};

const HELP_ICON = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.3a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.4M12 16.8v.2"/></svg>`;

// ---------- questionnaires ----------
// Stress: PSS-4, the 4-item Perceived Stress Scale (Cohen et al., 1983), a widely
// used short stress questionnaire. Score 0-16, mapped to the 1-10 scale.
const OFTEN = ["Never", "Almost never", "Sometimes", "Fairly often", "Very often"];
const QUIZZES = {
  stress: {
    title: "How stressed are you?",
    intro: "4 questions from the Perceived Stress Scale (PSS-4). Think about <b>the last month</b>.",
    questions: [
      { q: "How often have you felt that you were unable to control the important things in your life?", options: OFTEN },
      { q: "How often have you felt confident about your ability to handle your personal problems?", options: OFTEN, reverse: true },
      { q: "How often have you felt that things were going your way?", options: OFTEN, reverse: true },
      { q: "How often have you felt difficulties were piling up so high that you could not overcome them?", options: OFTEN },
    ],
    // PSS-4 total 0-16 (higher = more stress) -> 1-10
    toValue: (total) => Math.round(1 + (total * 9) / 16),
    explain: (total, v) => t("PSS-4 score {total}/16 &rarr; stress level <b>{v}/10</b>.", { total, v }),
  },
  // Sleep quality: a short self-check based on the main parts of the Pittsburgh
  // Sleep Quality Index (time to fall asleep, night waking, feeling rested, daytime sleepiness).
  sleep_quality: {
    title: "How well do you sleep?",
    intro: "A quick self-check based on the Pittsburgh Sleep Quality Index. Think about <b>the last 2 weeks</b>.",
    questions: [
      { q: "How long does it usually take you to fall asleep?", options: ["Under 15 min", "15-30 min", "30-60 min", "Over 1 hour"] },
      { q: "How often do you wake up at night and struggle to fall back asleep?", options: ["Rarely", "1-2 nights a week", "3-4 nights a week", "Most nights"] },
      { q: "How do you usually feel when you wake up?", options: ["Refreshed", "Okay", "Tired", "Exhausted"] },
      { q: "How often do you feel sleepy or struggle to stay awake during the day (class, work, travel)?", options: ["Rarely", "Sometimes", "Often", "Almost always"] },
    ],
    // total 0-12 (higher = worse sleep) -> quality 10..1
    toValue: (total) => Math.round(10 - (total * 9) / 12),
    explain: (total, v) => t("{total}/12 sleep problem points &rarr; sleep quality <b>{v}/10</b>.", { total, v }),
  },
};

// ---------- dialog ----------
let dialog;
export function openDialog(html, onReady) {
  if (!dialog) {
    dialog = document.createElement("dialog");
    dialog.className = "helper-dialog";
    document.body.appendChild(dialog);
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog || e.target.closest("[data-close]")) dialog.close();
    });
  }
  dialog.innerHTML = `<div class="dlg-body">
    <button type="button" class="dlg-x" data-close aria-label="${esc(t("Close"))}">&times;</button>${html}</div>`;
  dialog.showModal();
  onReady?.(dialog);
}
const closeDialog = () => dialog?.close();

function setValue(form, name, value) {
  const el = form.elements.namedItem(name);
  if (!el) return;
  el.value = value;
  el.dispatchEvent(new Event("input", { bubbles: true }));
  const box = el.closest(".field, label");
  box?.classList.add("flash");
  setTimeout(() => box?.classList.remove("flash"), 900);
}

const actions = (primaryId, primaryLabel, { disabled = false, submit = false, secondary = "Cancel", secondaryId = "" } = {}) => `
  <div class="dlg-actions">
    <button type="button" class="btn ghost" ${secondaryId ? `id="${secondaryId}"` : "data-close"}>${esc(t(secondary))}</button>
    <button type="${submit ? "submit" : "button"}" class="btn primary" id="${primaryId}" ${disabled ? "disabled" : ""}>${esc(t(primaryLabel))}</button>
  </div>`;

function openQuiz(form, name) {
  const quiz = QUIZZES[name];
  const note = getLang() === "hi" ? `<br><span class="small">${t("(The Hindi translation of these questions is informal.)")}</span>` : "";
  openDialog(`
    <h3>${esc(t(quiz.title))}</h3>
    <p class="small muted">${t(quiz.intro)}${note}</p>
    <form class="quiz" id="quizForm">
      ${quiz.questions.map((item, i) => `
        <fieldset class="quiz-q">
          <legend><span class="qn">${i + 1}</span>${esc(t(item.q))}</legend>
          <div class="quiz-opts">${item.options.map((o, j) => `
            <label><input type="radio" name="q${i}" value="${item.reverse ? item.options.length - 1 - j : j}" required><span>${esc(t(o))}</span></label>`).join("")}
          </div>
        </fieldset>`).join("")}
      <div class="quiz-result" id="quizResult">${esc(t("Answer all {n} questions to see your result.", { n: quiz.questions.length }))}</div>
      ${actions("quizUse", "Use this value", { disabled: true, submit: true })}
    </form>`, (dlg) => {
    const qf = $("#quizForm", dlg);
    let value = null;
    qf.addEventListener("change", () => {
      const answers = quiz.questions.map((_, i) => qf.elements[`q${i}`].value);
      if (answers.some((a) => a === "")) return;
      const total = answers.reduce((s, a) => s + Number(a), 0);
      value = quiz.toValue(total);
      $("#quizResult", dlg).innerHTML = `<span>${quiz.explain(total, value)}</span> ${lvlHtml(LEVELS[name](value))}`;
      $("#quizUse", dlg).disabled = false;
    });
    qf.addEventListener("submit", (e) => {
      e.preventDefault();
      if (value == null) return;
      setValue(form, name, value);
      closeDialog();
    });
  });
}

function openSleepCalc(form) {
  openDialog(`
    <h3>${esc(t("Work out your sleep hours"))}</h3>
    <p class="small muted">${esc(t("Use a typical night (a normal weekday)."))}</p>
    <form id="sleepCalc" class="calc">
      <div class="row2">
        <label>${esc(t("I usually go to bed at"))} <input type="time" name="bed" value="23:30" required></label>
        <label>${esc(t("I usually wake up at"))} <input type="time" name="wake" value="06:30" required></label>
      </div>
      <label>${esc(t("Time lying awake (falling asleep + waking at night), in minutes"))}
        <input type="number" name="awake" min="0" max="300" step="5" value="15"></label>
      <div class="quiz-result" id="calcResult"></div>
      ${actions("calcUse", "Use this value", { submit: true })}
    </form>`, (dlg) => {
    const f = $("#sleepCalc", dlg);
    const compute = () => {
      const [bh, bm] = f.elements.bed.value.split(":").map(Number);
      const [wh, wm] = f.elements.wake.value.split(":").map(Number);
      if ([bh, bm, wh, wm].some(Number.isNaN)) return null;
      let mins = (wh * 60 + wm) - (bh * 60 + bm);
      if (mins <= 0) mins += 24 * 60; // crosses midnight
      const hours = Math.max(3, Math.min(12, (mins - (Number(f.elements.awake.value) || 0)) / 60));
      return Math.round(hours * 10) / 10;
    };
    const show = () => {
      const h = compute();
      $("#calcResult", dlg).innerHTML = h == null ? esc(t("Enter both times."))
        : `<span>${t("You sleep about <b>{h} hours</b>.", { h: h.toFixed(1) })}</span> ${lvlHtml(LEVELS.sleep_duration(h))}`;
    };
    f.addEventListener("input", show);
    show();
    f.addEventListener("submit", (e) => {
      e.preventDefault();
      const h = compute();
      if (h == null) return;
      setValue(form, "sleep_duration", h);
      closeDialog();
    });
  });
}

function openPulse(form) {
  openDialog(`
    <h3>${esc(t("Measure your resting heart rate"))}</h3>
    <ol class="small steps-list">
      <li>${esc(t("Sit still for a minute."))}</li>
      <li>${esc(t("Put two fingers on your wrist (thumb side) or the side of your neck until you feel the pulse."))}</li>
      <li>${t("Tap the big button <b>once for every beat</b>. After about 10 beats your heart rate appears.")}</li>
    </ol>
    <button type="button" class="tap-btn" id="tapBtn"><span class="heart">&#9829;</span><span id="tapLabel">${esc(t("Tap with each beat"))}</span></button>
    <div class="quiz-result" id="tapResult">${esc(t("No beats yet."))}</div>
    <p class="small muted">${esc(t("No pulse found? Count the beats for 30 seconds and multiply by 2. A smartwatch also shows it."))}</p>
    ${actions("tapUse", "Use this value", { disabled: true, secondary: "Start again", secondaryId: "tapReset" })}`, (dlg) => {
    let taps = [], bpm = null;
    const update = () => {
      const label = $("#tapLabel", dlg), out = $("#tapResult", dlg);
      if (taps.length < 2) {
        out.textContent = t(taps.length ? "Keep tapping..." : "No beats yet.");
        if (!taps.length) label.textContent = t("Tap with each beat");
        return;
      }
      const recent = taps.slice(-11);
      const avg = (recent[recent.length - 1] - recent[0]) / (recent.length - 1);
      bpm = Math.round(60000 / avg);
      const enough = taps.length >= 8;
      label.textContent = t("{n} beats", { n: taps.length });
      out.innerHTML = enough
        ? `<span>${t("Your heart rate is about <b>{bpm} bpm</b>.", { bpm })}</span> ${lvlHtml(LEVELS.heart_rate(bpm))}`
        : esc(t("About {bpm} bpm so far... keep tapping ({n} more).", { bpm, n: 8 - taps.length }));
      $("#tapUse", dlg).disabled = !enough || bpm < 30 || bpm > 200;
    };
    $("#tapBtn", dlg).addEventListener("pointerdown", (e) => {
      e.preventDefault();
      const now = performance.now();
      if (taps.length && now - taps[taps.length - 1] > 2500) taps = []; // long pause: start over
      taps.push(now);
      e.currentTarget.classList.remove("beat");
      void e.currentTarget.offsetWidth; // restart the animation
      e.currentTarget.classList.add("beat");
      update();
    });
    $("#tapReset", dlg).addEventListener("click", () => { taps = []; bpm = null; $("#tapUse", dlg).disabled = true; update(); });
    $("#tapUse", dlg).addEventListener("click", () => { setValue(form, "heart_rate", bpm); closeDialog(); });
  });
}

function openBpHelp(form) {
  openDialog(`
    <h3>${esc(t("Blood pressure"))}</h3>
    <p>${t("Blood pressure is written as two numbers, e.g. <b>120 / 80</b>: the <b>top</b> number (systolic) is the pressure when the heart beats, the <b>bottom</b> one (diastolic) between beats.")}</p>
    <ul class="small steps-list">
      <li>${esc(t("Most pharmacies and clinics measure it for free in a minute."))}</li>
      <li>${esc(t("A digital home BP monitor shows both numbers (often as SYS and DIA)."))}</li>
      <li>${esc(t("Measure after sitting quietly for 5 minutes."))}</li>
    </ul>
    <p class="small muted">${esc(t("If you really don't know, 120/80 is a typical healthy value, but your result is more accurate with your real numbers."))}</p>
    ${actions("bpTypical", "Use typical 120 / 80", { secondary: "Close" })}`, (dlg) => {
    $("#bpTypical", dlg).addEventListener("click", () => {
      setValue(form, "systolic", 120);
      setValue(form, "diastolic", 80);
      closeDialog();
    });
  });
}

const OPENERS = { stress: openQuiz, sleep_quality: openQuiz, sleep_duration: openSleepCalc, heart_rate: openPulse, bp: openBpHelp };

// ---------- wiring ----------
const forms = new Set();

function levelFor(form, name) {
  const v = (n) => Number(form.elements.namedItem(n)?.value);
  return name === "bp" ? LEVELS.bp(v("systolic"), v("diastolic")) : LEVELS[name]?.(v(name));
}

function renderMeta(form) {
  $$(".field-meta[data-meta-for]", form).forEach((meta) => {
    const name = meta.dataset.metaFor;
    meta.innerHTML = `<span class="lvl" aria-live="polite"></span>${HELP_BUTTON[name]
      ? `<button type="button" class="help-link" data-help="${name}">${HELP_ICON}${esc(t(HELP_BUTTON[name]))}</button>` : ""}`;
  });
}

export function refreshLevels(form) {
  $$(".field-meta[data-meta-for]", form).forEach((meta) => {
    const lvl = levelFor(form, meta.dataset.metaFor);
    const span = $(".lvl", meta);
    if (!span) return;
    span.className = `lvl ${lvl ? lvl[0] : ""}`;
    span.textContent = lvl ? t(lvl[1]) : "";
    span.hidden = !lvl;
  });
}

// After a language change: rebuild the helper buttons and level texts, and slider units
export function refreshAllLevels() {
  forms.forEach((form) => { renderMeta(form); refreshLevels(form); syncOutputs(form); });
}

export function attachHelpers(form) {
  forms.add(form);
  renderMeta(form);
  form.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-help]");
    if (btn) OPENERS[btn.dataset.help](form, btn.dataset.help);
  });
  form.addEventListener("input", () => { syncOutputs(form); refreshLevels(form); });
  refreshLevels(form);
}
