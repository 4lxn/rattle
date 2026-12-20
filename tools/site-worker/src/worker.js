// Copyright 2026 Open Rattle contributors. Apache-2.0.
// The timer's entry point: read the last stats.json from R2, ask GitHub,
// and write the new one. There is no fetch handler on purpose: nothing a
// visitor does can run this Worker.
import { run } from "./stats.js";

const KEY = "stats.json";

export default {
  async scheduled(event, env) {
    let previous = null;
    const old = await env.STATS.get(KEY);
    if (old) {
      try {
        previous = JSON.parse(await old.text());
      } catch {
        previous = null; // an unreadable file is replaced by the next good run
      }
    }
    const got = await run({
      fetch: (url, init) => fetch(url, init),
      token: env.GITHUB_TOKEN || "",
      previous,
      now: new Date(event.scheduledTime),
    });
    if (!got.ok) {
      // The last good file stays as it is.
      console.log(`stats: kept the last file (${got.reason}); ${got.calls} GitHub calls`);
      return;
    }
    await env.STATS.put(KEY, JSON.stringify(got.doc), {
      httpMetadata: { contentType: "application/json; charset=utf-8", cacheControl: "public, max-age=60" },
    });
    console.log(`stats: wrote ${KEY}; ${got.calls} GitHub calls`);
  },
};
