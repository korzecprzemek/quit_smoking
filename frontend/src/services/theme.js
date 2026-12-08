// Theme setting: "system" (follow the OS), "light" or "dark".
// The colours themselves live in index.css as light-dark() tokens; all this
// does is force `color-scheme` through a data-theme attribute on <html>.
// It's a per-device preference, so it stays in localStorage, not in the API.
const THEME_KEY = "puffless.theme";

export const THEMES = [
  { value: "system", label: "Systemowy" },
  { value: "light", label: "Jasny" },
  { value: "dark", label: "Ciemny" },
];

export function getTheme() {
  try {
    const stored = localStorage.getItem(THEME_KEY);
    return THEMES.some((theme) => theme.value === stored) ? stored : "system";
  } catch {
    return "system";
  }
}

export function saveTheme(theme) {
  try {
    localStorage.setItem(THEME_KEY, theme);
  } catch {
    // blocked storage: the choice lasts for this visit only
  }
  return theme;
}

export function applyTheme(theme) {
  const root = document.documentElement;
  if (theme === "light" || theme === "dark") {
    root.dataset.theme = theme;
  } else {
    // "system", or anything unexpected: no attribute, follow the OS.
    delete root.dataset.theme;
  }
}
