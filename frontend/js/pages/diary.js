// Sleep diary: daily log stored in the backend's SQLite database.
import { api } from "../api.js";
import {
  $, CLASS_LABEL, bindOutputs, classColor, classKey, cssVar, esc, readForm, renderChart,
  setBusy, statCard, store, toast, today,
} from "../ui.js";
import { attachHelpers } from "../helpers.js";
import { t } from "../i18n.js";

const DEFAULT_PROFILE = { gender: "Male", age: 30, bmi: "Normal", systolic: 120, diastolic: 80, heart_rate: 70 };

export function initDiary() {
  const form = $("#diaryForm");
  form.elements.entry_date.value = today();
  form.elements.entry_date.max = today();
  bindOutputs(form);
  attachHelpers(form);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    $("#diaryError").textContent = "";
    const { entry_date, note, ...daily } = readForm(form);
    const profile = store.get("profile") || DEFAULT_PROFILE;
    const person = { ...profile, ...daily };
    const btn = form.querySelector("button[type=submit]");
    setBusy(btn, true, t("Saving..."));
    try {
      await api.diaryAdd({ entry_date, note, person });
      form.elements.note.value = "";
      toast(t("Diary entry saved"));
      await showDiary();
    } catch (err) {
      $("#diaryError").textContent = err.message;
    } finally {
      setBusy(btn, false);
    }
  });

  $("#diaryTable").addEventListener("click", async (e) => {
    const id = e.target.dataset?.delete;
    if (!id || !confirm(t("Delete this diary entry?"))) return;
    try {
      await api.diaryDelete(id);
      toast(t("Entry deleted"));
      await showDiary();
    } catch (err) { toast(err.message); }
  });
}

const avg = (arr, k) => (arr.length ? arr.reduce((s, e) => s + e[k], 0) / arr.length : null);

export async function showDiary() {
  const profile = store.get("profile");
  $("#diaryProfileNote").innerHTML = profile
    ? esc(t("Age, BMI, blood pressure and heart rate are taken from your last check."))
    : t("No check done yet, so default values are used for age, BMI and blood pressure. <a href=\"#check\">Do a check</a> first for better predictions.");

  let entries;
  try { entries = await api.diaryList(); } catch (err) {
    $("#diaryTable").innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
    return;
  }

  const last7 = entries.slice(-7), prev7 = entries.slice(-14, -7);
  const a7 = avg(last7, "score"), p7 = avg(prev7, "score");
  const trend = a7 !== null && p7 !== null ? a7 - p7 : null;
  const counts = entries.reduce((m, e) => ((m[e.prediction] = (m[e.prediction] || 0) + 1), m), {});
  const common = Object.entries(counts).sort((x, y) => y[1] - x[1])[0];

  $("#diaryStats").innerHTML = [
    statCard(t("Entries"), entries.length),
    statCard(t("Avg sleep (last 7)"), a7 === null ? "-" : `${avg(last7, "sleep_duration").toFixed(1)} ${t("h")}`),
    statCard(t("Avg score (last 7)"), a7 === null ? "-" : Math.round(a7),
      trend === null ? "" : t(trend >= 0 ? "Up {d} vs previous 7" : "Down {d} vs previous 7", { d: Math.abs(trend).toFixed(1) })),
    statCard(t("Most frequent result"), common ? CLASS_LABEL[common[0]] : "-"),
  ].join("");

  if (!entries.length) {
    $("#diaryTable").innerHTML = `<p class="muted">${esc(t("No entries yet. Add your first one using the form."))}</p>`;
  } else {
    $("#diaryTable").innerHTML = `<div class="scroll-y"><table>
      <thead><tr><th>${esc(t("Date"))}</th><th class="num">${esc(t("Sleep"))}</th><th class="num">${esc(t("Quality"))}</th><th class="num">${esc(t("Stress"))}</th>
        <th class="num">${esc(t("Steps"))}</th><th class="num">${esc(t("Score"))}</th><th>${esc(t("Prediction"))}</th><th>${esc(t("Note"))}</th><th></th></tr></thead>
      <tbody>${[...entries].reverse().map((e) => `<tr>
        <td>${esc(e.entry_date)}</td><td class="num">${e.sleep_duration.toFixed(1)} ${esc(t("h"))}</td>
        <td class="num">${e.sleep_quality}</td><td class="num">${e.stress}</td>
        <td class="num">${e.daily_steps.toLocaleString("en-IN")}</td><td class="num"><b>${e.score}</b></td>
        <td><span class="pill ${classKey(e.prediction)}">${esc(CLASS_LABEL[e.prediction])}</span></td>
        <td>${esc(e.note)}</td>
        <td><button class="link-btn" data-delete="${e.id}" aria-label="${esc(t("Delete entry"))}">${esc(t("Delete"))}</button></td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  renderChart("diaryChart", {
    type: "line",
    data: {
      labels: entries.map((e) => e.entry_date),
      datasets: [
        { label: t("Sleep Score"), data: entries.map((e) => e.score), yAxisID: "y", borderColor: cssVar("--primary"),
          backgroundColor: cssVar("--primary") + "33", fill: true, tension: .3, pointRadius: 4,
          pointBackgroundColor: entries.map((e) => classColor(e.prediction)) },
        { label: t("Sleep hours"), data: entries.map((e) => e.sleep_duration), yAxisID: "y1",
          borderColor: cssVar("--insomnia"), borderDash: [6, 4], tension: .3, pointRadius: 3 },
      ],
    },
    options: {
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "bottom" } },
      scales: {
        y: { min: 0, max: 100, title: { display: true, text: t("Score") } },
        y1: { position: "right", min: 3, max: 12, grid: { drawOnChartArea: false }, title: { display: true, text: t("Hours") } },
      },
    },
  });
}
