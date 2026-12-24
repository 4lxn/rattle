// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// The page of the faults: the segment that stands for the fault being read stands out of the rattle.

import { shake } from "./shake.js";

const stem = document.getElementById("stem");
const entries = [...document.querySelectorAll("article[data-segment]")];
const segments = new Map([...stem.querySelectorAll("a.segment")].map((it) => [it.getAttribute("href").slice(1), it]));

function mark(entry) {
  for (const [id, segment] of segments) {
    if (id === entry?.dataset.segment) segment.setAttribute("aria-current", "true");
    else segment.removeAttribute("aria-current");
  }
}

// The fault that is read is the last one whose title has gone above the first third of the window.
function follow() {
  const line = innerHeight / 3;
  mark(entries.findLast((it) => it.getBoundingClientRect().top < line) ?? entries[0]);
}

let waiting = false;
addEventListener(
  "scroll",
  () => {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(() => {
      waiting = false;
      follow();
    });
  },
  { passive: true },
);
addEventListener("resize", follow);
follow();
shake(stem);
