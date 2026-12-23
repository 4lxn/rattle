// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Asks both checkers about Main.antt, as the first page does, and writes down what they print.
//
// Usage: node ask.mjs FOLDER OUTPUT_FILE [RUN]
// FOLDER has the folders `base` and `guizo`, each as ../checker/build.sh wrote it. It fails unless the
// base accepts the text and the fork refuses it.

import { readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { Files, run } from "../checker/wasi.js";
import { PROJECT, SCRATCH, withoutWarnings } from "../js/checker.js";

const [folder, output, number] = process.argv.slice(2);
if (!output) {
  console.error("usage: node ask.mjs FOLDER OUTPUT_FILE [RUN]");
  process.exit(2);
}
const text = await readFile(new URL("Main.antt", import.meta.url), "utf8");
const answers = { run: Number(number) || null, date: new Date().toISOString().slice(0, 10) };
for (const [name, expected] of [["base", 0], ["guizo", 1]]) {
  const root = join(folder, name, "sources");
  const files = { ...PROJECT, [SCRATCH]: text };
  for (const entry of await readdir(join(root, "lib"), { recursive: true, withFileTypes: true })) {
    if (!entry.isFile()) continue;
    const path = join(entry.parentPath, entry.name);
    files[path.slice(root.length + 1).replaceAll("\\", "/")] = await readFile(path, "utf8");
  }
  const module = await WebAssembly.compile(gunzipSync(await readFile(join(folder, name, "antt.wasm.gz"))));
  const args = ["antt", "check", "--no-cache", "-j", "1", SCRATCH];
  const { code, output: said } = run(module, { args, env: { TERM: "dumb" }, files: new Files(files) });
  answers[name] = { code, printed: withoutWarnings(said) };
  console.log(`${name}: exit ${code}\n${answers[name].printed}\n`);
  if (code !== expected) {
    console.error(`ask: ${name} was to end with ${expected}`);
    process.exitCode = 1;
  }
}
if (!process.exitCode) await writeFile(output, `${JSON.stringify(answers, null, 1)}\n`);
