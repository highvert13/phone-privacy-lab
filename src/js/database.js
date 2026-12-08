// Filter for the verification requirements table. State is kept in the ?required= query parameter.
const VALID = ["all", "always", "sometimes"];

export function initDatabaseFilter() {
  const group = document.querySelector("[data-db-filter]");
  const table = document.querySelector("[data-db-table]");
  const status = document.querySelector("[data-db-status]");
  if (!group || !table) return;

  const buttons = [...group.querySelectorAll("button[data-filter]")];
  const rows = [...table.querySelectorAll("tbody tr[data-required]")];

  function apply(filter, updateUrl) {
    let shown = 0;
    rows.forEach((row) => {
      const visible = filter === "all" || row.dataset.required === filter;
      row.hidden = !visible;
      if (visible) shown += 1;
    });
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === filter)));
    if (status) status.textContent = `Showing ${shown} of ${rows.length} platforms`;

    if (updateUrl) {
      const url = new URL(window.location.href);
      if (filter === "all") url.searchParams.delete("required");
      else url.searchParams.set("required", filter);
      history.replaceState(null, "", url);
    }
  }

  buttons.forEach((button) => {
    button.addEventListener("click", () => apply(button.dataset.filter, true));
  });

  const initial = new URLSearchParams(window.location.search).get("required");
  if (initial && VALID.includes(initial)) apply(initial, false);
}
