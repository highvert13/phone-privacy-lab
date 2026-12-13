// Entry point: each module runs only when its markup is on the page.
import { initTheme } from "./theme.js?v=5c7ea3be43";
import { initNav } from "./nav.js?v=6e69215a2f";
import { initConsent } from "./consent.js?v=e935c96d3a";

initTheme();
initNav();
initConsent();

if (document.querySelector("[data-db-filter]")) {
  import("./database.js?v=5d36596275").then((m) => m.initDatabaseFilter());
}

if (document.querySelector("[data-ajax-form], [data-mailto]")) {
  import("./forms.js?v=1e7983df96").then((m) => m.initForms());
}

if (document.querySelector("[data-search]")) {
  import("./search.js?v=c79e8c20c5").then((m) => m.initSearch());
}

if (document.querySelector("[data-yt]")) {
  import("./video.js?v=56d15fdf53").then((m) => m.initVideos());
}
