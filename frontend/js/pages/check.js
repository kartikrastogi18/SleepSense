// "Check Sleep" page: form -> /api/predict -> full result with explanation.
import { api } from "../api.js";
import {
  $, $$, CLASSES, CLASS_LABEL, FEATURE_LABEL, barRows, bindOutputs, classColor, classKey, cssVar,
  downloadBlob, esc, fillForm, pct, readForm, renderChart, scoreRing, setBusy, store, toast, today, unit,
} from "../ui.js";
import { attachHelpers, refreshLevels } from "../helpers.js";
import { getLang, t } from "../i18n.js";
import { screeningForReport } from "./screening.js";

export const SAMPLES = {
  healthy: { gender: "Female", age: 29, sleep_duration: 7.9, sleep_quality: 8, activity: 75, stress: 3, bmi: "Normal", systolic: 118, diastolic: 76, heart_rate: 65, daily_steps: 8500 },
  insomnia: { gender: "Male", age: 44, sleep_duration: 5.9, sleep_quality: 4, activity: 30, stress: 8, bmi: "Overweight", systolic: 130, diastolic: 85, heart_rate: 72, daily_steps: 4000 },
  apnea: { gender: "Female", age: 52, sleep_duration: 6.1, sleep_quality: 6, activity: 90, stress: 8, bmi: "Overweight", systolic: 140, diastolic: 95, heart_rate: 75, daily_steps: 10000 },
};

const UNITS = {
  "Sleep Duration": " hrs", "Quality of Sleep": "/10", "Stress Level": "/10", "Physical Activity Level": " min",
  "Systolic BP": " mmHg", "Diastolic BP": " mmHg", "Heart Rate": " bpm", Age: " yrs",
};
export function fmtValue(feature, v) {
  if (typeof v !== "number") return t(v);
  if (feature === "Daily Steps") return v.toLocaleString("en-IN");
  return `${Number.isInteger(v) ? v : v.toFixed(1)}${unit(UNITS[feature] || "")}`;
}

let lastPerson = null, lastResult = null;
let initialised = false;

export function initCheck() {
  if (initialised) return;
  initialised = true;
  const form = $("#checkForm");
  bindOutputs(form);
  attachHelpers(form);

  const saved = store.get("profile");
  if (saved) { fillForm(form, saved); refreshLevels(form); }

  $$("[data-sample]").forEach((b) => b.addEventListener("click", () => {
    fillForm(form, SAMPLES[b.dataset.sample]);
    refreshLevels(form);
    form.requestSubmit();
  }));

  $("#bmiToggle").addEventListener("click", () => {
    const box = $("#bmiCalc");
    box.hidden = !box.hidden;
    if (!box.hidden) $("#bmiHeight").focus();
  });

  $("#bmiCalcBtn").addEventListener("click", () => {
    const h = Number($("#bmiHeight").value) / 100, w = Number($("#bmiWeight").value);
    if (!h || !w) { $("#bmiResult").textContent = t("Enter both height and weight."); return; }
    const bmi = w / (h * h);
    const cat = bmi < 25 ? "Normal" : bmi < 30 ? "Overweight" : "Obese";
    form.elements.bmi.value = cat;
    store.set("bmiValue", +bmi.toFixed(1)); // used by the doctor screening (BMI > 35)
    $("#bmiResult").textContent = t("Your BMI is {bmi}, so \"{cat}\" is selected.", { bmi: bmi.toFixed(1), cat: t(cat) }) +
      (bmi < 18.5 ? " " + t("(Below 18.5 is underweight; the dataset has no such category, so Normal is used.)") : "");
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    $("#formError").textContent = "";
    const person = readForm(form);
    if (!(person.age >= 18 && person.age <= 100)) {
      $("#formError").textContent = t("SleepSense is for adults: please enter an age between 18 and 100.");
      form.elements.age.focus();
      return;
    }
    const btn = $("#predictBtn");
    setBusy(btn, true, t("Analysing..."));
    try {
      const result = await api.predict(person, true);
      lastPerson = person;
      lastResult = result;
      store.set("profile", person);
      renderResult(result, person);
      if (window.innerWidth < 960) $("#resultPanel").scrollIntoView({ behavior: "smooth" });
    } catch (err) {
      $("#formError").textContent = err.message;
    } finally {
      setBusy(btn, false);
    }
  });
}

// Called by the router (e.g. after a language or theme change)
export function rerenderCheck() {
  if (lastResult) renderResult(lastResult, lastPerson);
}

function whySentences(exp) {
  const target = exp.target_class;
  return exp.contributions.slice(0, 3).map((c) => {
    const up = c.impact > 0;
    const cls = up === (target !== "None") ? "up" : "down";
    const dir = `<span class="${cls}">${esc(t(up ? "increased" : "decreased"))}</span>`;
    const pts = (Math.abs(c.impact) * 100).toFixed(1);
    const text = target === "None"
      ? t("<b>{feature}</b> {dir} the chance of being healthy by {pts} points.", { feature: esc(valueLabel(c)), dir, pts })
      : t("<b>{feature}</b> {dir} the chance of {cls} by {pts} points.", { feature: esc(valueLabel(c)), dir, pts, cls: esc(CLASS_LABEL[target]) });
    return `<li>${text}</li>`;
  }).join("");
}

// "Sleep duration = 5 hrs (model used 5.8 hrs)" when the value was outside the training range
function valueLabel(c) {
  const shown = `${FEATURE_LABEL[c.feature]} = ${fmtValue(c.feature, c.value)}`;
  return c.model_value !== undefined && c.model_value !== c.value
    ? `${shown} (${t("model used {v}", { v: fmtValue(c.feature, c.model_value) })})` : shown;
}

function confidenceText(r) {
  const nb = r.neighbors;
  const base = t("{p} confidence", { p: pct(r.confidence) });
  if (!nb) return base;
  const who = nb.agree === nb.total ? t("all {n}", { n: nb.total }) : t("{a} of {n}", { a: nb.agree, n: nb.total });
  return `${base} &middot; ${t("{who} most similar people in the data agree", { who })}`;
}

const FEATURE_UNIT = {
  "Sleep Duration": " hrs", "Quality of Sleep": "/10", "Stress Level": "/10", "Physical Activity Level": " min",
  "Systolic BP": " mmHg", "Diastolic BP": " mmHg", "Heart Rate": " bpm", "Daily Steps": "",
};

function reliabilityNotice(rel) {
  if (rel.level !== "low") return "";
  const items = (rel.adjusted || []).map((a) => {
    const u = unit(FEATURE_UNIT[a.feature] || "");
    const msg = a.value < a.min
      ? "{name} {v}{u} is below the lowest value in the training data ({min} to {max}{u}), so the model used {used}{u} instead."
      : "{name} {v}{u} is above the highest value in the training data ({min} to {max}{u}), so the model used {used}{u} instead.";
    return t(msg, { name: FEATURE_LABEL[a.feature], v: a.value, u, min: a.min, max: a.max, used: a.used });
  });
  if (!items.length) items.push(t("This combination of values is unusual compared with the people in the training data."));
  return `<details class="notice warn" open>
    <summary><b>${esc(t("Heads-up: some of your values are outside what the model has seen"))}</b></summary>
    <ul>${items.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>
    <p class="small">${esc(t("Why? The model can only learn from the range of people in its training data, so instead of guessing it uses the closest value it knows. Treat this result as a rough guide."))}</p>
  </details>`;
}

function renderResult(r, person) {
  const panel = $("#resultPanel");
  const exp = r.explanation;
  const screened = store.get("screeningResult");
  panel.innerHTML = `
    <div class="card verdict ${classKey(r.prediction)} fade-in">
      <div>
        <div class="tag">${esc(t("Prediction"))} &middot; ${confidenceText(r)}</div>
        <div class="name">${esc(CLASS_LABEL[r.prediction])}</div>
        <p class="desc">${esc(t(r.description))}</p>
        ${r.note ? `<div class="notice">${esc(t(r.note))}</div>` : ""}
        ${reliabilityNotice(r.reliability)}
      </div>
      ${scoreRing(r.score.score, t(r.score.label))}
    </div>

    <div class="card two-col fade-in">
      <div>
        <h3>${esc(t("Probability of each condition"))}</h3>
        ${barRows(CLASSES.map((c) => ({ label: CLASS_LABEL[c], value: r.probabilities[c], text: pct(r.probabilities[c]), color: classColor(c) })))}
      </div>
      <div>
        <h3>${esc(t("Sleep score breakdown"))}</h3>
        ${barRows(r.score.breakdown.map((b) => ({ label: t(b.name), value: b.points / b.max, text: `${b.points}/${b.max}` })))}
      </div>
    </div>

    <div class="card fade-in">
      <h3>${esc(t("Why this result?"))} <span class="small muted">(${esc(t("Explainable AI - SHAP"))})</span></h3>
      <p class="small muted">${esc(t("An average person in the dataset has a {p} chance of \"{cls}\". Your values moved it to {q}:", {
        p: pct(exp.base_value), cls: CLASS_LABEL[exp.target_class], q: pct(r.probabilities[exp.target_class]) }))}</p>
      <ul class="why-list">${whySentences(exp)}</ul>
      <div class="chart-box tall"><canvas id="shapChart"></canvas></div>
    </div>

    <div class="card fade-in">
      <h3>${esc(t("Personalised recommendations"))}</h3>
      <ul class="tips">${r.tips.map((tip) => `
        <li><span class="badge ${tip.priority}">${esc(t(tip.category))}</span><span>${esc(t(tip.text))}</span></li>`).join("")}
      </ul>
    </div>

    <!-- GenAI Sleep Doctor Consultation -->
    <div class="card ai-card fade-in" id="aiDoctorCard">
      <div class="ai-header">
        <div class="ai-badge">
          <span class="sparkle">&#10024;</span>
          <span>${esc(t("GenAI Sleep Consultant"))}</span>
        </div>
        <span class="small muted source-tag" id="aiSourceTag">${esc(t("100% Free Built-in / Gemini 1.5 Flash"))}</span>
      </div>
      <h3>${esc(t("Dr. SleepSense Clinical AI Consultation"))}</h3>
      <p class="small muted">${esc(t("Synthesizes your biometrics, ML predictions, and circadian biology into an actionable medical report."))}</p>
      
      <div class="ai-input-group">
        <input type="text" id="aiUserQuery" placeholder="${esc(t("Ask a specific question (e.g., Why do I wake up at 3 AM?)..."))}" class="ai-query-input">
        <button class="btn primary ai-btn" id="askAiBtn" type="button">
          <span class="sparkle">&#10024;</span> <span>${esc(t("Generate AI Consultation"))}</span>
        </button>
      </div>
      <details class="small muted ai-key-toggle">
        <summary>${esc(t("Gemini API Key (Optional)"))}</summary>
        <p class="tiny muted">${esc(t("Leave blank for 100% Free on-device clinical AI, or paste your free Google Gemini API key:"))}</p>
        <input type="password" id="geminiApiKeyInput" placeholder="AIzaSy..." class="small-input">
      </details>
      <div id="aiOutputBox" class="ai-output" hidden></div>
    </div>

    <div class="next-steps fade-in">
      <a class="card next-card" href="#screening">
        <span class="next-icon" aria-hidden="true">&#129658;</span>
        <span><b>${esc(t(screened ? "Doctor screening done" : "Should you see a doctor?"))}</b>
          <span class="small muted">${esc(t(screened ? "Your screening answers are added to the PDF report." : "Take the 2-minute screening doctors use (STOP-BANG + insomnia check)."))}</span></span>
      </a>
      <a class="card next-card" href="#planner">
        <span class="next-icon" aria-hidden="true">&#127769;</span>
        <span><b>${esc(t("Plan your bedtime"))}</b>
          <span class="small muted">${esc(t("Best bedtimes for your wake-up time, plus caffeine and screen cut-offs."))}</span></span>
      </a>
    </div>

    <div class="card fade-in">
      <div class="actions">
        <button class="btn primary" id="pdfBtn">
          <svg viewBox="0 0 24 24"><path d="M12 4v12m0 0l-4-4m4 4l4-4M4 20h16"/></svg>${esc(t("Download PDF report"))}</button>
        <a class="btn ghost" href="#whatif">${esc(t("Try the What-If simulator"))}</a>
      </div>
      ${getLang() !== "en" ? `<p class="small muted" style="margin-top:.5rem">${esc(t("The PDF report is in English."))}</p>` : ""}
      <div class="save-row">
        <label class="small muted">${esc(t("Save this check to your diary"))}
          <input type="date" id="saveDate" value="${today()}" max="${today()}"></label>
        <input type="text" id="saveNote" placeholder="${esc(t("Note (optional)"))}" maxlength="200">
        <button class="btn ghost" id="saveDiaryBtn">${esc(t("Save to diary"))}</button>
      </div>
    </div>`;

  // SHAP bar chart: red = pushes towards a disorder, green = towards healthy
  const top = exp.contributions.slice(0, 8);
  const healthyTarget = exp.target_class === "None";
  const targetLabel = CLASS_LABEL[exp.target_class];
  renderChart("shapChart", {
    type: "bar",
    data: {
      labels: top.map(valueLabel),
      datasets: [{
        data: top.map((c) => +(c.impact * 100).toFixed(2)),
        backgroundColor: top.map((c) => ((c.impact > 0) !== healthyTarget ? cssVar("--bad") : cssVar("--good"))),
        borderRadius: 6,
      }],
    },
    options: {
      indexAxis: "y",
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { label: (ctx) => t("{v} points towards \"{cls}\"", { v: `${ctx.raw > 0 ? "+" : ""}${ctx.raw}`, cls: targetLabel }) } },
      },
      scales: { x: { title: { display: true, text: t("Impact on probability of \"{cls}\" (points)", { cls: targetLabel }) } } },
    },
  });

  $("#pdfBtn").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    setBusy(btn, true, t("Creating PDF..."));
    try {
      const screening = screeningForReport();
      downloadBlob(await api.report(screening ? { ...person, screening } : person), "SleepSense_Report.pdf");
      toast(t("Report downloaded"));
    } catch (err) { toast(err.message); } finally { setBusy(btn, false); }
  });

  $("#saveDiaryBtn").addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    setBusy(btn, true, t("Saving..."));
    try {
      await api.diaryAdd({ entry_date: $("#saveDate").value || today(), note: $("#saveNote").value, person });
      toast(t("Saved to your sleep diary"));
      btn.textContent = t("Saved");
      btn.disabled = true;
      return;
    } catch (err) { toast(err.message); }
    setBusy(btn, false);
  });

  // Wire up GenAI Sleep Doctor
  const askBtn = $("#askAiBtn");
  if (askBtn) {
    askBtn.addEventListener("click", async () => {
      const qInput = $("#aiUserQuery");
      const keyInput = $("#geminiApiKeyInput");
      const outBox = $("#aiOutputBox");
      const sourceTag = $("#aiSourceTag");
      
      const query = qInput ? qInput.value.trim() : "";
      const apiKey = keyInput ? keyInput.value.trim() : "";
      if (apiKey) store.set("geminiApiKey", apiKey);

      setBusy(askBtn, true, t("Consulting AI Specialist..."));
      try {
        const aiRes = await api.consultAI({
          person,
          prediction: r.prediction,
          confidence: r.confidence,
          probabilities: r.probabilities,
          explanation: exp ? exp.contributions : null,
          user_query: query || null,
          language: getLang(),
          api_key: apiKey || store.get("geminiApiKey") || null,
        });

        if (sourceTag) sourceTag.textContent = aiRes.source;
        if (outBox) {
          outBox.innerHTML = renderMarkdownText(aiRes.consultation);
          outBox.hidden = false;
          outBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
      } catch (err) {
        toast(err.message);
      } finally {
        setBusy(askBtn, false);
      }
    });
  }
}

function renderMarkdownText(text) {
  if (!text) return "";
  const lines = text.split(/\r?\n/);
  let html = "";
  let inList = false;

  for (let rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      continue;
    }

    if (line.startsWith("### ")) {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<h4 class="ai-sec-title">${formatInline(line.replace(/^###\s*/, ""))}</h4>`;
    } else if (line.startsWith("## ")) {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<h3 class="ai-sec-title">${formatInline(line.replace(/^##\s*/, ""))}</h3>`;
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!inList) {
        html += `<ul class="ai-list">`;
        inList = true;
      }
      html += `<li>${formatInline(line.replace(/^[-*]\s*/, ""))}</li>`;
    } else {
      if (inList) { html += "</ul>"; inList = false; }
      html += `<p class="ai-para">${formatInline(line)}</p>`;
    }
  }

  if (inList) html += "</ul>";
  return html;
}

function formatInline(str) {
  return esc(str)
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>");
}

export const getLastPerson = () => lastPerson || store.get("profile");
