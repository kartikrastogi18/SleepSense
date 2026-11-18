// Tiny translation layer (English / Hindi).
// The English text itself is the key: t("Sleep duration") returns the Hindi
// text when Hindi is selected, and falls back to the English text if a
// translation is missing. Placeholders: t("{n} beats", { n: 5 }).
// Static HTML opts in with data-i18n (inner HTML is translated) and
// data-i18n-attr="placeholder,title,aria-label" (attributes are translated).
import HI from "./lang/hi.js";

const DICTS = { hi: HI };
const listeners = [];
export const missing = new Set(); // untranslated texts (handy while translating)
window.__i18nMissing = missing;

let lang = "en";
try { lang = localStorage.getItem("sleepsense.lang") || "en"; } catch { /* storage unavailable */ }
if (!(lang in DICTS)) lang = "en";

export const getLang = () => lang;
const norm = (s) => String(s).replace(/\s+/g, " ").trim();

export function t(text, params) {
  let out = String(text ?? "");
  if (lang !== "en") {
    const key = norm(out);
    const hit = DICTS[lang][key];
    if (hit != null) out = hit;
    else if (key && /[a-z]/i.test(key)) missing.add(key);
  }
  return params ? out.replace(/\{(\w+)\}/g, (m, k) => (params[k] ?? m)) : out;
}

export function applyStatic(root = document) {
  root.querySelectorAll("[data-i18n]").forEach((el) => {
    if (el.dataset.i18nKey === undefined) el.dataset.i18nKey = norm(el.innerHTML);
    el.innerHTML = t(el.dataset.i18nKey);
  });
  root.querySelectorAll("[data-i18n-attr]").forEach((el) => {
    el.dataset.i18nAttr.split(",").forEach((attr) => {
      const store = `i18nOrig${attr.replace(/[^a-z]/gi, "")}`;
      if (el.dataset[store] === undefined) el.dataset[store] = el.getAttribute(attr) || "";
      el.setAttribute(attr, t(el.dataset[store]));
    });
  });
  document.documentElement.lang = lang;
}

export function setLang(next) {
  lang = next in DICTS ? next : "en";
  try { localStorage.setItem("sleepsense.lang", lang); } catch { /* ignore */ }
  applyStatic();
  listeners.forEach((fn) => fn(lang));
}

export const onLangChange = (fn) => listeners.push(fn);
