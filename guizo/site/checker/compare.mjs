// Copyright 2026 Yacine Alloul
// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// From tools/compare.mjs and tools/reference.mjs of rattle-tab (https://github.com/yacinealloul/rattle-tab,
// commit f4e40b5d5bb717b08b466a4e8f861cec04992873, Apache-2.0). Modified by the Guizo project: one program
// makes both, the module runs over the files and the system calls that the page gives it, and each check has
// a thread of its own.

// Runs the native checker and the module on the same proof files and compares what they say: the exit
// status and both streams, byte for byte. It also holds each verdict against the `-- expect:` line that the
// fixtures of upstream start with.
//
// Usage: node compare.mjs BUILD_FOLDER OUTPUT_FOLDER [LANES]
// BUILD_FOLDER is what build.sh wrote. It writes comparison.json, and reference.json and
// reference-surface.json, which have the native answers.
// It ends with 1 if one file got two different answers, or if the module accepted what must be refused.

import { execFile } from "node:child_process";
import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import { availableParallelism } from "node:os";
import { join, resolve } from "node:path";
import { Worker } from "node:worker_threads";
import { gunzipSync } from "node:zlib";

const [build, output] = process.argv.slice(2, 4).map((path) => resolve(path));
const lanes = Number(process.argv[4]) || availableParallelism();
const root = join(build, "sources");
const TIMEOUT = 300_000; // milliseconds that one check may take
// The call stack of the thread of a check, in MiB: about what a browser gives.
const STACK = 1;

async function under(folder) {
  const found = [];
  for (const entry of await readdir(join(root, folder), { withFileTypes: true })) {
    const path = `${folder}/${entry.name}`;
    if (entry.isDirectory()) found.push(...(await under(path)));
    else found.push(path);
  }
  return found.sort();
}
const proofs = (files) => files.filter((it) => it.endsWith(".antt"));
const texts = async (files) => Object.fromEntries(await Promise.all(files.map(async (file) => [file, await readFile(join(root, file), "utf8")])));

const native = (args) =>
  new Promise((done) => {
    const options = { cwd: root, timeout: TIMEOUT, maxBuffer: 64 << 20 };
    execFile(join(build, "antt"), args, options, (error, stdout, stderr) =>
      done({ code: error ? (error.killed ? "timeout" : (error.code ?? `signal ${error.signal}`)) : 0, stdout, stderr }),
    );
  });

const module = await WebAssembly.compile(gunzipSync(await readFile(join(build, "antt.wasm.gz"))));
const inModule = (files, args) =>
  new Promise((done) => {
    const worker = new Worker(new URL("./compare-worker.mjs", import.meta.url), {
      workerData: { module, files, args },
      resourceLimits: { stackSizeMb: STACK },
    });
    const finish = (answer) => {
      clearTimeout(late);
      worker.terminate();
      done(answer);
    };
    const late = setTimeout(() => finish({ failed: "timeout" }), TIMEOUT);
    worker.once("message", finish);
    worker.once("error", (thrown) => finish({ failed: String(thrown) }));
  });

function expected(text) {
  const reject = /^-- expect: reject(?: \[(\w+)\])?/.exec(text);
  if (reject) return { verdict: "reject", kind: reject[1] ?? null };
  return /^-- expect: accept/.test(text) ? { verdict: "accept", kind: null } : null;
}

// What each kind of case is checked among: a core fixture imports nothing, a module of the library is
// checked in the library, and a fixture of the surface language among all of both.
const library = await texts([...(await under("lib")), ...(await under("docs"))]);
const core = await texts(proofs([...(await under("fixtures/accept")), ...(await under("fixtures/reject"))]));
const surface = await texts(await under("fixtures/surface"));
const everything = { ...library, ...surface };
const ofTheLibrary = /^lib\/(src\/[^/]+|reals\/src\/.+)$/;
const cases = [
  ...Object.keys(core).map((file) => ({ file, among: "alone", files: { [file]: core[file] } })),
  ...proofs(Object.keys(library))
    .filter((file) => ofTheLibrary.test(file))
    .map((file) => ({ file, among: "library", files: library })),
  ...proofs(Object.keys(surface)).map((file) => ({ file, among: "surface", files: everything })),
];

const rows = [];
const answers = [];
let next = 0;
async function lane() {
  while (next < cases.length) {
    const { file, among, files } = cases[next++];
    const args = ["check", "--no-cache", "-j", "1", file];
    const [there, here] = await Promise.all([native(args), inModule(files, args)]);
    const same = !here.failed && here.code === there.code && here.stdout === there.stdout && here.stderr === there.stderr;
    const wanted = expected(files[file]);
    answers.push({ file, among, ...there });
    rows.push({
      file,
      among,
      same,
      native: there.code,
      module: here.failed ? null : here.code,
      expected: wanted?.verdict ?? null,
      ...(same ? {} : { native_says: (there.stdout + there.stderr).slice(-600), module_says: here.failed ?? (here.stdout + here.stderr).slice(-600) }),
    });
    if (rows.length % 200 === 0) console.error(`${rows.length} of ${cases.length}`);
  }
}
const began = Date.now();
await Promise.all(Array.from({ length: lanes }, lane));
const byFile = (a, b) => (a.file < b.file ? -1 : 1);
rows.sort(byFile);
answers.sort(byFile);

const tally = (list) => ({
  files: list.length,
  same: list.filter((it) => it.same).length,
  no_answer: list.filter((it) => it.module === null).length,
  different_answer: list.filter((it) => !it.same && it.module !== null).length,
  must_be_rejected: list.filter((it) => it.expected === "reject").length,
  accepted_though_it_must_be_rejected: list.filter((it) => it.expected === "reject" && it.module === 0).length,
});
const comparison = {
  schema: 1,
  what: "the answers of the module beside those of the native checker of the same commit: exit status, standard output and standard error",
  facts: JSON.parse(await readFile(join(build, "facts.json"), "utf8")),
  node: process.version,
  stack_mib: STACK,
  lanes,
  seconds: Math.round((Date.now() - began) / 1000),
  all: tally(rows),
  core: tally(rows.filter((it) => it.among === "alone")),
  library: tally(rows.filter((it) => it.among === "library")),
  surface: tally(rows.filter((it) => it.among === "surface")),
  not_the_same: rows.filter((it) => !it.same),
};
await mkdir(output, { recursive: true });
const write = (name, value, space) => writeFile(join(output, name), `${JSON.stringify(value, null, space)}\n`);
await write("comparison.json", comparison, 1);
await write("reference.json", { cases: answers.filter((it) => it.among !== "surface"), sources: core });
await write("reference-surface.json", { cases: answers.filter((it) => it.among === "surface"), sources: surface });
console.log(JSON.stringify({ ...comparison, facts: undefined, not_the_same: undefined }, null, 1));
for (const row of comparison.not_the_same.slice(0, 20)) console.log(`${row.file}: native ${row.native}, module ${row.module}: ${row.module_says.slice(-200)}`);
process.exitCode = comparison.all.different_answer || comparison.all.accepted_though_it_must_be_rejected ? 1 : 0;
