// Light/dark theme toggle. The initial theme is applied by an inline script in <head> to avoid a flash.
const STORAGE_KEY = "theme";
const root = document.documentElement;
const media = window.matchMedia("(prefers-color-scheme: dark)");

function currentTheme() {
  const explicit = root.getAttribute("data-theme");
  if (explicit === "light" || explicit === "dark") return explicit;
  return media.matches ? "dark" : "light";
}

function updateButton(button) {
  const next = currentTheme() === "dark" ? "light" : "dark";
  button.setAttribute("aria-label", `Switch to ${next} theme`);
}

export function initTheme() {
  const button = document.querySelector("[data-theme-toggle]");
  if (!button) return;

  updateButton(button);

  button.addEventListener("click", () => {
    const next = currentTheme() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* storage can be blocked; the theme still applies for this page view */
    }
    updateButton(button);
  });

  media.addEventListener("change", () => updateButton(button));
}
