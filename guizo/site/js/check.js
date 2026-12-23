// Copyright 2026 Yacine Alloul
// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// From web/app.js of rattle-tab (https://github.com/yacinealloul/rattle-tab, commit
// f4e40b5d5bb717b08b466a4e8f861cec04992873, Apache-2.0). Modified by the Guizo project: the fork is
// asked first and the base on request, a disagreement of the two is said in words, there is a tab with a
// statement on which they disagree, and the markup is that of these pages.

// The page of the checker: a proof editor, and the answers beside the proof.

import { loadChecker, SCRATCH } from "./checker.js";
import { createEditor } from "./editor.js";
import { hiddenIn } from "./highlight.js";
import { layOut } from "./report.js";
import { shake } from "./shake.js";
import { shareLink, sharedProof } from "./share.js";
import { verdictOf } from "./verdict.js";

const $ = (id) => document.getElementById(id);

// The example of rattle-tab, examples/play/src/Main.antt.
const ADD = `-- Addition on the natural numbers, proved from scratch.
-- Edit anything: it is checked as you type. Try changing the 4 into a 5.
from std.Nat use suc, zero, ℕ
from std.Path use ap, refl, ◌≡◌

-- Addition, by recursion on the first number.
-- \`abbrev\` lets the checker compute with it inside the proofs below.
abbrev add : ℕ → ℕ → ℕ
add zero n = n
add (suc m) n = suc (add m n)

-- 2 + 2 = 4. Both sides compute to the same number, so \`refl\` proves it.
two_plus_two : add 2 2 ≡ 4
two_plus_two = refl

-- n + 0 = n does not hold by computation alone: it needs induction on n.
add_zero : (n : ℕ) → add n zero ≡ n
add_zero zero = refl
add_zero (suc n) = ap suc (add_zero n)
`;

// What the tabs open on. `swap` is a one-click way to see a rejection: the first text is the proof
// as it holds, the second the same line made false. `both` asks the base too.
const STARTS = [
  { id: "add", label: "2 + 2 = 4", file: SCRATCH, text: ADD, swap: ["add 2 2 ≡ 4", "add 2 2 ≡ 5"] },
  { id: "two-plus-signs", label: "5 = 4", file: SCRATCH, text: $("claim-text").content.textContent, both: true },
  { id: "toy", label: "The primer", file: "docs/primer/src/Toy.antt" },
  { id: "nat", label: "Naturals", file: "lib/src/Nat.antt" },
  { id: "integral", label: "The integral", file: "lib/reals/src/Analysis/Integral.antt" },
  { id: "own", label: "Blank", file: SCRATCH, text: "" },
];

// How long the typing has to pause before the text is checked, in milliseconds.
const PAUSE = 600;

const [answer, note, messages, facts, progress, button, action, breaker, sharer, picker, also] = [
  "answer", "note", "messages", "facts", "progress", "check", "action", "break", "share", "tabs", "also",
].map($);
const places = {
  guizo: { ruling: $("ruling"), verdict: $("verdict"), summary: $("summary") },
  base: { ruling: $("other"), verdict: $("other-verdict"), summary: $("other-summary") },
};

const edits = new Map(); // what the reader left in each tab
const checkers = { guizo: null, base: null };
let current = null;
let running = null; // the check in flight
let waiting = 0; // the timer of a check that waits for the typing to pause

const editor = createEditor($("editor"), ({ pasted }) => edited(pasted ? 0 : PAUSE));
const secondsSince = (began) => (performance.now() - began) / 1000;

function show(name, state, title, line = "") {
  const { ruling, verdict, summary } = places[name];
  delete answer.dataset.stale;
  ruling.hidden = false;
  ruling.dataset.state = verdict.dataset.state = state;
  verdict.textContent = title;
  summary.textContent = line;
  if (name === "guizo" && state === "rejected") shake(ruling);
}

// Ends the check in flight, if there is one, and says how long it had run.
function halt() {
  if (!running) return null;
  const { run, began, ticking } = running;
  running = null;
  run.stop();
  clearInterval(ticking);
  action.textContent = "Check";
  return secondsSince(began);
}

// Shows what antt printed: laid out, with the text as antt printed it one click away.
function present(text, file) {
  const { nodes, lines } = layOut(text, file, (line, column) => editor.select(line, column));
  const raw = document.createElement("pre");
  raw.className = "raw";
  raw.textContent = text;
  const swap = document.createElement("button");
  swap.className = "plain";
  swap.textContent = "Show it as antt printed it";
  swap.addEventListener("click", () => {
    swap.textContent = messages.toggleAttribute("data-raw") ? "Show it laid out" : "Show it as antt printed it";
  });
  messages.removeAttribute("data-raw");
  // (with no message there is nothing to lay out: the one line that antt printed is all there is)
  messages.replaceChildren(...nodes, ...(lines.size > 0 || nodes.length > 1 ? [raw, swap] : []));
  editor.mark(lines);
}

// What a reader should know about the text before trusting a verdict on it.
function cautions(tab, text) {
  const notes = [];
  if (tab.id === "shared") {
    notes.push("This proof came with the link that opened the page. A verdict is about what the text states, so read its statements too.");
  }
  const hidden = hiddenIn(text);
  if (hidden.length > 0) {
    const lines = [...new Set(hidden.map((it) => it.line))];
    const which = `line${lines.length === 1 ? "" : "s"} ${lines.slice(0, 6).join(", ")}${lines.length > 6 ? " and more" : ""}`;
    notes.push(`This text holds ${hidden.length} character${hidden.length === 1 ? " that does" : "s that do"} not show, or that change the direction of writing (${which}). The editor puts a box around them.`);
  }
  return notes;
}

function remark(notes) {
  note.textContent = notes.join(" ");
  note.hidden = notes.length === 0;
}

// Asks one of the checkers about the text. Resolves to its answer, or to null if an edit, a stop or a
// later check ended this one (`halt`), so an answer that arrives is about the text that the editor holds.
async function ask(name, tab, text) {
  show(name, "busy", "Checking");
  const began = performance.now();
  const mine = { run: checkers[name].check(tab.file, text), began };
  mine.ticking = setInterval(() => (places[name].summary.textContent = `${secondsSince(began).toFixed(1)} s`), 100);
  running = mine;
  action.textContent = "Stop";
  const result = await mine.run.done;
  if (running !== mine || editor.value !== text) return null;
  halt();
  if (result.failed) {
    show(name, "unsure", "Could not run", result.failed);
    return { state: "unsure", result, command: mine.run.command };
  }
  const { state, title, line } = verdictOf(result.code, result.output, tab.file);
  show(name, state, title, line);
  return { state, result, command: mine.run.command };
}

async function check() {
  clearTimeout(waiting);
  halt();
  // Nothing of an earlier answer stays on screen while a new one is awaited.
  messages.replaceChildren();
  facts.textContent = "";
  places.base.ruling.hidden = true;
  const tab = current;
  const text = editor.value;
  const notes = cautions(tab, text);
  remark(notes);
  if (!text.trim()) {
    show("guizo", "idle", "Paste a proof", "It is checked on your machine as soon as it is in the editor.");
    return;
  }

  const own = await ask("guizo", tab, text);
  if (!own) return;
  const seconds = (own.result.ms / 1000).toFixed(2);
  if (own.result.output?.trim()) present(own.result.output, tab.file);
  facts.textContent = own.result.failed
    ? `Stopped after ${seconds} s. antt gave no verdict.`
    : `${own.command}, ${seconds} s on your machine. The checker runs in this page and cannot reach the network.`;

  if (!also.checked || !checkers.base) return;
  const other = await ask("base", tab, text);
  if (!other) return;
  const settled = (it) => it.state === "accepted" || it.state === "rejected";
  if (settled(own) && settled(other) && own.state !== other.state) {
    const said = own.state === "rejected" ? "The base accepts what Guizo rejects." : "Guizo accepts what the base rejects.";
    remark([...notes, `${said} They read this text differently, because of a fault that Guizo has corrected.`]);
  }
}

// What follows from a change to the text: the one-click button, and a new check once the typing pauses.
function edited(delay) {
  reflect();
  halt();
  // From here on, the answer on screen is about an older text.
  answer.dataset.stale = "";
  clearTimeout(waiting);
  if (checkers.guizo) waiting = setTimeout(check, delay);
}

function reflect() {
  const [holds, fails] = current?.swap ?? [];
  breaker.hidden = !current?.swap || !(editor.value.includes(holds) || editor.value.includes(fails));
  breaker.textContent = editor.value.includes(holds) ? "Break it" : "Fix it";
}

function open(tab) {
  if (current) edits.set(current.id, editor.value);
  current = tab;
  for (const it of picker.children) it.setAttribute("aria-pressed", String(it.dataset.id === tab.id));
  editor.value = edits.get(tab.id) ?? tab.text ?? checkers.guizo.sources[tab.file];
  reflect();
  if (tab.both && !also.checked) {
    also.checked = true;
    withBase();
  } else check();
}

// Says `text` on a button for a moment, then gives it its own words back.
function flash(control, text) {
  const own = control.dataset.own ?? (control.dataset.own = control.textContent);
  control.textContent = text;
  clearTimeout(control.flashing);
  control.flashing = setTimeout(() => (control.textContent = own), 1800);
}

// Loads a checker and shows how much of it has arrived.
async function load(name) {
  progress.hidden = false;
  progress.value = 0;
  const { summary } = places[name];
  try {
    checkers[name] = await loadChecker(name, (share) => {
      progress.value = share;
      summary.textContent = `${Math.round(share * 100)} % of the checker is here.`;
    });
  } finally {
    progress.hidden = true;
  }
}

// Asks the base too: it is fetched the first time.
async function withBase() {
  if (also.checked && !checkers.base) {
    also.disabled = true;
    show("base", "busy", "Loading");
    try {
      await load("base");
    } catch (thrown) {
      also.checked = false;
      show("base", "unsure", "Could not load", thrown.message);
      return;
    } finally {
      also.disabled = false;
    }
  }
  check();
}

$("shortcut").textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘↵" : "Ctrl ↵";
button.addEventListener("click", () => {
  if (!running) return check();
  const seconds = halt();
  show("guizo", "idle", "Stopped", `The check was stopped after ${seconds.toFixed(1)} s. antt gave no verdict.`);
  places.base.ruling.hidden = true;
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.metaKey || event.ctrlKey) && checkers.guizo) {
    event.preventDefault();
    check();
  }
});
breaker.addEventListener("click", () => {
  const [holds, fails] = current.swap;
  editor.value = editor.value.includes(holds) ? editor.value.replace(holds, fails) : editor.value.replace(fails, holds);
  reflect();
  check();
});
sharer.addEventListener("click", async () => {
  const link = await shareLink(editor.value);
  if (!link) return flash(sharer, "Too long for a link");
  history.replaceState(null, "", link);
  // (a browser that neither copies nor refuses within a moment is taken to have refused)
  const copied = navigator.clipboard.writeText(link).then(() => "Link copied", () => "Link is in the address bar");
  const late = new Promise((resolve) => setTimeout(resolve, 800, "Link is in the address bar"));
  flash(sharer, await Promise.race([copied, late]));
});
also.addEventListener("change", withBase);

show("guizo", "busy", "Loading");
try {
  const [, shared] = await Promise.all([load("guizo"), sharedProof()]);
  const tabs = shared === null ? STARTS : [{ id: "shared", label: "From the link", file: SCRATCH, text: shared }, ...STARTS];
  for (const tab of tabs) {
    const control = document.createElement("button");
    control.textContent = tab.label;
    control.dataset.id = tab.id;
    control.setAttribute("aria-pressed", "false");
    control.addEventListener("click", () => open(tab));
    picker.append(control);
  }
  button.disabled = sharer.disabled = false;
  // A proof that was pasted while the checker loaded is kept, in the blank tab.
  const early = editor.value;
  if (early.trim()) edits.set("own", early);
  const asked = tabs.find((tab) => `#${tab.id}` === location.hash);
  open(early.trim() ? tabs.find((tab) => tab.id === "own") : (asked ?? tabs[0]));
} catch (thrown) {
  show("guizo", "unsure", "Could not load", thrown.message);
}
