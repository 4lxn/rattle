// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0

// Shakes a rattle: site.css moves it while its place has the class `shaking`.

const LONG = 900; // milliseconds

const still = matchMedia("(prefers-reduced-motion: reduce)");

/** Shakes the rattle in `place` once. A second call while it shakes changes nothing. */
export function shake(place) {
  if (still.matches || place.classList.contains("shaking")) return;
  place.classList.add("shaking");
  setTimeout(() => place.classList.remove("shaking"), LONG);
}
