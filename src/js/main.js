// Entry point: each module runs only when its markup is on the page.
import { initTheme } from "./theme.js";
import { initNav } from "./nav.js";
import { initConsent } from "./consent.js";

initTheme();
initNav();
initConsent();

if (document.querySelector("[data-db-filter]")) {
  import("./database.js").then((m) => m.initDatabaseFilter());
}

if (document.querySelector("[data-ajax-form], [data-mailto]")) {
  import("./forms.js").then((m) => m.initForms());
}

if (document.querySelector("[data-search]")) {
  import("./search.js").then((m) => m.initSearch());
}

if (document.querySelector("[data-yt]")) {
  import("./video.js").then((m) => m.initVideos());
}
