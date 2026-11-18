// Model page: algorithm comparison and evaluation metrics from /api/model.
import { api } from "../api.js";
import { $, CLASSES, CLASS_LABEL, FEATURE_LABEL, cssVar, esc, pct, renderChart, statCard } from "../ui.js";
import { t } from "../i18n.js";

let m = null;

// Sanity-check expectations look like "None" or "not Insomnia"
const expectedLabel = (e) => (e.startsWith("not ") ? t("not {cls}", { cls: CLASS_LABEL[e.slice(4)] }) : CLASS_LABEL[e]);

export async function showModel() {
  if (!m) {
    try { m = await api.model(); } catch (err) {
      $("#modelStats").innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
      return;
    }
  }
  const d = m.dataset;
  $("#modelStats").innerHTML = [
    statCard(t("Selected model"), m.best_model, t("best CV F1 that passes all behaviour checks")),
    statCard(t("Test accuracy"), pct(m.test.accuracy), t("on {n} unseen rows", { n: d.test_rows })),
    statCard(t("Test F1 (macro)"), m.test.f1_macro.toFixed(3), t("balances all 3 classes")),
    statCard(t("Train / Test"), `${d.train_rows} / ${d.test_rows}`, t("{rows} rows, {unique} unique", { rows: d.rows, unique: d.unique_rows })),
  ].join("");

  const names = m.comparison.map((r) => r.model);
  renderChart("chCompare", {
    type: "bar",
    data: {
      labels: names,
      datasets: [
        { label: t("CV accuracy"), data: m.comparison.map((r) => +(r.cv_accuracy * 100).toFixed(1)), backgroundColor: cssVar("--primary"), borderRadius: 5 },
        { label: t("CV F1 (macro)"), data: m.comparison.map((r) => +(r.cv_f1_macro * 100).toFixed(1)), backgroundColor: cssVar("--none"), borderRadius: 5 },
        { label: t("Test accuracy"), data: m.comparison.map((r) => +(r.test_accuracy * 100).toFixed(1)), backgroundColor: cssVar("--insomnia"), borderRadius: 5 },
      ],
    },
    options: {
      plugins: { legend: { position: "bottom" }, tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${c.raw}%` } } },
      scales: { y: { min: 50, max: 100, title: { display: true, text: "%" } } },
    },
  });

  $("#compareTable").innerHTML = `<table><thead><tr><th>${esc(t("Algorithm"))}</th><th class="num">${esc(t("CV accuracy"))}</th>
    <th class="num">CV F1</th><th class="num">${esc(t("Test accuracy"))}</th><th class="num">Test F1</th><th class="num">${esc(t("Behaviour checks"))}</th></tr></thead>
    <tbody>${m.comparison.map((r) => `<tr class="${r.model === m.best_model ? "best" : ""}">
      <td>${esc(r.model)}${r.model === m.best_model ? " &#9733;" : ""}</td>
      <td class="num">${pct(r.cv_accuracy)} <span class="muted small">&plusmn;${(r.cv_accuracy_std * 100).toFixed(1)}</span></td>
      <td class="num">${r.cv_f1_macro.toFixed(3)}</td><td class="num">${pct(r.test_accuracy)}</td>
      <td class="num">${r.test_f1_macro.toFixed(3)}</td>
      <td class="num"><span class="${r.sanity_passed === r.sanity_total ? "down" : "up"}">${r.sanity_passed}/${r.sanity_total}</span></td></tr>`).join("")}</tbody></table>`;

  $("#sanityChecks").innerHTML = `<table><thead><tr><th>${esc(t("Profile"))}</th><th>${esc(t("Expected"))}</th><th>${esc(t("Model says"))}</th><th></th></tr></thead>
    <tbody>${m.sanity_checks.map((c) => `<tr><td style="white-space:normal">${esc(t(c.name))}</td>
      <td>${esc(expectedLabel(c.expected))}</td><td>${esc(CLASS_LABEL[c.predicted])}</td>
      <td class="${c.passed ? "down" : "up"}">${c.passed ? `&#10003; ${esc(t("pass"))}` : `&#10007; ${esc(t("fail"))}`}</td></tr>`).join("")}</tbody></table>`;

  // Confusion matrix: rows = actual, columns = predicted
  const cm = m.test.confusion_matrix;
  let html = `<div class="cm"><div class="h">${esc(t("Actual"))} &darr; / ${esc(t("Predicted"))} &rarr;</div>${CLASSES.map((c) => `<div class="h">${esc(CLASS_LABEL[c])}</div>`).join("")}`;
  cm.forEach((row, i) => {
    const total = row.reduce((a, b) => a + b, 0) || 1;
    html += `<div class="h">${esc(CLASS_LABEL[CLASSES[i]])}</div>`;
    row.forEach((v, j) => {
      const a = v / total;
      const color = i === j ? `rgba(34,197,94,${0.15 + a * 0.6})` : v ? `rgba(239,68,68,${0.15 + a * 0.6})` : "var(--surface-2)";
      html += `<div class="cell" style="background:${color}" title="${v} / ${total}">${v}</div>`;
    });
  });
  $("#confMatrix").innerHTML = html + `</div><p class="small muted" style="margin-top:.6rem">${esc(t("Green diagonal = correct predictions, red = mistakes."))}</p>`;

  $("#classReport").innerHTML = `<table><thead><tr><th>${esc(t("Class"))}</th><th class="num">${esc(t("Precision"))}</th><th class="num">${esc(t("Recall"))}</th>
    <th class="num">F1</th><th class="num">${esc(t("Support"))}</th></tr></thead><tbody>${CLASSES.map((c) => {
      const r = m.test.report[c];
      return `<tr><td>${esc(CLASS_LABEL[c])}</td><td class="num">${r.precision.toFixed(2)}</td><td class="num">${r.recall.toFixed(2)}</td>
        <td class="num">${r["f1-score"].toFixed(2)}</td><td class="num">${r.support}</td></tr>`;
    }).join("")}</tbody></table>
    <p class="small muted" style="margin-top:.6rem">${t("<b>Precision</b>: of those predicted as this class, how many were right. <b>Recall</b>: of the people who really have it, how many were found.")}</p>`;

  const imp = m.feature_importance;
  renderChart("chImportance", {
    type: "bar",
    data: {
      labels: imp.map((f) => FEATURE_LABEL[f.feature]),
      datasets: [{ data: imp.map((f) => f.importance), backgroundColor: cssVar("--primary"), borderRadius: 5 }],
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: t("Drop in F1 score") } } } },
  });

  const tu = m.tuning, sm = m.smote;
  const params = Object.entries(tu.best_params).map(([k, v]) => `${k}=${v}`).join(", ");
  $("#pipelineInfo").innerHTML = `
    <div class="kv">
      <div><span>${esc(t("Split method"))}</span><b>${esc(t("Group-aware 80/20 (duplicates kept together)"))}</b></div>
      <div><span>${esc(t("Validation"))}</span><b>5-fold Stratified Group K-Fold</b></div>
      <div><span>${esc(t("SMOTE (class balancing)"))}</span><b>F1 ${sm.without_smote.toFixed(3)} &rarr; ${sm.with_smote.toFixed(3)} ${esc(t(sm.used ? "(used)" : "(not used)"))}</b></div>
      <div><span>${esc(t("Tuning (GridSearchCV)"))}</span><b>${esc(params)}</b></div>
      <div><span>${esc(t("CV F1 before / after tuning"))}</span><b>${tu.cv_f1_before.toFixed(3)} / ${tu.cv_f1_after.toFixed(3)} ${esc(t(tu.accepted ? "(tuned kept)" : "(default kept)"))}</b></div>
      <div><span>${esc(t("Trained"))}</span><b>${new Date(m.trained_at).toLocaleString()}</b></div>
    </div>
    <ol class="steps-list">
      <li>${esc(t("Clean data: split blood pressure, merge \"Normal Weight\" into \"Normal\", drop Occupation and Age (dataset bias / limited age range)."))}</li>
      <li>${esc(t("One-hot encode text columns, standard-scale numbers."))}</li>
      <li>${esc(t("Try SMOTE class balancing (kept only if it helps)."))}</li>
      <li>${esc(t("Compare 7 algorithms with group cross-validation."))}</li>
      <li>${esc(t("Select the best CV score among models that pass all behaviour checks."))}</li>
      <li>${esc(t("Tune it with GridSearchCV, then test on unseen data."))}</li>
      <li>${esc(t("Explain each prediction with SHAP values."))}</li>
    </ol>`;
}
