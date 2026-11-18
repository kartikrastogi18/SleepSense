// What-If simulator: change habits with sliders and compare against the baseline live.
import { api } from "../api.js";
import { $, CLASSES, CLASS_LABEL, classColor, classKey, cssVar, esc, pct, renderChart, syncOutputs } from "../ui.js";
import { t } from "../i18n.js";
import { SAMPLES, getLastPerson } from "./check.js";

const CONTROLS = [
  { name: "sleep_duration", label: "Sleep duration", min: 3, max: 12, step: 0.1, unit: " hrs" },
  { name: "sleep_quality", label: "Sleep quality", min: 1, max: 10, step: 1, unit: " / 10" },
  { name: "stress", label: "Stress level", min: 1, max: 10, step: 1, unit: " / 10" },
  { name: "activity", label: "Physical activity", min: 0, max: 150, step: 5, unit: " min/day" },
  { name: "daily_steps", label: "Daily steps", min: 0, max: 20000, step: 250, unit: " steps" },
  { name: "heart_rate", label: "Heart rate", min: 45, max: 110, step: 1, unit: " bpm" },
  { name: "systolic", label: "Systolic BP", min: 90, max: 180, step: 1, unit: " mmHg" },
  { name: "diastolic", label: "Diastolic BP", min: 55, max: 120, step: 1, unit: " mmHg" },
];

let baseline = null, baseResult = null, current = null, timer = null, usingSample = false, requestCounter = 0;

export async function showWhatIf() {
  const person = getLastPerson();
  usingSample = !person;
  baseline = { ...(person || SAMPLES.insomnia) };
  current = { ...baseline };
  renderControls();
  $("#whatifResult").innerHTML = ""; // rebuild the chart (e.g. after a theme or language change)
  try {
    baseResult = await api.predict(baseline, false);
    await update();
  } catch (err) {
    $("#whatifResult").innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
  }
}

export function initWhatIf() {
  $("#whatifReset").addEventListener("click", () => {
    current = { ...baseline };
    renderControls();
    update();
  });
}

function renderControls() {
  const box = $("#whatifControls");
  box.innerHTML = `
    <h3>${esc(t("Adjust your habits"))}</h3>
    ${usingSample ? `<p class="small muted">${t("No check found yet, so a sample Insomnia profile is used. Do a check on the <a href=\"#check\">Check Sleep</a> page to use your own values.")}</p>` : ""}
    <form class="form" id="whatifForm" onsubmit="return false">
      ${CONTROLS.map((c) => `
        <label class="slider">${esc(t(c.label))} <output data-for="${c.name}" data-unit="${c.unit}"></output>
          <input name="${c.name}" type="range" min="${c.min}" max="${c.max}" step="${c.step}"
            value="${Math.min(c.max, Math.max(c.min, current[c.name]))}">
        </label>`).join("")}
      <label>${esc(t("BMI category"))}
        <select name="bmi">${["Normal", "Overweight", "Obese"].map((b) => `<option value="${b}" ${b === current.bmi ? "selected" : ""}>${esc(t(b))}</option>`).join("")}</select>
      </label>
    </form>`;
  const form = $("#whatifForm");
  syncOutputs(form);
  form.addEventListener("input", (e) => {
    const el = e.target;
    current[el.name] = el.type === "range" ? Number(el.value) : el.value;
    syncOutputs(form);
    clearTimeout(timer);
    timer = setTimeout(update, 150);
  });
}

async function update() {
  const out = $("#whatifResult");
  if (current.diastolic >= current.systolic) {
    out.querySelector(".wi-warn")?.remove();
    out.insertAdjacentHTML("afterbegin", `<p class="form-error wi-warn">${esc(t("Diastolic BP must be lower than systolic BP."))}</p>`);
    return;
  }
  const reqId = ++requestCounter;
  let r;
  try { r = await api.predict(current, false); } catch (err) {
    out.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
    return;
  }
  if (reqId !== requestCounter) return; // a newer slider change is already on its way
  out.querySelector(".wi-warn")?.remove();
  const b = baseResult;
  const ds = r.score.score - b.score.score;
  const changed = CONTROLS.filter((c) => current[c.name] !== baseline[c.name])
    .map((c) => `${esc(t(c.label))}: ${baseline[c.name]} &rarr; <b>${current[c.name]}</b>`);
  if (current.bmi !== baseline.bmi) changed.push(`${esc(t("BMI"))}: ${esc(t(baseline.bmi))} &rarr; <b>${esc(t(current.bmi))}</b>`);

  let message;
  if (r.prediction !== b.prediction) {
    message = r.prediction === "None"
      ? t("With these changes the model no longer predicts <b>{cls}</b>.", { cls: esc(CLASS_LABEL[b.prediction]) })
      : t("With these changes the prediction becomes <b>{cls}</b>.", { cls: esc(CLASS_LABEL[r.prediction]) });
  } else {
    const d = r.probabilities[b.prediction] - b.probabilities[b.prediction];
    message = changed.length
      ? t("Prediction stays <b>{cls}</b>; its probability changed by {d} points.", { cls: esc(CLASS_LABEL[r.prediction]), d: `${d >= 0 ? "+" : ""}${(d * 100).toFixed(1)}` })
      : esc(t("Move a slider to see how the prediction changes."));
  }

  // Build the layout once; afterwards only the text and chart data change (no flicker)
  if (!out.querySelector("#whatifChart")) {
    out.innerHTML = `<div id="wiText"></div>
      <div class="chart-box"><canvas id="whatifChart"></canvas></div>
      <p class="small muted" id="wiChanges" style="margin-top:.8rem"></p>`;
  }
  $("#wiText").innerHTML = `
    <div class="compare-head">
      <div class="box ${classKey(b.prediction)}"><div class="small muted">${esc(t("Your current habits"))}</div>
        <div class="name">${esc(CLASS_LABEL[b.prediction])}</div><div class="small">${esc(t("Score"))} ${b.score.score}/100 &middot; ${pct(b.confidence)}</div></div>
      <div class="box ${classKey(r.prediction)}"><div class="small muted">${esc(t("With changes"))}</div>
        <div class="name">${esc(CLASS_LABEL[r.prediction])}</div>
        <div class="small">${esc(t("Score"))} ${r.score.score}/100 <span class="delta ${ds >= 0 ? "down" : "up"}">(${ds >= 0 ? "+" : ""}${ds})</span> &middot; ${pct(r.confidence)}</div></div>
    </div>
    <p>${message}</p>`;
  $("#wiChanges").innerHTML = changed.length ? `${esc(t("Changes"))}: ${changed.join(" &middot; ")}` : "";

  const before = CLASSES.map((c) => +(b.probabilities[c] * 100).toFixed(1));
  const after = CLASSES.map((c) => +(r.probabilities[c] * 100).toFixed(1));
  const existing = window.Chart?.getChart("whatifChart");
  if (existing) {
    existing.data.datasets[0].data = before;
    existing.data.datasets[1].data = after;
    existing.update();
    return;
  }
  const curLabel = t("Current habits"), newLabel = t("With changes");
  renderChart("whatifChart", {
    type: "bar",
    data: {
      labels: CLASSES.map((c) => CLASS_LABEL[c]),
      datasets: [
        { label: curLabel, data: before, backgroundColor: cssVar("--muted") + "88", borderRadius: 6 },
        { label: newLabel, data: after, backgroundColor: CLASSES.map(classColor), borderRadius: 6 },
      ],
    },
    options: {
      animation: { duration: 250 },
      plugins: {
        legend: { position: "bottom", labels: { generateLabels: () => [
          { text: curLabel, fillStyle: cssVar("--muted"), strokeStyle: "transparent", fontColor: cssVar("--muted"), datasetIndex: 0 },
          { text: t("With changes (coloured by condition)"), fillStyle: cssVar("--primary"), strokeStyle: "transparent", fontColor: cssVar("--muted"), datasetIndex: 1 },
        ] } },
        tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${ctx.raw}%` } },
      },
      scales: { y: { min: 0, max: 100, title: { display: true, text: t("Probability (%)") } } },
    },
  });
}
