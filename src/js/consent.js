// Google Analytics 4, loaded only after the visitor clicks "Accept" in the cookie banner.
// The choice is saved in localStorage ("analytics-consent": "granted" or "denied").
// A "Cookie settings" button in the footer lets visitors change their mind.
// To switch analytics off, set GA_ID to "".
const GA_ID = "G-NF5WQKT2MT";
const KEY = "analytics-consent";

function getChoice() {
  try { return localStorage.getItem(KEY); } catch { return null; }
}

function setChoice(value) {
  try { localStorage.setItem(KEY, value); } catch { /* private mode: ask again next time */ }
}

let loaded = false;
function loadAnalytics() {
  if (loaded || !GA_ID) return;
  loaded = true;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function gtag() { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", GA_ID);
  const s = document.createElement("script");
  s.async = true;
  s.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(GA_ID)}`;
  document.head.appendChild(s);
}

function clearGaCookies() {
  document.cookie.split(";").map((c) => c.split("=")[0].trim()).filter((n) => n.startsWith("_ga")).forEach((name) => {
    const host = location.hostname.replace(/^www\./, "");
    for (const domain of ["", `; domain=${host}`, `; domain=.${host}`]) {
      document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/${domain}`;
    }
  });
}

function showBanner() {
  if (document.querySelector(".consent")) return;
  const box = document.createElement("div");
  box.className = "consent";
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-label", "Cookie choice");
  const text = document.createElement("p");
  text.append("I use Google Analytics to see which guides help people. It sets cookies only if you agree. ");
  const more = document.createElement("a");
  more.href = "/privacy-policy/#cookies";
  more.textContent = "Privacy policy";
  text.append(more);
  const row = document.createElement("div");
  row.className = "consent-actions";
  const decline = document.createElement("button");
  decline.type = "button";
  decline.className = "button button-secondary";
  decline.textContent = "Decline";
  const accept = document.createElement("button");
  accept.type = "button";
  accept.className = "button button-primary";
  accept.textContent = "Accept";
  row.append(decline, accept);
  box.append(text, row);
  document.body.append(box);
  accept.addEventListener("click", () => { setChoice("granted"); box.remove(); loadAnalytics(); });
  decline.addEventListener("click", () => {
    const wasOn = loaded;
    setChoice("denied"); clearGaCookies(); box.remove();
    if (wasOn) location.reload();
  });
  accept.focus({ preventScroll: true });
}

function addSettingsLink() {
  const bottom = document.querySelector(".footer-bottom");
  if (!bottom || bottom.querySelector("[data-consent-open]")) return;
  const p = document.createElement("p");
  p.className = "small muted";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "link-button";
  btn.dataset.consentOpen = "";
  btn.textContent = "Cookie settings";
  btn.addEventListener("click", showBanner);
  p.append(btn);
  bottom.append(p);
}

export function initConsent() {
  if (!GA_ID) return;
  addSettingsLink();
  const choice = getChoice();
  if (choice === "granted") loadAnalytics();
  else if (choice !== "denied") showBanner();
}
