// Site search: reads ?q=, loads /search-index.json, renders matches with textContent only.
const MAX_QUERY = 100;

function normalize(value) {
  return String(value || "").toLowerCase();
}

function isSafeUrl(url) {
  return typeof url === "string" && url.startsWith("/") && !url.startsWith("//");
}

function score(page, terms) {
  const title = normalize(page.title);
  const description = normalize(page.description);
  const keywords = normalize(Array.isArray(page.keywords) ? page.keywords.join(" ") : page.keywords);
  const topic = normalize(page.topic);
  let total = 0;
  for (const term of terms) {
    let hit = 0;
    if (title.includes(term)) hit += 3;
    if (keywords.includes(term)) hit += 2;
    if (description.includes(term)) hit += 1;
    if (topic.includes(term)) hit += 1;
    if (!hit) return 0;
    total += hit;
  }
  return total;
}

function renderResult(page) {
  const item = document.createElement("li");
  item.className = "card";
  if (page.topic) {
    const topic = document.createElement("p");
    topic.className = "card-topic";
    topic.textContent = page.topic;
    item.append(topic);
  }
  const heading = document.createElement("h3");
  const link = document.createElement("a");
  link.href = page.url;
  link.textContent = page.title;
  heading.append(link);
  item.append(heading);
  if (page.description) {
    const text = document.createElement("p");
    text.textContent = page.description;
    item.append(text);
  }
  return item;
}

export async function initSearch() {
  const root = document.querySelector("[data-search]");
  if (!root) return;
  const input = root.querySelector("[data-search-input]");
  const status = root.querySelector("[data-search-status]");
  const list = root.querySelector("[data-search-results]");
  if (!input || !status || !list) return;

  const query = (new URLSearchParams(window.location.search).get("q") || "").trim().slice(0, MAX_QUERY);
  input.value = query;
  const terms = normalize(query).split(/\s+/).filter(Boolean);
  if (!terms.length) {
    status.textContent = "Type a word or phrase to search all articles and pages.";
    return;
  }

  status.textContent = "Searching...";
  let pages;
  try {
    const response = await fetch("/search-index.json", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(String(response.status));
    const data = await response.json();
    pages = Array.isArray(data.pages) ? data.pages : [];
  } catch (error) {
    status.textContent = "Search is unavailable right now. Please browse the blog instead.";
    return;
  }

  const results = pages
    .filter((page) => page && isSafeUrl(page.url) && page.title)
    .map((page) => ({ page, points: score(page, terms) }))
    .filter((entry) => entry.points > 0)
    .sort((a, b) => b.points - a.points);

  list.replaceChildren(...results.map((entry) => renderResult(entry.page)));
  list.hidden = results.length === 0;
  const noun = results.length === 1 ? "result" : "results";
  status.textContent = results.length
    ? `${results.length} ${noun} for "${query}".`
    : `No results for "${query}". Try a shorter or different word.`;
}
