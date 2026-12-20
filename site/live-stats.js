// Copyright 2026 Open Rattle contributors. Apache-2.0.
// Live star counts for the fork table. The page ships with the numbers of its
// last build; on load this asks GitHub once (public API, no key, 60 requests
// an hour for each visitor's address) and writes the current count into each
// row's Stars cell. Whatever goes wrong (rate limit, no network, an answer in
// another shape), the built numbers stay. It never reorders rows or touches
// another column, and writes only digits, as text.
(() => {
  // The forks of upstream with the most stars, ours among them.
  const URL = "https://api.github.com/repos/anthropics/rattle/forks?per_page=100&sort=stargazers";

  // {"owner/name": stars} from the API's answer; anything not a plain count is left out.
  const counts = (forks) => {
    const out = new Map();
    if (!Array.isArray(forks)) return out;
    for (const f of forks) {
      if (!f || typeof f.full_name !== "string") continue;
      const n = f.stargazers_count;
      if (typeof n === "number" && Number.isSafeInteger(n) && n >= 0) out.set(f.full_name, n);
    }
    return out;
  };

  // Writes each known fork's count into its row; returns how many cells changed.
  const update = (table, forks) => {
    const stars = counts(forks);
    const heads = [...table.querySelectorAll("thead th")].map((th) => th.textContent.trim());
    const col = heads.indexOf("Stars");
    if (col < 0 || !stars.size) return 0;
    let changed = 0;
    for (const row of table.querySelectorAll("tbody tr")) {
      const link = row.querySelector("a");
      const cells = row.querySelectorAll("td");
      const name = link ? link.textContent.trim() : "";
      if (cells.length !== heads.length || !stars.has(name)) continue;
      const text = String(stars.get(name));
      if (cells[col].textContent !== text) {
        cells[col].textContent = text;
        changed += 1;
      }
    }
    return changed;
  };

  const run = async (doc, get) => {
    const table = doc.querySelector("table.forks");
    if (!table) return 0;
    try {
      const answer = await get(URL, {
        headers: { Accept: "application/vnd.github+json" },
        credentials: "omit",
        referrerPolicy: "no-referrer",
      });
      if (!answer.ok) return 0;
      return update(table, await answer.json());
    } catch {
      return 0;
    }
  };

  if (typeof module === "object" && module.exports) {
    module.exports = { URL, counts, update, run }; // for the tests
  } else if (typeof fetch === "function") {
    run(document, fetch);
  }
})();
