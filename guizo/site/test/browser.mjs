// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Drives a Chrome without a window through its DevTools protocol, with nothing but Node.

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";

const PLACES = [
  process.env.CHROME,
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
];
const TYPES = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml", ".png": "image/png", ".woff": "font/woff", ".gz": "application/gzip", ".txt": "text/plain; charset=utf-8", ".xml": "application/xml",
};

const wait = (ms) => new Promise((done) => setTimeout(done, ms));

/**
 * Serves `folder` under `prefix`, as the forge does: a missing file gets 404.html. That page names
 * everything by its whole address, which begins with `address`, and here it gets the address of this
 * server. Resolves to `{ origin, asked, close }`.
 */
export async function serve(folder, prefix, address) {
  const root = resolve(folder);
  const asked = [];
  const server = createServer(async (request, response) => {
    const path = decodeURIComponent(new URL(request.url, "http://here").pathname);
    asked.push(path);
    const inside = path.startsWith(prefix) ? normalize(join(root, path.slice(prefix.length))) : null;
    const file = inside && (path.endsWith("/") ? join(inside, "index.html") : inside);
    try {
      if (!file?.startsWith(root)) throw new Error("not in the folder");
      const body = await readFile(file);
      response.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream", "content-length": body.length });
      response.end(body);
    } catch {
      response.writeHead(404, { "content-type": TYPES[".html"] });
      const lost = await readFile(join(root, "404.html"), "utf8").catch(() => "not found");
      response.end(lost.replaceAll(address, `http://${request.headers.host}${prefix}`));
    }
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  return { origin: `http://127.0.0.1:${server.address().port}`, asked, close: () => (server.close(), server.closeAllConnections()) };
}

/** Starts the browser. Resolves to `{ page, close }`; `page()` opens a new tab. */
export async function browser() {
  const chrome = PLACES.find((it) => it && existsSync(it));
  if (!chrome) throw new Error("no Chrome found: name it in CHROME");
  const profile = await mkdtemp(join(tmpdir(), "guizo-site-"));
  const child = spawn(
    chrome,
    ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", ...(process.env.CI ? ["--no-sandbox"] : []), "about:blank"],
    { stdio: "ignore" },
  );
  let port = "";
  for (let tries = 0; !port && tries < 600; tries += 1) {
    await wait(100);
    port = await readFile(join(profile, "DevToolsActivePort"), "utf8").catch(() => "");
  }
  if (!port) throw new Error("Chrome did not open its port in a minute");
  const [number, path] = port.trim().split("\n");
  const socket = new WebSocket(`ws://127.0.0.1:${number}${path}`);
  await new Promise((done, failed) => ((socket.onopen = done), (socket.onerror = failed)));

  let last = 0;
  const answers = new Map();
  const listeners = new Map(); // what a session is told, by its id
  socket.onmessage = ({ data }) => {
    const { id, result, error, method, params, sessionId } = JSON.parse(data);
    if (id) {
      const { done, failed } = answers.get(id);
      answers.delete(id);
      if (error) failed(new Error(error.message));
      else done(result);
    } else listeners.get(sessionId)?.(method, params);
  };
  const send = (method, params = {}, sessionId = undefined) =>
    new Promise((done, failed) => {
      answers.set((last += 1), { done, failed });
      socket.send(JSON.stringify({ id: last, method, params, sessionId }));
    });

  /** A tab: `errors` has what its console and its scripts complained of, and `requests` every address it asked for. */
  async function page() {
    const { targetId } = await send("Target.createTarget", { url: "about:blank" });
    const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
    const tell = (method, params) => send(method, params, sessionId);
    const errors = [];
    const requests = [];
    let loaded = () => {};
    listeners.set(sessionId, (method, params) => {
      if (method === "Page.loadEventFired") loaded();
      if (method === "Network.requestWillBeSent") requests.push(params.request.url);
      if (method === "Runtime.exceptionThrown") errors.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text);
      if (method === "Log.entryAdded" && params.entry.level === "error") errors.push(`${params.entry.text} ${params.entry.url ?? ""}`);
      if (method === "Runtime.consoleAPICalled" && params.type === "error") errors.push(params.args.map((it) => it.value ?? it.description).join(" "));
    });
    for (const domain of ["Page", "Runtime", "Log", "Network"]) await tell(`${domain}.enable`);

    const evaluate = async (expression) => {
      const { result, exceptionDetails } = await tell("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (exceptionDetails) throw new Error(`${expression}: ${exceptionDetails.exception?.description ?? exceptionDetails.text}`);
      return result.value;
    };
    return {
      errors,
      requests,
      evaluate,
      /** `dark` and `still` say what the reader has asked the system for: dark colours, and less motion. */
      async look({ width, height, dark = false, still = true }) {
        await tell("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
        const features = [{ name: "prefers-color-scheme", value: dark ? "dark" : "light" }, { name: "prefers-reduced-motion", value: still ? "reduce" : "no-preference" }];
        await tell("Emulation.setEmulatedMedia", { features });
      },
      async open(url) {
        const done = new Promise((resolved) => (loaded = resolved));
        await tell("Page.navigate", { url });
        await Promise.race([done, wait(30_000).then(() => Promise.reject(new Error(`${url} did not load in 30 s`)))]);
        await evaluate("document.fonts.ready.then(() => true)");
      },
      /** Waits until the expression holds. */
      async until(expression, seconds) {
        const began = Date.now();
        while (!(await evaluate(expression))) {
          if (Date.now() - began > seconds * 1000) throw new Error(`after ${seconds} s it does not hold: ${expression}`);
          await wait(100);
        }
      },
      /** Takes a picture of the window, or of the whole page. */
      async picture(file, { whole = false } = {}) {
        const { data } = await tell("Page.captureScreenshot", { format: "png", captureBeyondViewport: whole, ...(whole ? { clip: await size() } : {}) });
        await writeFile(file, Buffer.from(data, "base64"));
      },
      close: () => send("Target.closeTarget", { targetId }),
    };
    async function size() {
      const { cssContentSize } = await tell("Page.getLayoutMetrics");
      return { x: 0, y: 0, width: cssContentSize.width, height: cssContentSize.height, scale: 1 };
    }
  }

  return {
    page,
    async close() {
      const gone = new Promise((done) => child.once("exit", done));
      send("Browser.close").catch(() => {});
      await Promise.race([gone, wait(5000)]);
      socket.close();
      child.kill();
      await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }).catch(() => {});
    },
  };
}
