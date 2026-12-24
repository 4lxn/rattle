// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// A button with `data-copy` copies the text of the element that has the id there. Without a script it stays hidden.

const LONG = 1600; // milliseconds

for (const button of document.querySelectorAll("button[data-copy]")) {
  const from = document.getElementById(button.dataset.copy);
  const name = button.textContent;
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(from.textContent.trimEnd());
      button.textContent = "Copied";
    } catch {
      // Where the browser does not let a page copy, the text is marked, so that a key does it.
      getSelection().selectAllChildren(from);
      button.textContent = "Marked";
    }
    setTimeout(() => (button.textContent = name), LONG);
  });
}
