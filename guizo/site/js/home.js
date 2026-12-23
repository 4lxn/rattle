// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// The first page: the rattle that shakes, and the button that asks both checkers here.

import { loadChecker, withoutWarnings } from "./checker.js";
import { shake } from "./shake.js";
import { verdictOf } from "./verdict.js";

const $ = (id) => document.getElementById(id);
const [snake, claim, button, note, provenance] = ["snake", "claim", "ask", "ask-note", "provenance"].map($);
const answers = { base: $("says-base"), guizo: $("says-guizo") };

// It shakes once when the page is there, and again for whoever touches it.
const rattle = snake.querySelector(".shaker");
shake(snake);
rattle.addEventListener("pointerenter", () => shake(snake));
rattle.addEventListener("focusin", () => shake(snake));

// Shows what a checker printed, with the line marked that says what the two sides come to, as build.py does.
function print(place, text) {
  const parts = text.split(/(computed as far as they go, the two types are .*)/);
  place.replaceChildren(
    ...parts.map((part, k) => {
      if (k % 2 === 0) return part;
      const marked = document.createElement("b");
      marked.textContent = part;
      return marked;
    }),
  );
}

const seconds = (ms) => `${(ms / 1000).toFixed(1)} s`;

async function ask() {
  button.disabled = true;
  try {
    const arrived = { base: 0, guizo: 0 };
    const loading = Object.keys(answers).map((name) =>
      loadChecker(name, (share) => {
        arrived[name] = share;
        note.textContent = `Fetching the two checkers, ${Math.round((arrived.base + arrived.guizo) * 50)} %.`;
      }),
    );
    const checkers = await Promise.all(loading);
    const took = [];
    for (const [k, [name, place]] of Object.entries(answers).entries()) {
      const verdict = place.querySelector(".verdict");
      const printed = place.querySelector("pre");
      verdict.textContent = "Asking";
      printed.textContent = "";
      note.textContent = name === "base" ? "The base is reading it." : "Guizo is reading it.";
      const file = claim.dataset.file;
      const result = await checkers[k].check(file, claim.textContent.trimEnd() + "\n").done;
      if (result.failed) throw new Error(result.failed);
      const { state, title } = verdictOf(result.code, result.output, file);
      verdict.textContent = title;
      print(printed, withoutWarnings(result.output));
      took.push(seconds(result.ms));
      if (state === "rejected") shake(place);
    }
    provenance.textContent = `What each checker printed just now on your machine, in ${took.join(" and ")}.`;
    note.textContent = "Nothing was sent anywhere.";
  } catch (thrown) {
    note.textContent = thrown.message;
  }
  button.disabled = false;
}

if ("DecompressionStream" in globalThis && "WebAssembly" in globalThis) {
  button.hidden = note.hidden = false;
  button.addEventListener("click", ask);
}
