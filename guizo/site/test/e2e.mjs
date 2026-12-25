// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Opens the built site in a browser and uses it as a reader would.
//
// Usage: node e2e.mjs SITE_FOLDER PICTURES_FOLDER [--without-checkers]
// SITE_FOLDER is what ../build.py wrote. The last step takes the picture that a link to the site shows,
// card.png, and removes the page that it was taken from. With --without-checkers nothing is asked of the
// two checkers, for a machine that has only a stand-in for them.

import { readdirSync, readFileSync } from "node:fs";
import { mkdir, readFile, rm } from "node:fs/promises";
import { join } from "node:path";
import { browser, serve } from "./browser.mjs";

const [folder, pictures, option] = process.argv.slice(2);
if (!pictures) {
  console.error("usage: node e2e.mjs SITE_FOLDER PICTURES_FOLDER [--without-checkers]");
  process.exit(2);
}
// The address that the pages give as theirs, and what comes in it after the name of the host.
const ADDRESS = (await readFile(join(folder, "robots.txt"), "utf8")).match(/^Sitemap: (.*)sitemap\.xml$/m)[1];
const PREFIX = new URL(ADDRESS).pathname;
const PAGES = { home: "", install: "install/", check: "check/", programs: "programs/", faults: "faults/", evidence: "evidence/", changelog: "changelog/", licenses: "licenses/", lost: "no/such/page" };
const LOOKS = { wide: { width: 1440, height: 900 }, dark: { width: 1440, height: 900, dark: true }, narrow: { width: 390, height: 844 } };

const wrong = [];
function hold(what, holds, seen = "") {
  console.log(`${holds ? "ok  " : "FAIL"} ${what}${holds || seen === "" ? "" : `: ${seen}`}`);
  if (!holds) wrong.push(what);
}

// Texts that are hard to read: those whose colour is too near to what is painted behind them, by the rule
// of the W3C's guidelines (4.5 to 1, or 3 to 1 for a large text). It runs in the page.
function pale() {
  const pixel = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true });
  const rgba = (colour) => {
    pixel.clearRect(0, 0, 1, 1);
    pixel.fillStyle = colour;
    pixel.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = pixel.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const over = ([r, g, b, a], [R, G, B]) => [r * a + R * (1 - a), g * a + G * (1 - a), b * a + B * (1 - a), 1];
  const light = (colour) => {
    const [r, g, b] = colour.map((it) => (it / 255 <= 0.04045 ? it / 255 / 12.92 : ((it / 255 + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const found = [];
  for (const element of document.querySelectorAll("body *")) {
    const text = [...element.childNodes].filter((it) => it.nodeType === 3).map((it) => it.data.trim()).join(" ").trim();
    if (!text || element.closest("svg, [disabled], .skip, template") || !element.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
    const above = [];
    for (let it = element; it; it = it.parentElement) {
      // (a button is painted by a piece of its own size that stands before its text)
      const piece = getComputedStyle(it, "::before");
      const fills = piece.content !== "none" && piece.position === "absolute" && piece.inset === "0px";
      above.unshift(getComputedStyle(it), ...(fills ? [piece] : []));
    }
    let behind = [255, 255, 255, 1];
    let opacity = 1;
    for (const style of above) {
      behind = over(rgba(style.backgroundColor), behind);
      opacity *= Number(style.opacity);
    }
    const style = getComputedStyle(element);
    const [r, g, b, a] = rgba(style.color);
    const [high, low] = [light(over([r, g, b, a * opacity], behind)), light(behind)].sort((x, y) => y - x);
    const size = Number.parseFloat(style.fontSize);
    const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
    const ratio = (high + 0.05) / (low + 0.05);
    if (ratio < (large ? 3 : 4.5)) found.push(`${ratio.toFixed(2)} "${text.slice(0, 40)}"`);
  }
  return found.slice(0, 8);
}

// What sticks out of the window at the right, which would make the page scroll sideways. It runs in the page.
function wide() {
  if (document.documentElement.scrollWidth <= innerWidth) return [];
  const out = [...document.querySelectorAll("body *")].filter((it) => it.getBoundingClientRect().right > innerWidth + 1);
  return [`${document.documentElement.scrollWidth} px`, ...out.slice(0, 4).map((it) => `${it.tagName.toLowerCase()}.${it.getAttribute("class") ?? ""}`)];
}

await mkdir(pictures, { recursive: true });
const site = await serve(folder, PREFIX, ADDRESS);
const chrome = await browser();
const at = (path) => `${site.origin}${PREFIX}${path}`;

/** What must hold of any page, however it was reached. */
function sound(page, name) {
  const errors = page.errors.filter((it) => !(name.startsWith("lost") && it.includes("status of 404")));
  hold(`${name}: nothing complains`, errors.length === 0, errors.slice(0, 4).join(" | "));
  const own = [site.origin, "data:", `blob:${site.origin}`];
  const foreign = page.requests.filter((it) => !own.some((start) => it.startsWith(start)));
  hold(`${name}: nothing is asked of another site`, foreign.length === 0, foreign.slice(0, 4).join(" "));
}

/** Every page as it opens, in three windows. */
async function look() {
  for (const [name, path] of Object.entries(PAGES)) {
    for (const [kind, how] of Object.entries(LOOKS)) {
      const page = await chrome.page();
      await page.look(how);
      await page.open(at(path));
      await page.picture(join(pictures, `${name}-${kind}.png`), { whole: true });
      const levels = await page.evaluate(`[...document.querySelectorAll("h1, h2, h3, h4")].map((it) => Number(it.tagName[1]))`);
      const orderly = levels[0] === 1 && levels.every((it, k) => k === 0 || (it > 1 && it <= levels[k - 1] + 1));
      hold(`${name} ${kind}: there is one title, and no level of the headings is skipped`, orderly, levels.join(" "));
      const out = await page.evaluate(`(${wide})()`);
      hold(`${name} ${kind}: it does not scroll sideways`, out.length === 0, out.join(", "));
      const faint = await page.evaluate(`(${pale})()`);
      hold(`${name} ${kind}: every text can be read`, faint.length === 0, faint.join(", "));
      const nameless = await page.evaluate(`[...document.querySelectorAll("a, button:not([hidden])")].filter((it) => !(it.textContent.trim() || it.getAttribute("aria-label"))).length`);
      hold(`${name} ${kind}: every link and button has a name`, nameless === 0, nameless);
      if (name !== "check" || !option) sound(page, `${name} ${kind}`);
      await page.close();
    }
  }
}

/** The rattle beside the faults: a segment stands for five of them, and the one of the fault on the screen is marked. */
async function rattle() {
  const page = await chrome.page();
  await page.look(LOOKS.wide);
  await page.open(at("faults/"));
  const segments = await page.evaluate(`document.querySelectorAll(".stem .segment").length`);
  const entries = await page.evaluate(`document.querySelectorAll("main article").length`);
  hold("faults: the rattle has a segment for every five faults", segments === Math.ceil(entries / 5) && entries > 10, `${segments} and ${entries}`);
  // (the eighth fault is one of those that the second segment stands for, and that segment leads to the sixth)
  const sixth = await page.evaluate(`document.querySelectorAll("main article")[5].id`);
  await page.evaluate(`location.hash = document.querySelectorAll("main article")[7].id`);
  const marked = `document.querySelector(".stem .segment[aria-current]")?.getAttribute("href") === "#${sixth}"`;
  await page.until(marked, 10).catch(() => {});
  hold("faults: the segment of the fault on the screen is marked", await page.evaluate(marked));
  // (where nothing is left to read, it is the segment next to the tail, which is the lowest one. In a tall
  // window the last faults end the page far below its top.)
  await page.look({ width: 1440, height: 1600 });
  await page.evaluate(`scrollTo({ top: document.documentElement.scrollHeight, behavior: "instant" })`);
  const last = `(() => {
    const low = (it) => it.getBoundingClientRect().bottom;
    const lowest = [...document.querySelectorAll(".stem .segment")].reduce((a, b) => (low(a) > low(b) ? a : b));
    return lowest.getAttribute("aria-current") === "true";
  })()`;
  await page.until(last, 10).catch(() => {});
  hold("faults: at the end of the page the last segment is marked", await page.evaluate(last));
  await page.close();
}

/** The first page asks both checkers, and they print what the page already said that they print. */
async function home() {
  const page = await chrome.page();
  await page.look(LOOKS.wide);
  await page.open(at(""));
  const answers = `["base", "guizo"].map((it) => ["h3", ".verdict", "pre"].map((part) => document.querySelector("#says-" + it + " " + part).textContent.trim()).join("\\n")).join("\\n\\n")`;
  const told = await page.evaluate(answers);
  await page.evaluate(`document.getElementById("ask").click()`);
  await page.until(`!document.getElementById("ask").disabled`, 300);
  const note = await page.evaluate(`document.getElementById("ask-note").textContent`);
  const provenance = await page.evaluate(`document.getElementById("provenance").textContent`);
  hold("home: both checkers answer in the page", provenance.includes("just now on your machine"), `${note} ${provenance}`);
  console.log(`     ${provenance}`);
  const said = await page.evaluate(answers);
  hold("home: they print what the page said before", said === told, `\n${told}\n---\n${said}`);
  hold("home: the base accepts and Guizo rejects", /^The base\nAccepted\n/.test(said) && /\n\nGuizo\nRejected\n/.test(said), said);
  await page.evaluate(`document.getElementById("statement").scrollIntoView()`);
  await page.picture(join(pictures, "home-asked.png"));
  sound(page, "home asked");
  await page.close();
}

// The programs of the first page. Their models have to say what the records say that the programs answered.
async function demos() {
  const measured = (kind) => {
    const folder = new URL("../../measurements/", import.meta.url);
    const number = (name) => Number(name.match(/-run-(\d+)/)[1]);
    const names = readdirSync(folder).filter((it) => it.startsWith(`${kind}-run-`));
    return JSON.parse(readFileSync(new URL(names.sort((a, b) => number(b) - number(a))[0], folder), "utf8"));
  };
  const page = await chrome.page();
  await page.look({ width: 360, height: 800 });
  await page.open(at(""));
  const out = await page.evaluate(`(${wide})()`);
  hold("demos: nothing is wider than a screen of 360", out.length === 0, out.join(", "));
  await page.look(LOOKS.wide);
  const ask = async (code) => JSON.parse(await page.evaluate(`import(${JSON.stringify(at("js/models.js"))}).then((it) => JSON.stringify(${code}))`));
  for (const { program, arguments: given, printed, exit_status: status } of measured("installments").outputs) {
    if (status !== 0) continue;
    const said = await ask(`it.split(${given.replace(" ", ", ")}, ${program === "proved" ? 0 : 1}).parts.map(it.money).join(" ")`);
    hold(`demos: ${given} is split as the ${program} program did it`, said === printed, said);
  }
  for (const line of measured("programs").said["same-messages"].filter((it) => it.startsWith("VECTOR to-agent "))) {
    const [, hex, json] = line.match(/^VECTOR to-agent (\w+) (.*)$/);
    const said = await ask(`it.readMessages(it.framed([${hex.match(/../g).map((it) => parseInt(it, 16))}]))`);
    hold(`demos: the message ${hex} is read as in the record`, said.status === 0 && said.lines.join("\n") === json, said.lines.join("\n"));
  }
  const limit = (more, version) => ask(`it.runWithLimit(${JSON.stringify({ needs: 9000, limit: 5000, grace: 2000, refuses: true, ...more })}, ${version})`);
  const statuses = [await limit({ needs: 3000 }, 0), await limit({ refuses: false }, 0), await limit({}, 0)].map((it) => it.status);
  hold("demos: the status is the command's own, 124 or 137", String(statuses) === ",124,137", String(statuses));
  hold("demos: each mistake in the limit shows", (await limit({}, 1)).asked === null && (await limit({}, 2)).killed === null && (await limit({}, 3)).left === 5000);
  const kept = await ask(`[0, 1, 2, 3, 4, 5].flatMap((steps) => [true, false].map((full) => it.save({ before: ["a"], after: ["b", "c"], steps, full }).registry.join("")))`);
  hold("demos: at every moment the registry is the old one or the new one", kept.every((it) => it === "a" || it === "bc") && kept.at(-1) === "bc", kept.join(" "));

  for (const id of ["cent", "limit", "save", "message"]) {
    const seen = (what) => page.evaluate(`((it) => ${what})(document.getElementById(${JSON.stringify(id)}))`);
    const verdict = `[...it.querySelectorAll(".ruled")].filter((one) => one.offsetParent).map((one) => one.querySelector(".verdict").textContent).join()`;
    hold(`demos: ${id} can be tried`, await seen(`!it.querySelector(".stage").hidden && it.querySelector(".told").textContent.length > 20`));
    hold(`demos: ${id} is proved as it is`, (await seen(verdict)) === "Proved", await seen(verdict));
    const ways = await seen(`it.querySelectorAll(".ways input").length`);
    for (let k = 1; k < ways; k += 1) {
      await seen(`it.querySelectorAll(".ways input")[${k}].click()`);
      const line = await seen(`[...it.querySelectorAll(".program [data-only]")].filter((one) => one.offsetParent).length`);
      hold(`demos: mistake ${k} of ${id} is refused, and its lines are shown`, (await seen(verdict)) === "Refused" && line > 0, `${await seen(verdict)}, ${line} lines`);
      const faint = await page.evaluate(`(${pale})()`);
      hold(`demos: mistake ${k} of ${id} can be read`, faint.length === 0, faint.join(", "));
    }
  }
  await page.picture(join(pictures, "home-mistakes.png"), { whole: true });
  await page.evaluate(`document.querySelector('[name="start"][value="terminal"]').click()`);
  hold("home: the tab for a terminal shows the command", await page.evaluate(`!document.getElementById("for-agent").offsetParent && document.getElementById("for-terminal").textContent.includes("install.sh")`));
  hold("home: both texts can be copied", (await page.evaluate(`document.querySelectorAll("button[data-copy]:not([hidden])").length`)) === 2);
  hold("demos: nothing went wrong", page.errors.length === 0, page.errors.join("; "));
  await page.close();
}

/** The page of the checker, with proofs that hold, one that does not, and the one that divides the two. */
async function check() {
  const page = await chrome.page();
  await page.look(LOOKS.wide);
  await page.open(at("check/"));
  const state = (id, wanted) => `document.getElementById("${id}").dataset.state === "${wanted}"`;
  const open = (id) => page.evaluate(`document.querySelector('#tabs [data-id="${id}"]').click()`);
  const read = (id) => page.evaluate(`document.getElementById("${id}").textContent`);
  const answered = async (what, id, wanted, seconds) => {
    await page.until(["accepted", "rejected", "unsure"].map((it) => state(id, it)).join(" || "), seconds);
    const seen = `${await read(id)}. ${await read(id.replace("verdict", "summary"))} ${await read("facts")}`;
    hold(`check: ${what}`, await page.evaluate(state(id, wanted)), seen);
    console.log(`     ${seen}`);
  };
  await answered("2 + 2 = 4 is accepted", "verdict", "accepted", 300);
  await page.picture(join(pictures, "check-accepted.png"));
  await page.evaluate(`document.getElementById("break").click()`);
  await answered("2 + 2 = 5 is rejected", "verdict", "rejected", 60);
  await page.picture(join(pictures, "check-rejected.png"));
  await open("two-plus-signs");
  await page.until(state("other-verdict", "accepted"), 300).catch(() => {});
  await answered("Guizo rejects the statement of the first page", "verdict", "rejected", 10);
  await answered("the base accepts it", "other-verdict", "accepted", 10);
  const remark = await read("note");
  hold("check: the page says that the two disagree", remark.startsWith("The base accepts what Guizo rejects."), remark);
  await page.picture(join(pictures, "check-both.png"));

  // A link has the whole text, and the page that it opens says where the text came from.
  const text = await page.evaluate(`document.querySelector("#editor textarea").value`);
  await page.evaluate(`document.getElementById("share").click()`);
  await page.until("location.hash.length > 40", 10);
  const link = await page.evaluate("location.href");
  const other = await chrome.page();
  await other.look(LOOKS.narrow);
  await other.open(link);
  await other.until(state("verdict", "rejected"), 300);
  hold("check: a link opens on the text that it was made from", (await other.evaluate(`document.querySelector("#editor textarea").value`)) === text);
  const warned = await other.evaluate(`document.getElementById("note").textContent`);
  hold("check: a text from a link is announced as one", warned.startsWith("This proof came with the link"), warned);
  await other.picture(join(pictures, "check-shared-narrow.png"), { whole: true });
  sound(other, "check shared");
  await other.close();

  // Files of the library, asked of the fork alone.
  await page.evaluate(`document.getElementById("also").click()`);
  for (const id of ["toy", "nat", "integral"]) {
    await open(id);
    await answered(`${id} is accepted`, "verdict", "accepted", 300);
  }
  sound(page, "check used");
  await page.close();
}

/** The picture that a link to the site shows. */
async function card() {
  const page = await chrome.page();
  await page.look({ width: 1200, height: 630 });
  await page.open(at("card.html"));
  await page.picture(join(folder, "card.png"));
  await page.close();
  const png = await readFile(join(folder, "card.png"));
  const size = `${png.readUInt32BE(16)} by ${png.readUInt32BE(20)}`;
  hold("card.png is 1200 by 630", size === "1200 by 630", size);
  await rm(join(folder, "card.html"));
}

try {
  await look();
  await rattle();
  await demos();
  if (!option) {
    await home();
    await check();
  }
  await card();
} finally {
  await chrome.close();
  site.close();
}
if (wrong.length > 0) {
  console.error(`e2e: ${wrong.length} of the checks failed`);
  process.exitCode = 1;
}
