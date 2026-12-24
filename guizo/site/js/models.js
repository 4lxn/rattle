// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// What the programs of the first page do, for its demonstrations. The programs themselves are in guizo/programs and
// guizo/examples, with their proofs. These are models of them for the browser, and nothing is proved about them.
// test/e2e.mjs asks them what the records say that the real programs answered.
//
// `version` is 0 for the program as it is, and otherwise the number of the mistake, in the order of demos.toml.
// Nothing here touches the page.

/** guizo/examples/installments: a price in cents, in so many parts. */
export function split(total, count, version = 0) {
  const least = Math.floor(total / count);
  const left = version === 1 ? 0 : total % count;
  const parts = Array.from({ length: count }, (_, k) => (k < left ? least + 1 : least));
  return { parts, least, sum: parts.reduce((sum, part) => sum + part, 0) };
}

/** The price as the program prints it. */
export const money = (cents) => `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, "0")}`;

/** guizo/programs/time_limit: what comes next. `sent` is null, { asked: time } or { forced: true }. */
function next({ limit, grace }, ended, sent, now, version) {
  if (ended) return { what: "finish" };
  if (sent === null) {
    if (now < limit) return { what: "wait", time: limit - now };
    return { what: ["ask", "force", "ask", "finish"][version] };
  }
  if ("asked" in sent) {
    const room = version === 2 ? limit : grace;
    const waited = Math.max(0, now - sent.asked);
    return waited < room ? { what: "wait", time: room - waited } : { what: "force" };
  }
  return { what: "wait", time: Infinity };
}

/**
 * guizo/programs/run_with_limit: a command that needs so long, under a limit. One that `refuses` goes on after it was
 * asked to end, and any other ends at once then. Gives when it was asked and killed, when it ended, or null if it
 * was left running, and the status, or null if the command's own.
 */
export function runWithLimit({ needs, limit, grace, refuses }, version = 0) {
  const told = { asked: null, killed: null, ended: null, left: null };
  let [now, sent, end] = [0, null, needs];
  for (;;) {
    const { what, time } = next({ limit, grace }, now >= end, sent, now, version);
    if (what === "wait") now = Math.min(end, now + time);
    if (what === "ask") {
      [told.asked, sent] = [now, { asked: now }];
      if (!refuses) end = now;
    }
    if (what === "force") {
      [told.killed, sent, end] = [now, { forced: true }, now];
    }
    if (what === "finish") {
      if (now < end) return { ...told, left: now, status: null };
      return { ...told, ended: now, status: told.killed !== null ? 137 : told.asked !== null ? 124 : null };
    }
  }
}

/**
 * guizo/programs/keep_registry: a text of so many lines takes the place of another, and the program is ended after
 * so many of its steps: the draft is made, half of it is written, all of it, the disk has it, the draft gets the
 * name. `full` is a disk that does not take the draft. Gives the lines of the registry, those of the draft, or
 * null if there is none, and what the program said, or null if it never came to that.
 */
export function save({ before, after, steps, full }, version = 0) {
  const text = version === 1 ? after.slice(0, Math.floor(after.length / 2)) : after;
  const calls = [
    (it) => ({ ...it, draft: [] }),
    (it) => ({ ...it, draft: text.slice(0, Math.floor(text.length / 2)) }),
    (it) => ({ ...it, draft: text }),
    (it) => (full ? { ...it, draft: null, said: version === 2, over: true } : it),
    (it) => (it.over ? it : { registry: it.draft, draft: null, said: true, over: true }),
  ];
  return calls.slice(0, steps).reduce((it, call) => call(it), { registry: before, draft: null, said: null, over: false });
}

/** The most bytes that a frame may say it has. */
const MOST = 1048576;

/** Reads a message for an agent, in the format of postcard. Each part gives its value, or throws where it has none. */
class Reader {
  constructor(bytes) {
    [this.bytes, this.at] = [bytes, 0];
  }
  byte() {
    if (this.at === this.bytes.length) throw new RangeError("it ends too early");
    return this.bytes[this.at++];
  }
  number(bits) {
    let value = 0n;
    for (let shift = 0n; shift < bits; shift += 7n) {
      const byte = BigInt(this.byte());
      value |= (byte & 127n) << shift;
      if (byte < 128n) {
        if (value >> bits) break;
        return value;
      }
    }
    throw new RangeError("the number is too large");
  }
  text() {
    const size = this.number(64n);
    if (size > this.bytes.length - this.at) throw new RangeError("it ends too early");
    const from = this.at;
    this.at += Number(size);
    return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(this.bytes.subarray(from, this.at));
  }
  texts() {
    const found = [];
    for (let left = this.number(64n); left > 0n; left -= 1n) found.push(this.text());
    return found;
  }
  message() {
    const kinds = [
      () => `{"Ping":{"nonce":${this.number(64n)}}}`,
      () => '"Facts"',
      () =>
        `{"Run":{"task":${this.number(64n)},"program":${JSON.stringify(this.text())},` +
        `"arguments":${JSON.stringify(this.texts())},"milliseconds":${this.number(32n)}}}`,
      () => `{"Stop":{"task":${this.number(64n)}}}`,
    ];
    const kind = kinds[Number(this.number(32n))];
    if (!kind) throw new RangeError("there is no such message");
    const line = kind();
    if (this.at < this.bytes.length) throw new RangeError("something follows it");
    return line;
  }
}

/** The line of JSON for a message, or null if the bytes are none. */
export function messageLine(bytes) {
  try {
    return new Reader(bytes).message();
  } catch {
    return null;
  }
}

/** The bytes in a frame: their number in 4 bytes, the lowest first, and then themselves. */
export const framed = (bytes) => [...[0, 8, 16, 24].map((shift) => (bytes.length >>> shift) & 255), ...bytes];

/** guizo/programs/read_to_agent: a line for each frame, and the status. */
export function readMessages(input, version = 0) {
  const lines = [];
  let fine = true;
  for (let at = 0; at < input.length; ) {
    const size = at + 4 <= input.length ? new DataView(Uint8Array.from(input.slice(at, at + 4)).buffer).getUint32(0, true) : Infinity;
    if (size > MOST || size > input.length - at - 4) return { lines: [...lines, `{"Broken":{"at":${at}}}`], status: 2 };
    const line = messageLine(Uint8Array.from(input.slice(at + 4, at + 4 + size)));
    lines.push(line ?? `{"Malformed":{"frame":${lines.length},"bytes":${size}}}`);
    if (version === 1 && line === null) return { lines, status: 2 };
    fine = version === 2 ? line !== null : fine && line !== null;
    at += 4 + size;
  }
  return { lines, status: fine ? 0 : 2 };
}
