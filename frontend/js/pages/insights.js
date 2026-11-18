// Data Insights page: charts built from /api/insights (EDA on the training data).
import { api } from "../api.js";
import { $, CLASSES, CLASS_LABEL, FEATURE_LABEL, classColor, esc, renderChart, statCard } from "../ui.js";
import { t } from "../i18n.js";

let data = null;

function stacked(canvasId, block, { horizontal = false, percent = false, translateLabels = false } = {}) {
  const datasets = CLASSES.map((c) => {
    let values = block.series[c];
    if (percent) {
      values = values.map((v, i) => {
        const total = CLASSES.reduce((s, k) => s + block.series[k][i], 0);
        return total ? +((v / total) * 100).toFixed(1) : 0;
      });
    }
    return { label: CLASS_LABEL[c], data: values, backgroundColor: classColor(c), borderRadius: 4 };
  });
  const valueAxis = { stacked: true, ...(percent ? { max: 100, title: { display: true, text: t("% of people") } } : { title: { display: true, text: t("People") } }) };
  renderChart(canvasId, {
    type: "bar",
    data: { labels: translateLabels ? block.labels.map((l) => t(l)) : block.labels, datasets },
    options: {
      indexAxis: horizontal ? "y" : "x",
      plugins: { legend: { position: "bottom" } },
      scales: horizontal ? { x: valueAxis, y: { stacked: true } } : { x: { stacked: true }, y: valueAxis },
    },
  });
}

function heatColor(v) {
  // blue for negative, red for positive correlation
  const a = Math.min(1, Math.abs(v));
  return v >= 0 ? `rgba(239, 68, 68, ${a * 0.75})` : `rgba(59, 130, 246, ${a * 0.75})`;
}

export async function showInsights() {
  if (!data) {
    try { data = await api.insights(); } catch (err) {
      $("#insightStats").innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
      return;
    }
  }
  const s = data.summary;
  $("#insightStats").innerHTML = [
    statCard(t("People"), s.rows, t("{n} columns", { n: s.columns })),
    statCard(t("Duplicate rows"), s.duplicate_rows, t("kept together when splitting")),
    statCard(t("Avg sleep"), `${s.avg_sleep} ${t("h")}`),
    statCard(t("Avg stress"), `${s.avg_stress} / 10`),
  ].join("");

  renderChart("chClass", {
    type: "doughnut",
    data: {
      labels: CLASSES.map((c) => CLASS_LABEL[c]),
      datasets: [{ data: CLASSES.map((c) => data.class_counts[c]), backgroundColor: CLASSES.map(classColor), borderWidth: 0 }],
    },
    options: { cutout: "62%", plugins: { legend: { position: "bottom" } } },
  });
  stacked("chStress", data.by_stress, { percent: true });
  stacked("chSleep", data.by_sleep_hours, { percent: true });
  stacked("chBmi", data.by_bmi, { percent: true, translateLabels: true });
  stacked("chOcc", data.by_occupation, { horizontal: true, translateLabels: true });

  const f = data.averages.features;
  $("#avgTable").innerHTML = `<table><thead><tr><th>${esc(t("Feature"))}</th>${CLASSES.map((c) => `<th class="num">${esc(CLASS_LABEL[c])}</th>`).join("")}</tr></thead>
    <tbody>${f.map((name, i) => `<tr><td>${esc(FEATURE_LABEL[name])}</td>${CLASSES.map((c) =>
      `<td class="num">${data.averages.rows[c][i].toLocaleString("en-IN")}</td>`).join("")}</tr>`).join("")}</tbody></table>`;

  const cf = data.correlation.features;
  $("#corrTable").innerHTML = `<table class="heat"><thead><tr><th></th>${cf.map((n) => `<th title="${esc(FEATURE_LABEL[n])}">${esc(FEATURE_LABEL[n])}</th>`).join("")}</tr></thead>
    <tbody>${data.correlation.matrix.map((row, i) => `<tr><th>${esc(FEATURE_LABEL[cf[i]])}</th>${row.map((v) =>
      `<td style="background:${heatColor(v)}">${v.toFixed(2)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
