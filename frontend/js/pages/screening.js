// Doctor screening page: STOP-BANG (sleep apnea), insomnia criteria and warning signs.
// The scoring itself happens in the backend (ml/screening.py, POST /api/screening).
import { api } from "../api.js";
import { $, $$, downloadBlob, esc, setBusy, store, toast } from "../ui.js";
import { getLang, t } from "../i18n.js";

const SECTIONS = [
  {
    id: "apnea", title: "Sleep apnea (STOP-BANG)",
    intro: "Breathing that stops and starts during sleep. Many people with it don't know they have it.",
    items: [
      { k: "snoring", q: "Do you snore loudly (louder than talking, or loud enough to be heard through a closed door)?", hint: "Not sure? Ask your family or roommate." },
      { k: "tired", q: "Do you often feel tired, exhausted or sleepy during the day?" },
      { k: "observed", q: "Has anyone seen you stop breathing, choke or gasp during your sleep?" },
      { k: "pressure", q: "Do you have high blood pressure, or take medicine for it?" },
      { k: "bmi_over_35", q: "Is your BMI more than 35?", hint: "You can calculate it on the Check Sleep page." },
      { k: "age_over_50", q: "Are you older than 50?" },
      { k: "neck_over_40", q: "Is your neck size more than 40 cm (16 inches)?", hint: "Measure around the middle of your neck with a tape, or check your shirt collar size." },
      { k: "male", q: "Are you male?" },
    ],
  },
  {
    id: "insomnia", title: "Insomnia",
    intro: "Based on the criteria doctors use to diagnose chronic insomnia.",
    items: [
      { k: "insomnia_symptoms", q: "Do you have trouble falling asleep, staying asleep, or wake up too early and can't fall back asleep?" },
      { k: "nights_3_plus", q: "Does this happen 3 or more nights a week?", needs: "insomnia_symptoms" },
      { k: "months_3_plus", q: "Has it been going on for 3 months or longer?", needs: "insomnia_symptoms" },
      { k: "daytime_impact", q: "Does it affect your day: tiredness, mood, focus, work or studies?", needs: "insomnia_symptoms" },
      { k: "enough_opportunity", q: "Do you have enough time for sleep and a suitable place (dark, quiet, safe)?", needs: "insomnia_symptoms" },
    ],
  },
  {
    id: "flags", title: "Warning signs",
    intro: "Think about the last month.",
    items: [
      { k: "drowsy_driving", q: "Have you fallen asleep, or nearly, while driving or riding a vehicle?" },
      { k: "restless_legs", q: "Do you get an uncomfortable urge to move your legs in the evening or at night, which gets better when you move?" },
      { k: "sleep_attacks", q: "Do you suddenly fall asleep during the day without wanting to, or feel sudden muscle weakness when laughing or emotional?" },
      { k: "dream_enactment", q: "Do you act out your dreams, sleepwalk, or get hurt while asleep?" },
      { k: "low_mood", q: "Have you felt low, hopeless, or lost interest in most things for 2 weeks or more?" },
    ],
  },
];
const ALL_ITEMS = SECTIONS.flatMap((s) => s.items);

const RECOMMENDATION = {
  urgent: { title: "See a doctor soon", tone: "bad", text: "One or more of your answers is a warning sign that should be checked by a doctor soon." },
  see_doctor: { title: "We recommend seeing a doctor", tone: "warn", text: "Your answers suggest a sleep problem that a doctor can diagnose and treat." },
  discuss: { title: "Mention it at your next doctor visit", tone: "ok", text: "There are some signs worth talking about, but nothing urgent." },
  none: { title: "No warning signs found", tone: "good", text: "Your answers don't point to sleep apnea, insomnia or other warning signs. Keep up good sleep habits." },
};
const RISK = {
  low: ["good", "Low risk", "A score of 0-2 means a low risk of obstructive sleep apnea."],
  intermediate: ["warn", "Intermediate risk", "A score of 3-4 means an intermediate risk. Mention snoring and tiredness to a doctor."],
  high: ["bad", "High risk", "A score of 5-8, or 2+ \"yes\" answers to the first four questions together with being male, a BMI over 35 or a large neck, means a high risk. A doctor should check it with a sleep study."],
};
const INSOMNIA = {
  chronic: ["bad", "Pattern of chronic insomnia", "Trouble sleeping 3+ nights a week for 3+ months that affects your day. This is treatable: CBT-I (cognitive behavioural therapy for insomnia) is the first-choice treatment, and works better long-term than sleeping pills."],
  short_term: ["warn", "Pattern of short-term insomnia", "Often caused by stress, exams or a changed routine, and usually improves with better habits. See a doctor if it lasts 3 months or more."],
  no_opportunity: ["warn", "Not enough time or place to sleep", "This is sleep deprivation rather than insomnia. Protect 7-9 hours for sleep and make your room dark and quiet first."],
  none: ["good", "No signs of insomnia", ""],
};
const FLAGS = {
  drowsy_driving: "Falling asleep while driving is dangerous. Don't drive when sleepy, and see a doctor soon.",
  restless_legs: "An urge to move your legs at night can be restless legs syndrome, which is often linked to low iron and is treatable.",
  sleep_attacks: "Sudden sleep attacks or muscle weakness with emotions can be signs of narcolepsy.",
  dream_enactment: "Acting out dreams or getting hurt in your sleep should be checked by a doctor.",
  low_mood: "Low mood and poor sleep often go together. Please talk to someone.",
};
const DOCTORS = {
  sleep_specialist: "A sleep specialist or chest physician (pulmonologist) can order a sleep study to check for sleep apnea.",
  cbti: "For insomnia, ask a doctor or psychologist about CBT-I (cognitive behavioural therapy for insomnia).",
  mental_health: "A psychiatrist, psychologist or counsellor can help with low mood.",
  general_physician: "Start with a general physician (GP). They can refer you to the right specialist.",
};

let answers = {};
let prefilled = new Set();
let result = null, requestId = 0, initialised = false;

const visible = (item) => !item.needs || answers[item.needs] === true;
const complete = () => ALL_ITEMS.filter(visible).every((i) => typeof answers[i.k] === "boolean");

// Answers sent to the backend: hidden follow-up questions use their defaults
function payload() {
  const out = {};
  ALL_ITEMS.forEach((i) => { if (visible(i) && typeof answers[i.k] === "boolean") out[i.k] = answers[i.k]; });
  return out;
}

// Used by the Check Sleep page to add the screening to the PDF report
export function screeningForReport() {
  const saved = store.get("screening");
  return saved && store.get("screeningResult") ? saved : null;
}

// Pre-fill what we already know from the last sleep check
function prefill() {
  const p = store.get("profile");
  const bmi = store.get("bmiValue");
  const known = {};
  if (p) {
    known.age_over_50 = p.age > 50;
    known.male = p.gender === "Male";
    if (p.systolic >= 140 || p.diastolic >= 90) known.pressure = true;
  }
  if (bmi) known.bmi_over_35 = bmi > 35;
  else if (p && p.bmi !== "Obese") known.bmi_over_35 = false; // BMI under 30 can't be over 35
  Object.entries(known).forEach(([k, v]) => {
    if (typeof answers[k] !== "boolean") { answers[k] = v; prefilled.add(k); }
  });
}

export function initScreening() {
  if (initialised) return;
  initialised = true;
  answers = store.get("screening") || {};
  prefilled = new Set(store.get("screeningPrefilled") || []);
  const form = $("#screenForm");
  form.addEventListener("change", (e) => {
    const el = e.target;
    if (el.type !== "radio") return;
    answers[el.name] = el.value === "yes";
    prefilled.delete(el.name);
    save();
    renderForm(); // follow-up questions may appear or disappear
    update();
  });
  $("#screenReset").addEventListener("click", () => {
    answers = {};
    prefilled = new Set();
    result = null;
    store.set("screening", null);
    store.set("screeningResult", null);
    store.set("screeningPrefilled", []);
    showScreening();
  });
  $("#screenResult").addEventListener("click", async (e) => {
    if (!e.target.closest("#screenPdf")) return;
    const btn = e.target.closest("#screenPdf");
    const person = store.get("profile");
    if (!person) { location.hash = "#check"; return; }
    setBusy(btn, true, t("Creating PDF..."));
    try {
      downloadBlob(await api.report({ ...person, screening: payload() }), "SleepSense_Report.pdf");
      toast(t("Report downloaded"));
    } catch (err) { toast(err.message); } finally { setBusy(btn, false); }
  });
}

function save() {
  store.set("screening", answers);
  store.set("screeningPrefilled", [...prefilled]);
}

export function showScreening() {
  prefill();
  save();
  renderForm();
  update();
}

function renderForm() {
  const form = $("#screenForm");
  const shown = ALL_ITEMS.filter(visible);
  const done = shown.filter((i) => typeof answers[i.k] === "boolean").length;
  form.innerHTML = `
    <div class="progress-row">
      <span class="small muted">${esc(t("{done} of {total} answered", { done, total: shown.length }))}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${(done / shown.length) * 100}%"></div></div>
    </div>
    ${SECTIONS.map((s, si) => `
      <fieldset>
        <legend><span class="step">${si + 1}</span><span>${esc(t(s.title))}</span></legend>
        <p class="small muted">${esc(t(s.intro))}</p>
        ${s.items.filter(visible).map((item) => `
          <div class="yn ${item.needs ? "follow" : ""}">
            <div class="yn-q">${esc(t(item.q))}
              ${prefilled.has(item.k) ? `<span class="from-check">${esc(t("from your check"))}</span>` : ""}
              ${item.hint ? `<span class="small muted yn-hint">${esc(t(item.hint))}</span>` : ""}
            </div>
            <div class="seg" role="radiogroup" aria-label="${esc(t(item.q))}">
              ${["yes", "no"].map((v) => `<label><input type="radio" name="${item.k}" value="${v}"
                ${answers[item.k] === (v === "yes") ? "checked" : ""}><span>${esc(t(v === "yes" ? "Yes" : "No"))}</span></label>`).join("")}
            </div>
          </div>`).join("")}
      </fieldset>`).join("")}`;
}

async function update() {
  const box = $("#screenResult");
  if (!complete()) {
    result = null;
    store.set("screeningResult", null);
    const left = ALL_ITEMS.filter(visible).filter((i) => typeof answers[i.k] !== "boolean").length;
    box.innerHTML = `<div class="card empty-state">
      <div class="big-emoji" aria-hidden="true">&#129658;</div>
      <h3>${esc(t("Your screening result will appear here"))}</h3>
      <p class="muted">${esc(t("{n} questions left. Answer honestly: nobody else sees your answers.", { n: left }))}</p></div>`;
    return;
  }
  const id = ++requestId;
  try {
    const r = await api.screening(payload());
    if (id !== requestId) return;
    result = r;
    store.set("screeningResult", r);
    renderResult(r);
  } catch (err) {
    box.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
  }
}

function renderResult(r) {
  const rec = RECOMMENDATION[r.recommendation];
  const sb = r.stop_bang;
  const [rTone, rLabel, rText] = RISK[sb.risk];
  const [iTone, iLabel, iText] = INSOMNIA[r.insomnia];
  const hasProfile = !!store.get("profile");
  $("#screenResult").innerHTML = `
    <div class="card verdict-box tone-${rec.tone} fade-in">
      <div class="tag">${esc(t("Screening result"))}</div>
      <div class="name">${esc(t(rec.title))}</div>
      <p>${esc(t(rec.text))}</p>
      ${r.red_flags.includes("low_mood") ? `<div class="helpline">
        <b>${esc(t("Talk to someone: Tele-MANAS"))}</b>
        <span>${t("Call <a href=\"tel:14416\">14416</a> or <a href=\"tel:18008914416\">1-800-891-4416</a>. Free, confidential and available 24x7 across India, in many languages.")}</span>
      </div>` : ""}
    </div>

    <div class="card fade-in">
      <h3>${esc(t("Sleep apnea (STOP-BANG)"))}</h3>
      <div class="sb-meter" aria-label="${esc(t("STOP-BANG score {s} of 8", { s: sb.score }))}">
        ${Array.from({ length: 8 }, (_, i) => `<span class="${i < sb.score ? `on ${rTone}` : ""}"></span>`).join("")}
      </div>
      <p><b>${esc(t("Score {s} of 8", { s: sb.score }))}</b> &middot; <span class="lvl ${rTone}">${esc(t(rLabel))}</span></p>
      <p class="small muted">${esc(t(rText))}</p>
    </div>

    <div class="card fade-in">
      <h3>${esc(t("Insomnia"))}</h3>
      <p><span class="lvl ${iTone}">${esc(t(iLabel))}</span></p>
      ${iText ? `<p class="small muted">${esc(t(iText))}</p>` : ""}
    </div>

    ${r.red_flags.length ? `<div class="card fade-in">
      <h3>${esc(t("Warning signs"))}</h3>
      <ul class="tips">${r.red_flags.map((f) => `<li><span class="badge high">!</span><span>${esc(t(FLAGS[f]))}</span></li>`).join("")}</ul>
    </div>` : ""}

    ${r.doctors.length ? `<div class="card fade-in">
      <h3>${esc(t("Which doctor can help?"))}</h3>
      <ul class="tips">${r.doctors.map((d) => `<li><span class="badge low">&#10003;</span><span>${esc(t(DOCTORS[d]))}</span></li>`).join("")}</ul>
    </div>` : ""}

    <div class="card fade-in">
      <h3>${esc(t(r.recommendation === "none" ? "Keep it that way" : "Before your visit"))}</h3>
      <ul class="checklist">
        <li>${t("Keep a <a href=\"#diary\">sleep diary</a> for 1-2 weeks and take it with you.")}</li>
        ${r.recommendation !== "none" ? `
          <li>${esc(t("Ask a family member or roommate if you snore or stop breathing in your sleep."))}</li>
          <li>${esc(t("Write down your medicines and how much tea, coffee or alcohol you have."))}</li>` : `
          <li>${t("Use the <a href=\"#planner\">bedtime planner</a> to keep a regular schedule.")}</li>`}
      </ul>
      <div class="actions" style="margin-top:.8rem">
        <button class="btn primary" id="screenPdf">${esc(t(hasProfile ? "Download PDF report with screening" : "Do a sleep check first (for the PDF)"))}</button>
      </div>
      ${hasProfile && getLang() !== "en" ? `<p class="small muted" style="margin-top:.5rem">${esc(t("The PDF report is in English."))}</p>` : ""}
      <p class="small muted" style="margin-top:.8rem">${esc(t("This screening does not diagnose any condition. Only a doctor can do that."))}</p>
    </div>`;
}
