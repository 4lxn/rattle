// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// The demonstrations of the first page. The reader sets an input, and js/models.js says what the program does with it,
// as it is and with the mistake of the chosen tab. Where the two say the same, the mistake does not show.

import { framed, money, readMessages, runWithLimit, save, split } from "./models.js";
import { shake } from "./shake.js";

const seconds = (ms) => `${(ms / 1000).toFixed(1)} s`;

/** An element with a class and with text or elements in it. */
function made(tag, kind, ...inside) {
  const it = document.createElement(tag);
  if (kind) it.className = kind;
  it.append(...inside);
  return it;
}

/** The dials of a stage by their names, and the texts beside them. */
function dials(stage) {
  const named = (tag) => Object.fromEntries([...stage.querySelectorAll(`${tag}[name]`)].map((it) => [it.getAttribute("name"), it]));
  return [named("input"), named("output")];
}

// Each stage is a function of the stage's element. It gives a function of the version, which shows what that version
// does with the input, and gives a sentence about it and whether the mistake shows.

const stages = {
  cent(stage) {
    const [dial, beside] = dials(stage);
    const slips = stage.querySelector(".slips");
    return (version) => {
      const total = Math.min(9999999, Math.max(0, Math.floor(Number(dial.total.value) || 0)));
      const count = Number(dial.parts.value);
      beside.count.value = count;
      const { parts, least, sum } = split(total, count, version);
      slips.replaceChildren(...parts.map((part) => (part > least ? made("li", "plus", money(part), made("i", "", "+ 0.01")) : made("li", "", money(part)))));
      const together = `${count === 1 ? "One part" : `${count} parts`}, ${money(sum)} together.`;
      return sum === total ? [`${together} Nothing is lost.`, false] : [`${together} ${money(total - sum)} is lost.`, true];
    };
  },

  limit(stage) {
    const [dial, beside] = dials(stage);
    const line = stage.querySelector(".time");
    const [ran, asked, killed] = [".ran", ".up", ".down"].map((it) => line.querySelector(it));
    return (version) => {
      const input = { needs: +dial.needs.value, limit: +dial.limit.value, grace: +dial.grace.value, refuses: dial.refuses.checked };
      for (const name of ["needs", "limit", "grace"]) beside[name].value = seconds(input[name]);
      const right = runWithLimit(input);
      const it = runWithLimit(input, version);
      const whole = Math.max(input.needs, input.limit + Math.max(input.grace, version === 2 ? input.limit : 0)) * 1.04;
      const place = (ms) => `${(100 * ms) / whole}%`;
      ran.style.width = place(it.ended ?? input.needs);
      ran.classList.toggle("loose", it.left !== null);
      for (const [flag, at] of [[asked, it.asked], [killed, it.killed]]) {
        flag.hidden = at === null;
        if (at === null) continue;
        flag.style.left = place(at);
        flag.classList.toggle("late", at > whole * 0.6);
      }
      const said = [];
      if (it.asked !== null) said.push(`It is asked to end at ${seconds(it.asked)}.`);
      if (it.killed !== null) said.push(it.asked === null ? `It is killed at ${seconds(it.killed)}, and nobody asked it first.` : `It is killed at ${seconds(it.killed)}.`);
      if (it.left !== null) said.push(`At ${seconds(it.left)} the program is gone, and the command still runs.`);
      else if (it.asked === null && it.killed === null) said.push(`It ends by itself at ${seconds(it.ended)}, in time. The status is its own.`);
      else said.push(it.killed === null ? `It does. The status is ${it.status}.` : `The status is ${it.status}.`);
      const shows = JSON.stringify(it) !== JSON.stringify(right);
      if (shows && version === 2) said.push(`The grace was to end at ${seconds(right.killed ?? input.limit + input.grace)}.`);
      return [said.join(" "), shows];
    };
  },

  save(stage) {
    const [dial, beside] = dials(stage);
    const sheet = Object.fromEntries([...stage.querySelectorAll("[data-of]")].map((it) => [it.dataset.of, it]));
    const before = ["alfa, up for 9 days", "bravo, up for 2 days", "charlie, up for 5 hours"];
    const after = ["alfa, up for 10 days", "bravo, up for 3 days", "charlie, up for 1 day", "delta, up for 1 minute"];
    const moments = ["before it starts", "when the draft is made", "when half of it is written", "when all of it is written", "when the disk has it", "too late: it is done"];
    const same = (one, other) => String(one) === String(other);
    return (version) => {
      const [steps, full] = [+dial.steps.value, dial.full.checked];
      beside.steps.value = full && steps === 4 ? "when the disk has refused it" : moments[steps];
      const it = save({ before, after, steps, full }, version);
      const wrote = (place, lines) => {
        place.parentElement.classList.toggle("none", lines === null);
        place.replaceChildren(...(lines?.length ? lines.map((text) => made("li", "", text)) : [made("li", "void", lines ? "empty" : "no such file")]));
      };
      wrote(sheet.registry, it.registry);
      wrote(sheet.draft, it.draft);
      const which = same(it.registry, before) ? "the old one, whole" : same(it.registry, after) ? "the new one, whole" : null;
      const found = which ? `The registry is ${which}.` : `The registry has ${it.registry.length} of ${after.length} machines. The others are gone.`;
      const lie = it.said === true && !same(it.registry, after);
      const told = steps < 5 || it.said === null ? "" : it.said ? " The program said that it is saved." : " The program said that it could not save.";
      return [`${found}${told}${lie && which ? " It is not." : ""}`, which === null || (steps === 5 && lie)];
    };
  },

  message(stage) {
    // Three of the messages of the record: a Ping, a Run and a Facts.
    const bytes = ["00ac02", "0201026c7302022d6c05636166c3a9e0d403", "01"].map((hex) => framed(hex.match(/../g).map((it) => parseInt(it, 16))));
    const lines = stage.querySelector(".lines");
    const input = bytes.flat();
    const damaged = new Set();
    const now = () => input.map((it, k) => (damaged.has(k) ? 255 - it : it));
    const buttons = input.map((it, k) => {
      const button = made("button", "byte");
      button.type = "button";
      button.addEventListener("click", () => {
        if (!damaged.delete(k)) damaged.add(k);
        stage.dispatchEvent(new Event("input", { bubbles: true }));
      });
      return button;
    });
    let from = 0;
    for (const frame of bytes) {
      stage.querySelector(".bytes").append(made("span", "frame", ...buttons.slice(from, from + frame.length)));
      buttons.slice(from, from + 4).forEach((it) => it.classList.add("size"));
      from += frame.length;
    }
    damaged.add(4 + 3 + 4);
    return (version) => {
      const read = now();
      buttons.forEach((it, k) => {
        it.textContent = read[k].toString(16).padStart(2, "0");
        it.setAttribute("aria-pressed", damaged.has(k));
        it.setAttribute("aria-label", `Byte ${k + 1}, ${it.textContent}`);
      });
      const [right, it] = [readMessages(read), readMessages(read, version)];
      lines.replaceChildren(...it.lines.map((text) => made("li", /^\{"(Malformed|Broken)/.test(text) ? "bad" : "", text)));
      const missing = right.lines.length - it.lines.length;
      const said = [`${it.lines.length === 1 ? "One line" : `${it.lines.length} lines`}, and the status is ${it.status}.`];
      if (missing > 0) said.push(missing === 1 ? "One frame has no line." : `${missing} frames have no line.`);
      if (it.status !== right.status) said.push("That says that all is well, and it is not.");
      return [said.join(" "), missing > 0 || it.status !== right.status];
    };
  },
};

for (const place of document.querySelectorAll(".demo")) {
  const stage = place.querySelector(".stage");
  const told = stage.querySelector(".told");
  const ways = [...place.querySelectorAll(".ways input")];
  const show = stages[place.id](stage);
  const update = () => {
    const version = ways.findIndex((it) => it.checked);
    const [said, shows] = show(version);
    const hint = version === 0 ? "" : shows ? " Here the mistake shows." : " Here the mistake does not show, and a test with this input would pass.";
    if (told.textContent !== said + hint) told.replaceChildren(said, made("strong", "", hint));
    stage.classList.toggle("shows", shows);
  };
  stage.addEventListener("input", update);
  ways.forEach((it, version) =>
    it.addEventListener("change", () => {
      update();
      if (version) shake(place.querySelector(`.ruled[data-only="${version}"]`));
    }),
  );
  stage.hidden = false;
  update();
}
