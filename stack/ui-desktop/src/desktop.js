// Runs ui.js in a desktop window. There the app is in the program, not in a
// WebAssembly instance, so each call that ui.js makes on the app is a request
// to the program. The requests are synchronous, as the calls are: a handler's
// answer is there in time to cancel the browser's own action.
import {mount} from "/__app/ui.js";

// What ui.js reads and writes as the app's memory.
let memory = new Uint8Array(0);

function ask(call, body) {
    const request = new XMLHttpRequest();
    request.open("POST", "/__app/" + call, false);
    request.send(body);
    // An empty frame makes ui.js stop the app and say that the dispatch failed.
    memory = request.status === 200 ? new TextEncoder().encode(request.responseText) : new Uint8Array(0);
    return memory.length;
}

mount(document.getElementById("app"), {
    get memory() {
        return {buffer: memory.buffer};
    },
    ui_bytes(length) {
        if (length !== memory.length) memory = new Uint8Array(length);
        return 0;
    },
    ui_start: () => ask("start"),
    ui_event: () => ask("event", memory),
    ui_log: () => ask("log"),
    ui_stop: () => ask("stop"),
});
