// Batch prediction: upload a CSV, predict every row, download the results.
import { api } from "../api.js";
import { $, CLASSES, CLASS_LABEL, classKey, downloadBlob, esc, pct, statCard, toast } from "../ui.js";
import { t } from "../i18n.js";

const SAMPLE_CSV = `Person ID,Gender,Age,Occupation,Sleep Duration,Quality of Sleep,Physical Activity Level,Stress Level,BMI Category,Blood Pressure,Heart Rate,Daily Steps
1,Female,29,Engineer,7.9,8,75,3,Normal,118/76,65,8500
2,Male,44,Salesperson,5.9,4,30,8,Overweight,130/85,72,4000
3,Female,52,Nurse,6.1,6,90,8,Overweight,140/95,75,10000
4,Male,35,Doctor,7.2,7,60,5,Normal,125/80,70,7000
5,Male,48,Teacher,6.4,5,40,7,Obese,138/92,82,3500
`;

let lastRows = null, lastResult = null, lastName = "";

export function initBatch() {
  const input = $("#batchFile"), zone = $("#dropzone");
  input.addEventListener("change", () => input.files[0] && upload(input.files[0]));
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("over"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("over");
    if (e.dataTransfer.files[0]) upload(e.dataTransfer.files[0]);
  });
  $("#sampleCsvBtn").addEventListener("click", () =>
    downloadBlob(new Blob([SAMPLE_CSV], { type: "text/csv" }), "sleepsense_sample.csv"));
  $("#batchResult").addEventListener("click", (e) => {
    if (e.target.id === "downloadResults") downloadResults();
  });
}

// Called by the router (e.g. after a language change)
export function rerenderBatch() {
  if (lastResult) render(lastResult, lastName);
}

async function upload(file) {
  $("#batchError").textContent = "";
  $("#batchResult").innerHTML = `<p class="muted"><span class="spinner" style="display:inline-block;vertical-align:middle"></span> ${esc(t("Predicting {name}...", { name: file.name }))}</p>`;
  try {
    const r = await api.batch(file);
    lastRows = r.rows;
    lastResult = r;
    lastName = file.name;
    render(r, file.name);
  } catch (err) {
    $("#batchResult").innerHTML = "";
    $("#batchError").textContent = err.message;
  } finally {
    $("#batchFile").value = "";
  }
}

function render(r, name) {
  const hasActual = r.accuracy !== null;
  $("#batchResult").innerHTML = `
    <div class="stats fade-in" style="margin-top:1rem">
      ${statCard(t("Rows"), r.total, t("{n} invalid", { n: r.invalid }))}
      ${CLASSES.map((c) => statCard(CLASS_LABEL[c], r.counts[c] || 0, r.valid ? pct((r.counts[c] || 0) / r.valid) : "")).join("")}
      ${hasActual ? statCard(t("Agreement with labels"), pct(r.accuracy), t("not a test score if these rows were used in training")) : ""}
    </div>
    <div class="card fade-in">
      <div class="page-head" style="margin-bottom:.6rem"><h3>${esc(t("Results: {name}", { name }))}</h3>
        <button class="btn ghost" id="downloadResults">${esc(t("Download results CSV"))}</button></div>
      <div class="table-wrap scroll-y"><table>
        <thead><tr><th class="num">${esc(t("Row"))}</th><th>${esc(t("Prediction"))}</th><th class="num">${esc(t("Confidence"))}</th>
          ${CLASSES.map((c) => `<th class="num">P(${esc(CLASS_LABEL[c])})</th>`).join("")}
          <th class="num">${esc(t("Sleep score"))}</th>${hasActual ? `<th>${esc(t("Actual"))}</th>` : ""}</tr></thead>
        <tbody>${r.rows.map((row) => row.error
          ? `<tr><td class="num">${row.row}</td><td colspan="${hasActual ? 7 : 6}" class="muted">${esc(t(row.error))}</td></tr>`
          : `<tr><td class="num">${row.row}</td>
              <td><span class="pill ${classKey(row.prediction)}">${esc(CLASS_LABEL[row.prediction])}</span></td>
              <td class="num">${pct(row.confidence)}</td>
              ${CLASSES.map((c) => `<td class="num">${pct(row.probabilities[c])}</td>`).join("")}
              <td class="num">${row.score}</td>
              ${hasActual ? `<td>${esc(CLASS_LABEL[row.actual] || row.actual)} ${row.actual === row.prediction ? "&#10003;" : "&#10007;"}</td>` : ""}
            </tr>`).join("")}</tbody></table></div>
    </div>`;
}

function downloadResults() {
  if (!lastRows) return;
  const header = ["row", "prediction", "confidence", ...CLASSES.map((c) => `p_${c.replace(" ", "_").toLowerCase()}`), "sleep_score", "actual", "error"];
  const lines = lastRows.map((r) => [
    r.row, r.prediction ?? "", r.confidence ?? "", ...CLASSES.map((c) => r.probabilities?.[c] ?? ""),
    r.score ?? "", r.actual ?? "", r.error ?? "",
  ].join(","));
  downloadBlob(new Blob([[header.join(","), ...lines].join("\n")], { type: "text/csv" }), "sleepsense_predictions.csv");
  toast(t("Results downloaded"));
}
