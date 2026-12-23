// Copyright 2026 Yacine Alloul
// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// From web/checker.js of rattle-tab (https://github.com/yacinealloul/rattle-tab, commit
// f4e40b5d5bb717b08b466a4e8f861cec04992873, Apache-2.0). Modified by the Guizo project: there are two
// checkers, the base and the fork, and an index names the files of each; a proof is asked about by its
// text alone; and what only the page of rattle-tab used is not here.

// Loads a checker (antt compiled to WebAssembly, and the library that it reads), and runs each check
// in a fresh worker.

const here = (path) => new URL(path, import.meta.url);

async function fetched(url, part) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${part} (${url}) did not load: HTTP ${response.status}`);
  return response;
}

// The module's bytes as a stream, unzipped here unless the server already did, with the share
// that has arrived reported as it grows.
async function moduleStream(url, total, onProgress) {
  const response = await fetched(url, "The checker's module");
  const reader = response.body.getReader();
  const first = await reader.read();
  let arrived = first.value?.length ?? 0;
  const bytes = new ReadableStream({
    start(controller) {
      if (!first.done) controller.enqueue(first.value);
    },
    async pull(controller) {
      const { done, value } = await reader.read();
      if (done) return controller.close();
      arrived += value.length;
      onProgress(Math.min(1, arrived / total));
      controller.enqueue(value);
    },
    cancel: (reason) => reader.cancel(reason),
  });
  const zipped = first.value?.[0] === 0x1f && first.value?.[1] === 0x8b;
  if (zipped && !("DecompressionStream" in globalThis)) {
    throw new Error("This browser cannot unpack the checker's module (it has no DecompressionStream). A current Chrome, Firefox or Safari can.");
  }
  return zipped ? bytes.pipeThrough(new DecompressionStream("gzip")) : bytes;
}

const compiled = (stream) =>
  WebAssembly.compileStreaming(new Response(stream, { headers: { "content-type": "application/wasm" } })).catch((thrown) => {
    if (!(thrown instanceof WebAssembly.CompileError)) throw thrown;
    throw new Error(`This browser could not compile the checker's module (${thrown.message}). The module uses WebAssembly's current exception handling, which older browsers lack.`);
  });

// The worker's code as one script, fetched once, so that starting a worker for a check asks the
// network for nothing.
async function workerScript() {
  const [host, worker] = await Promise.all(
    ["wasi.js", "worker.js"].map(async (name) => (await fetched(here(name), "The checker's worker")).text()),
  );
  return URL.createObjectURL(new Blob([host, "\n", worker.replace(/^import .*$/m, "")], { type: "text/javascript" }));
}

const once = (make) => {
  let made = null;
  // (what failed is tried again the next time)
  return () => (made ??= make().catch((thrown) => ((made = null), Promise.reject(thrown))));
};
const index = once(async () => (await fetched(here("../checker/index.json"), "The list of the checkers")).json());
const script = once(workerScript);

/** The small project in which a text is checked. It mounts the library, so that `from std.Nat use …` works in it. */
export const SCRATCH = "play/src/Main.antt";
export const PROJECT = {
  "play/antt-project.json": '{"name": "play", "mounts": {"std": "../lib"}}\n',
  "play/src/Lib.antt": "mod Main\n",
};

/**
 * Resolves to `{ sources, commit, check }` for the checker of that name, "base" or "guizo". `sources`
 * maps each path of the library to its text. `check(file, text)` asks about `file`, which holds `text`,
 * and returns `{ command, done, stop }`: `done` resolves to the worker's answer: `{ code, stdout, stderr,
 * output, memoryBytes, ms }`, or, when the run ended before antt answered, `{ kind, failed, output, ms }`
 * with the reason in words in `failed`.
 */
export async function loadChecker(name, onProgress = () => {}) {
  const files = (await index())[name];
  const [module, sources, code] = await Promise.all([
    moduleStream(here(`../checker/${files.module}`), files.bytes, onProgress).then(compiled),
    fetched(here(`../checker/${files.sources}`), "The library").then((response) => response.json()),
    script(),
  ]);

  const check = (file, text) => {
    const args = ["check", "--no-cache", "-j", "1", file];
    const worker = new Worker(code, { type: "module" });
    const began = performance.now();
    const done = new Promise((resolve) => {
      const failed = (why) => resolve({ kind: "worker", failed: why, ms: performance.now() - began });
      worker.onmessage = ({ data }) => resolve(data);
      worker.onerror = (event) => failed(`The worker that runs the checker failed: ${event.message}`);
      worker.onmessageerror = () => failed("The worker that runs the checker sent an answer that could not be read.");
      worker.postMessage({ module, files: { ...PROJECT, ...sources, [file]: text }, args });
    }).finally(() => worker.terminate());
    return { command: `antt ${args.join(" ")}`, done, stop: () => worker.terminate() };
  };

  return { sources, commit: files.commit, check };
}

/** What antt printed, without its warnings, which are about names that a text brings in and does not use. */
export function withoutWarnings(output) {
  let skipping = false;
  return output
    .trimEnd()
    .split("\n")
    .filter((line) => {
      skipping = line.includes(": warning: ") || (skipping && line.startsWith("  "));
      return !skipping;
    })
    .join("\n");
}
