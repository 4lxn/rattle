// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Runs one check for compare.mjs in a thread of its own, over the files and the system calls that the page
// gives the module.

import { parentPort, workerData } from "node:worker_threads";
import { Files, run } from "./wasi.js";

const { module, files, args } = workerData;
try {
  const { code, stdout, stderr } = run(module, { args: ["antt", ...args], env: { TERM: "dumb" }, files: new Files(files) });
  parentPort.postMessage({ code, stdout, stderr });
} catch (thrown) {
  // (the engine stopped the module: it gave no answer)
  parentPort.postMessage({ failed: `${thrown?.name ?? "Error"}: ${thrown?.message ?? thrown}` });
}
