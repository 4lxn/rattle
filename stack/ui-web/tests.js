function check(ok, message) {
    if (!ok) throw new Error(message);
}

function counter_updates_in_browser(host, wasm) {
    const app = new WebAssembly.Instance(wasm).exports;
    const stop = mount(host, app);
    const button = host.querySelector("button");
    const span = button.querySelector("span");
    const text = span.firstChild;
    check(button.textContent === "Count 0", "initial counter");
    text.dispatchEvent(new Event("click", {bubbles: true}));
    check(button.textContent === "Count 0", "text targets do not trigger ancestor handlers");
    const observer = new MutationObserver(() => {});
    observer.observe(host, {childList: true, characterData: true, subtree: true});
    span.click(); // The handler belongs to the button, not the span.
    const writes = observer.takeRecords();
    observer.disconnect();
    check(host.textContent === "Count 1", "counter click");
    check(writes.length === 1 && writes[0].target === text, "one existing text node changed");

    // A new descendant with its own handler must win. Only one app receives it.
    const other = new WebAssembly.Instance(wasm).exports;
    const detach = mount(span, other);
    span.querySelector("button").click();
    check(span.textContent === "Count 1", "nested event");
    detach();
    check(span.firstChild === text, "nested unmount restored parent content");

    const second = mount(span, other);
    button.click(); // The parent now needs to update the nested host's contents.
    check(!other.ui_bytes(1) && span.firstChild === text && text.data === "2", "parent resumed");
    second();

    mount(span, other);
    const orphan = span.firstChild;
    stop();
    orphan.click();
    check(!other.ui_bytes(1) && !span.querySelector("button"), "nested app released with parent");
    check(!host.firstChild && !app.ui_bytes(1), "unmount released the page");
    const again = mount(host, app);
    stop(); // A stale disposer cannot tear down the new app.
    host.firstChild.click();
    check(host.textContent === "Count 1", "one listener after remount");
    again();

    // Discarding a branch must also retire any apps mounted below it.
    for (const patch of [["remove", [], 0], ["replace", [0], "new"]]) {
        host.replaceChildren(build(host.ownerDocument, ["div", {}, [["section", {}, [["p", {}, []]]]]]));
        const nested = host.querySelector("p");
        mount(nested, other);
        apply(host, patch);
        check(!other.ui_bytes(1) && !nested.firstChild, "discarded branch released its app");
    }
    host.replaceChildren();
}

function patch_kinds_preserve_nodes(host) {
    host.replaceChildren(document.createTextNode(""));
    apply(host, ["replace", [], ["section", {}, ["a", ["input", {id: "old"}, []]]]]);
    const list = host.firstChild;
    const field = list.lastChild;
    field.value = "edited";
    field.focus();
    apply(host, ["move", [], 1, 0]);
    check(list.firstChild === field && document.activeElement === field, "identity and focus");
    apply(host, ["attrs", [0], {title: "日本語"}]);
    check(!field.hasAttribute("id") && field.title === "日本語", "attribute update");
    apply(host, ["insert", [], 1, ["b", {}, ["<i>⚙</i>"]]]);
    check(list.querySelector("b").firstChild.data === "<i>⚙</i>", "literal text");
    apply(host, ["move", [], 0, 2]);
    apply(host, ["remove", [], 1]);
    check(list.lastChild === field && field.value === "edited", "forward move and removal");
    check(list.textContent === "<i>⚙</i>" && list.childNodes.length === 2, "final tree");

    // Exercise the insertBefore fallback even on browsers with moveBefore.
    const shadow = host.appendChild(document.createElement("div")).attachShadow({mode: "open"});
    shadow.appendChild(list);
    list.moveBefore = undefined;
    field.focus();
    field.setSelectionRange(1, 4, "backward");
    apply(shadow, ["move", [], 1, 0]);
    check(shadow.activeElement === field && list.firstChild === field && field.value === "edited" &&
          field.selectionStart === 1 && field.selectionEnd === 4 && field.selectionDirection === "backward",
          "fallback preserves focus and selection in a shadow root");
    host.replaceChildren();

    // A changed value can clear a draft after submit. A matching echo
    // or an unrelated patch must leave the user's edit alone.
    host.appendChild(build(document, ["input", {value: "old"}, []]));
    const input = host.firstChild;
    input.focus();
    input.value = "draft";
    input.setSelectionRange(1, 3);
    apply(host, ["attrs", [], {value: "old", title: "editing"}]);
    check(input.value === "draft", "unchanged default preserves edits");
    apply(host, ["attrs", [], {value: "draft"}]);
    check(input.selectionStart === 1 && input.selectionEnd === 3, "echo preserves selection");
    apply(host, ["attrs", [], {value: ""}]);
    check(input.value === "" && input.defaultValue === "", "clear a dirty input");
    apply(host, ["attrs", [], {value: "ignored", type: "file"}]);
    check(input.type === "file" && input.value === "", "never assign a file path");
    host.replaceChildren();
}

// A custom element can send input from inside setAttribute. Ignore it
// while the DOM still has a mix of old and new node positions.
function rendering_cannot_trigger_another_dispatch(host) {
    customElements.define("step-box", class extends HTMLElement {
        static observedAttributes = ["data-step"];
        attributeChangedCallback(name, before, value) {
            if (value === "1") this.dispatchEvent(new Event("input", {bubbles: true}));
        }
    });
    const memory = new WebAssembly.Memory({initial: 1});
    const bytes = new Uint8Array(memory.buffer);
    const put = value => new TextEncoder().encodeInto(JSON.stringify(value), bytes).written;
    const attrs = step => ({"data-on-click": "add", "data-on-input": "add", "data-step": String(step)});
    let step = 0;
    let depth;
    const stop = mount(host, {
        memory,
        ui_bytes: () => 0,
        ui_start: () => put(["step-box", attrs(0), ["0"]]),
        ui_event() {
            depth = new DataView(memory.buffer).getUint32(4, true);
            step++;
            return put([false, false, [["attrs", [], attrs(step)], ["text", [0], String(step)]]]);
        },
        ui_stop() {},
    });
    host.firstChild.click();
    check(host.firstChild.dataset.step === "1" && host.textContent === "1", "atomic frame");
    host.firstChild.dispatchEvent(new Event("input", {bubbles: true}));
    check(host.firstChild.dataset.step === "2" && host.textContent === "2", "input after frame");
    const shadow = host.firstChild.attachShadow({mode: "open"});
    shadow.appendChild(document.createElement("button")).click();
    check(step === 3 && depth === 0, "the custom element is the target in the app tree");
    stop();
}
