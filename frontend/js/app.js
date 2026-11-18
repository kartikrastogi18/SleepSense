// Entry point: loads metadata, sets up the tab router, theme and language toggles.
import { api } from "./api.js";
import { $, $$, esc } from "./ui.js";
import { applyStatic, getLang, onLangChange, setLang, t } from "./i18n.js";
import { initCheck, rerenderCheck } from "./pages/check.js";
import { initScreening, showScreening } from "./pages/screening.js";
import { initPlanner, showPlanner } from "./pages/planner.js";
import { initWhatIf, showWhatIf } from "./pages/whatif.js";
import { initDiary, showDiary } from "./pages/diary.js";
import { showInsights } from "./pages/insights.js";
import { showModel } from "./pages/model.js";
import { initBatch, rerenderBatch } from "./pages/batch.js";
import { refreshAllLevels } from "./helpers.js";

const PAGES = {
  check: rerenderCheck,
  screening: showScreening,
  planner: showPlanner,
  whatif: showWhatIf,
  diary: showDiary,
  insights: showInsights,
  model: showModel,
  batch: rerenderBatch,
};

let currentPage = null;

function route() {
  const page = location.hash.slice(1) in PAGES ? location.hash.slice(1) : "check";
  $$(".page").forEach((p) => (p.hidden = p.id !== `page-${page}`));
  $$("#tabs a").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
  document.title = page === "check" ? "SleepSense" : `SleepSense - ${$(`#tabs a[data-page="${page}"]`).textContent}`;
  PAGES[page]?.();
  if (page !== currentPage) window.scrollTo({ top: 0 });
  currentPage = page;
  $(`#tabs a[data-page="${page}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest" });
}

function setupTheme() {
  $("#themeToggle").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("sleepsense.theme", next); } catch { /* ignore */ }
    route(); // re-render the visible page so charts pick up the new colours
  });
}

function setupLanguage() {
  const btn = $("#langToggle");
  const label = () => {
    btn.innerHTML = getLang() === "hi" ? `<span lang="en">English</span>` : `<span lang="hi">हिंदी</span>`;
  };
  btn.addEventListener("click", () => setLang(getLang() === "hi" ? "en" : "hi"));
  onLangChange(() => {
    label();
    refreshAllLevels();
    route(); // re-render the visible page in the new language
  });
  label();
  applyStatic();
}

async function main() {
  setupTheme();
  setupLanguage();
  try {
    await api.meta();
  } catch (err) {
    $("main").innerHTML = `<div class="card"><h2>${esc(t("Cannot reach the SleepSense server"))}</h2>
      <p class="muted">${esc(err.message)}</p><p>${t("Start it with <code>run.bat</code> and reload this page.")}</p></div>`;
    return;
  }
  initCheck();
  initScreening();
  initPlanner();
  initWhatIf();
  initDiary();
  initBatch();
  window.addEventListener("hashchange", route);
  route();
}

main();
