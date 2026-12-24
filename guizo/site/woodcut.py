# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Draws the pictures of the site as SVG, in the manner of the woodcuts of a cordel booklet.

The animal is the cascavel, *Crotalus durissus*, the rattlesnake of Brazil. It shakes its rattle to
warn, so that nobody has to be bitten. Its marks here are those of the species: rhombs with a pale
edge down the back, two dark stripes on the neck, and a dark tail.

The rattle has one segment for every five corrections, so it is drawn from the list and not by hand.
Every irregularity comes from a random generator with a fixed seed for each part: a new segment is added
at the root, and the ones above it keep their marks and make room for it.
"""

from __future__ import annotations

import math
import random
from bisect import bisect_right
from html import escape
from typing import Any, Callable, Iterable, Sequence

Point = tuple[float, float]
Shape = list[Point]
# A mark of the skin, which is there as a whole or not at all: the first shape is its outline.
Mark = list[Shape]


def _path(points: Sequence[Point], close: bool = True) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + ("Z" if close else "")


def _paths(shapes: Iterable[Sequence[Point]]) -> str:
    return "".join(_path(it) for it in shapes)


def _knife(points: Sequence[Point], chance: random.Random, depth: float) -> Shape:
    """The points as a knife would leave them: each a little off, and less so where they are close together."""
    cut = []
    for k, (x, y) in enumerate(points):
        off = min(depth, math.hypot(x - points[k - 1][0], y - points[k - 1][1]) / 5) if len(points) > 1 else depth
        cut.append((x + chance.uniform(-off, off), y + chance.uniform(-off, off)))
    return cut


def _wedge(start: Point, end: Point, width: float, chance: random.Random) -> Shape:
    """One cut of a gouge: it goes in thin, widens and comes out thin."""
    (x0, y0), (x1, y1) = start, end
    length = math.hypot(x1 - x0, y1 - y0) or 1.0
    across = ((y1 - y0) / length, -(x1 - x0) / length)
    at = chance.uniform(0.45, 0.7)
    xm, ym = x0 + (x1 - x0) * at, y0 + (y1 - y0) * at
    half = width / 2
    return [start, (xm + across[0] * half, ym + across[1] * half), end, (xm - across[0] * half, ym - across[1] * half)]


# The rattle

# How many corrections one segment stands for. It was one until there were nineteen: with forty-nine the
# segments got too thin to be told apart.
FOR_EACH_SEGMENT = 5


def segments(listed: Sequence[Any]) -> list[Sequence[Any]]:
    """The corrections that each segment stands for, from the tip on, where the oldest are. The newest may have room left."""
    return [listed[at : at + FOR_EACH_SEGMENT] for at in range(0, len(listed), FOR_EACH_SEGMENT)]


# The place of a segment: how far from the root its lower edge is, the room that it has, and half its width.
Shell = tuple[float, float, float]


def _shells(count: int, length: float, half: float) -> list[Shell]:
    """The place of each segment, from the tip on: a button, and below it each one newer and a little larger."""
    rooms = [1.7, *(1 + 0.95 * k / (count - 1) for k in range(1, count))][:count]
    unit = length / (sum(rooms) or 1)
    shells = []
    low = length
    for room in rooms:
        low -= room * unit
        shells.append((low, room * unit, half * (1 - 0.6 * ((low + room * unit / 2) / length) ** 1.8)))
    return shells


def _segment(bend: _Part, root: float, shell: Shell, place: int, line: float, deep: float) -> tuple[Shape, Shape]:
    """The black shape of a segment, which swells on both sides of a groove, and the one cut that gives it its light.

    Its points say how far they are from the middle, towards the lit side, and how high up in its room. `line` is the
    least thickness of what is left black. `deep` is how far it goes on below, where the scales of the tail cover it.
    """
    chance = random.Random(f"segment {place}")
    low, room, half = shell
    lean = chance.uniform(-0.03, 0.03)
    groove = (-0.14 + chance.uniform(-0.02, 0.02)) * half
    cap = min(0.52 * room, 0.42 * half)
    foot = -deep / room

    def put(points: Sequence[Point], depth: float) -> Shape:
        # It goes round the tail, so its ends are nearer to the tip than its middle.
        return _knife([bend.place(root + low + y * room + 0.14 * x * x / half + x * lean, x) for x, y in points], chance, depth * line)

    def swelling(side: int) -> Shape:
        """One side of the shape: out from the groove, round the shoulder, and in under the segment above."""
        inner = groove * side
        flat = half - cap - inner
        if place:
            below = [(half - 0.9 * cap, foot)] if deep else [(inner + flat * 0.12, 0.0), (inner + flat * 0.42, -0.12), (inner + flat * 0.8, -0.13)]
            shoulder = ((0.86, -0.07), (0.30, 0.08), (0.0, 0.34), (0.08, 0.58), (0.38, 0.78), (0.90, 0.94), (1.7, 1.2))
            points = below + [(half - x * cap, y) for x, y in shoulder]
        else:
            points = [(inner + (half - inner) * 0.4, -0.10)]
            points += [(half * x, y) for x, y in ((0.78, -0.05), (1.0, 0.16), (1.02, 0.42), (0.86, 0.68), (0.56, 0.88), (0.20, 0.98))]
        return [(side * x, y) for x, y in points]

    middle = [] if deep else [(groove, 0.14 if place else 0.05)]
    outline = put(middle + swelling(-1) + swelling(1)[::-1], 0.2)
    if not place:
        shine = ((0.28, 0.85), (0.60, 0.73), (0.80, 0.52), (0.82, 0.29), (0.66, 0.10), (0.34, 0.05), (0.48, 0.24), (0.52, 0.44), (0.44, 0.65))
        return outline, put([(half * x, y) for x, y in shine], 0.13)
    # The cut comes in between two segments on the side in the shade, rises over the groove, and fills the lit swelling.
    far, near = -half, half - 1.2 * line
    thick = min(max(0.24, 0.8 * line / room), 1.7 * line / room)
    edge = max(0.09, 0.5 * line / room)
    above = [(near - 0.50 * cap, 0.88), ((near + groove) / 2, 0.95), (groove, 1.25), ((far + groove) / 2, 1.0), (far + 0.9 * cap, 1.0)]
    shade = [(far + 0.50 * cap, 0.84), (far + 0.95 * cap, 0.86 - 0.55 * thick), ((far + groove) / 2, 0.88 - thick), (groove - 0.12 * half, 0.88 - 0.6 * thick)]
    ridge = [(groove, 0.84), (groove + 0.08 * half, 0.54)]
    if deep:
        lit = [(groove + 0.10 * half, 0.24), (groove + 0.10 * half, foot), (near - 0.75 * cap, foot)]
    else:
        lit = [(groove + 0.24 * half, edge + 0.12), (groove + 0.47 * half, edge + 0.01), (near - 0.75 * cap, edge + 0.02)]
    lit += [(near - 0.20 * cap, edge + 0.14), (near, 0.40), (near - 0.12 * cap, 0.64)]
    return outline, put(above + shade + ridge + lit, 0.17)


def _noise(bend: _Part, root: float, length: float, half: float) -> str:
    """The strokes on both sides that show the sound. They appear when the rattle shakes."""
    chance = random.Random("noise")
    strokes = []
    for side in (-1, 1):
        for k in range(9):
            s = root + length * (0.03 + 0.115 * k)
            near = half * (1.36 + 0.12 * (k % 2) - 0.03 * k)
            far = near + half * chance.uniform(0.4, 0.62)
            strokes.append(_wedge(bend.place(s, side * near), bend.place(s + (k - 3.5) * 0.07 * half, side * far), 0.12 * half, chance))
    return f'<path class="noise" fill="currentColor" aria-hidden="true" d="{_paths(strokes)}"/>'


def _shaker(listed: Sequence[tuple[str, str]], bend: _Part, root: float, length: float, half: float) -> str:
    """The segments from the root to the tip, so that each covers the upper edge of the one below.

    `bend` is the line that they follow, `root` is where they start on it, and `half` is half the width there. They shake
    about the root, which is where the group that turns has its origin. A segment is a link if it has an address.
    """
    x, y = bend.place(root, 0)
    parts = [f'<g transform="translate({x:.0f} {y:.0f})"><g class="shaker"><g transform="translate({-x:.0f} {-y:.0f})">']
    shells = _shells(len(listed), length, half)
    for place in range(len(listed) - 1, -1, -1):
        address, label = listed[place]
        outline, light = _segment(bend, root, shells[place], place, half / 12, 0.35 * half if place == len(listed) - 1 else 0.0)
        drawn = f'<path fill="currentColor" d="{_path(outline)}"/><path fill="var(--paper)" d="{_path(light)}"/>'
        parts.append(f'<a href="{escape(address)}" class="segment"><title>{escape(label)}</title>{drawn}</a>' if address else f"<g>{drawn}</g>")
    parts.append("</g></g></g>")
    return "".join(parts)


# The body


def _curve(knots: Sequence[Point], pieces: int = 14) -> Shape:
    """A smooth line through the knots (Catmull-Rom)."""
    padded = [knots[0], *knots, knots[-1]]
    points: Shape = []
    for k in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[k - 1 : k + 3]
        for step in range(pieces):
            t = step / pieces
            points.append(
                tuple(
                    0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t**3)
                    for a in (0, 1)
                )
            )
    points.append(knots[-1])
    return points


class _Part:
    """A stretch of the body between its two sides, which have the same number of points.

    A place in it is a distance from the start, along the middle, and how far it is from there to a side:
    1 is on the first side and -1 on the second. `back` says in the same way where the back of the animal
    is, for each point: 1, -1, or something between where the body bends and the back changes sides.
    """

    def __init__(self, one: Shape, other: Shape, back: Callable[[int], float]):
        self.one, self.other = one, other
        self.back = [back(k) for k in range(len(one))]
        middle = [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(one, other)]
        self.far = _measured(middle)

    @property
    def length(self) -> float:
        return self.far[-1]

    @property
    def outline(self) -> Shape:
        return self.one + self.other[::-1]

    def _step(self, s: float) -> tuple[int, float]:
        k = min(max(bisect_right(self.far, s), 1), len(self.far) - 1)
        return k, (s - self.far[k - 1]) / (self.far[k] - self.far[k - 1] or 1.0)

    def _side(self, side: Shape, s: float) -> Point:
        k, t = self._step(min(max(s, 0.0), self.length))
        (x0, y0), (x1, y1) = side[k - 1], side[k]
        return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t

    def place(self, s: float, across: float) -> Point:
        (a, b), (c, d) = self._side(self.one, s), self._side(self.other, s)
        return (a + c + (a - c) * across) / 2, (b + d + (b - d) * across) / 2

    def half(self, s: float) -> float:
        """Half the thickness."""
        (a, b), (c, d) = self._side(self.one, s), self._side(self.other, s)
        return math.hypot(a - c, b - d) / 2

    def up(self, s: float) -> float:
        k, t = self._step(min(max(s, 0.0), self.length))
        return self.back[k - 1] + (self.back[k] - self.back[k - 1]) * t


def _measured(line: Shape) -> list[float]:
    """How far each point of a line is from its start."""
    far = [0.0]
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        far.append(far[-1] + math.hypot(x1 - x0, y1 - y0))
    return far


def _beside(line: Shape, half: Callable[[float], float]) -> tuple[Shape, Shape]:
    """The two sides of a stretch of the body, from its middle line and half its thickness at each part of the way."""
    far = _measured(line)
    one, other = [], []
    for k, (x, y) in enumerate(line):
        before, after = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        size = (math.hypot(dx, dy) or 1.0) / half(far[k] / far[-1])
        one.append((x + dy / size, y - dx / size))
        other.append((x - dy / size, y + dx / size))
    return one, other


# The skin: rhombs with a pale edge in a row along the back, and scales between them.
RHOMB = 31.0
ROOM = 78.0


def _skin(part: _Part, chance: random.Random, first: float, last: float, room: float = ROOM) -> list[Mark]:
    """The rhombs from `first` on, `room` apart, and the scales after each, as long as they end before `last`."""
    rhombs: list[Mark] = []
    scales: list[Mark] = []
    s = first
    while s + RHOMB <= last:
        half = part.half(s)

        def put(x: float, y: float) -> Point:
            if abs(part.up(s)) > 0.5:
                return part.place(s + x, 0.26 * part.up(s + x) + y / half)
            # Where the body bends away the rhomb stands across the bend, and is a little shorter.
            (a, b), (c, d), (e, g) = part.place(s, y / half), part.place(s - 9, 0), part.place(s + 9, 0)
            return a + (e - c) / math.hypot(e - c, g - d) * x * 0.86, b + (g - d) / math.hypot(e - c, g - d) * x * 0.86

        rhomb = []
        for shrink in (0.0, 5.8):
            a, b = RHOMB - shrink * 1.3, half * 0.60 - shrink
            corners = [(-a, 0), (-a / 2, b / 2), (0, b), (a / 2, b / 2), (a, 0), (a / 2, -b / 2), (0, -b), (-a / 2, -b / 2)]
            rhomb.append(_knife([put(x, y) for x, y in corners], chance, 0.6))
        rhomb.append(_knife([put(x, y) for x, y in ((-7, 0), (0, 4), (7, 0), (0, -4))], chance, 0.6))
        rhombs.append(rhomb)
        between = s + room / 2
        if between + 24 < last:
            side = math.copysign(1, part.up(between))
            for level, reach, size in ((0.62, (0,), 4.4), (0.30, (0,), 3.6), (-0.10, (-11, 11), 4.4), (-0.36, (-24, 0, 24), 4.4)):
                for step in reach:
                    x, y = part.place(between + step, side * level)
                    scales.append([_knife([(x - size, y), (x, y - size * 0.8), (x + size, y), (x, y + size * 0.8)], chance, 0.5)])
        s += room
    for outline, *_ in rhombs:
        scales = _apart(scales, outline, 9.0)
    return rhombs + scales


def _belly(part: _Part, chance: random.Random, last: float) -> list[Mark]:
    """The cuts along the first side, which is the belly where the back is on the second."""
    cuts = []
    along = _measured(part.one)
    s = 6.0
    while s < along[-1]:
        k = min(max(bisect_right(along, s), 1), len(along) - 1)
        middle = part.far[k - 1] + (part.far[k] - part.far[k - 1]) * (s - along[k - 1]) / (along[k] - along[k - 1] or 1.0)
        shown = -part.up(middle)
        # (they get shorter where the body bends away)
        if middle < last and shown > 0.2:
            half = part.half(middle)
            depth = chance.uniform(11, 17) * min(1.0, shown + 0.1)
            cuts.append([_wedge(part.place(middle, 1 - 3 / half), part.place(middle + 4, 1 - (3 + depth) / half), 4.4, chance)])
        s += 11.5
    return cuts


def _neck_stripes(part: _Part, first: float, chance: random.Random) -> list[Mark]:
    """The mark of the species: two dark stripes down the neck, each between two pale lines."""
    cuts = []
    last = part.length - 9
    for level, width in ((0.62, 3.6), (0.18, 3.6), (-0.24, 3.2)):
        upper, lower = [], []
        for k in range(25):
            s = first + (last - first) * k / 24
            thick = width * math.sin(math.pi * min(1.0, 0.12 + k / 24 * 0.95)) ** 0.5 if k < 24 else 1.8
            upper.append(part.place(s, part.up(s) * level + thick / 2 / part.half(s)))
            lower.append(part.place(s, part.up(s) * level - thick / 2 / part.half(s)))
        cuts.append([_knife(upper + lower[::-1], chance, 0.5)])
    return cuts


def _apart(marks: Iterable[Mark], over: Shape, room: float = 13.0) -> list[Mark]:
    """The marks without those that `over`, the outline of what lies on top, would leave a poor rest of.

    Those are the ones with their middle under it, or nearer to its edge than `room`.
    """
    kept = []
    for mark in marks:
        x, y = (sum(it) / len(mark[0]) for it in zip(*mark[0]))
        under, near = False, math.inf
        for (x0, y0), (x1, y1) in zip(over, [*over[1:], over[0]]):
            if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
                under = not under
            dx, dy = x1 - x0, y1 - y0
            t = min(max(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1.0), 0.0), 1.0)
            near = min(near, math.hypot(x - x0 - dx * t, y - y0 - dy * t))
        if not under and near >= room:
            kept.append(mark)
    return kept


def _cut(marks: Iterable[Mark]) -> str:
    return f'<path fill="var(--paper)" fill-rule="evenodd" d="{_paths(shape for mark in marks for shape in mark)}"/>'


def _lining(side: Shape, first: float = 24.0, last: float = 24.0) -> Shape:
    """The line of paper along one side. It is one more cut: it goes in thin and comes out thin.

    `first` and `last` are how long it takes to get to its width.
    """
    far = _measured(side)
    one, other = _beside(side, lambda t: max(4.5 * min(1.0, t * far[-1] / first, (1 - t) * far[-1] / last), 0.01))
    return one + other[::-1]


def _filled(part: _Part, marks: Iterable[Mark], lines: Sequence[Shape] = ()) -> str:
    """A stretch of the body with its skin.

    The sides are lined with paper, and the ends are not: the body goes on from there.
    """
    return (
        f'<path fill="var(--paper)" d="{_paths(lines or (_lining(part.one), _lining(part.other)))}"/>'
        f'<path fill="currentColor" d="{_path(part.outline)}"/>{_cut(marks)}'
    )


# How many points each edge of a turn has. They start at the right end and take the near side first.
TURN = 120


def _turn(cx: float, cy: float, rx: float, ry: float, half: float, chance: random.Random, gap: float = 0.0) -> tuple[Shape, Shape]:
    """The outer and the inner edge of one turn of the body on the ground.

    `gap` is how much longer the opening in the middle is, at each end, than the thickness leaves it.
    """
    outer, inner = [], []
    for k in range(TURN):
        x, y = math.cos(math.tau * k / TURN), math.sin(math.tau * k / TURN)
        size = math.hypot(x / rx, y / ry) / half
        outer.append((cx + rx * x + x / rx / size, cy + ry * y + y / ry / size))
        # The opening ends in a point on both sides, as a cut does. (A line at the same distance from the
        # middle would cross itself there, where the turn is short.)
        inner.append((cx + (rx - half + gap) * x, cy + max(ry - half * 0.98, 8) * math.copysign(abs(y) ** 2, y)))
    return _knife(outer, chance, 0.8), _knife(inner, chance, 0.7)


def _around(outer: Shape, inner: Shape, steps: Iterable[int]) -> _Part:
    """The part of a turn with these points. The back is up: on the inner edge in front, on the outer one behind."""
    taken = [k % TURN for k in steps]
    return _Part([outer[k] for k in taken], [inner[k] for k in taken], lambda k: max(-1.0, min(1.0, -1.7 * math.sin(math.tau * taken[k] / TURN))))


def _lower(over: Shape) -> str:
    """The turn that lies below: a whole ring. `over` is the outline of what lies on it."""
    outer, inner = _turn(430, 636, 330, 78, 47, random.Random("lower coil"))
    # It starts and ends behind, where the turn above covers it. The rhombs share the ring evenly, and
    # there is one at each end.
    quarter, half = TURN // 4, TURN // 2
    ring = _around(outer, inner, range(-quarter, TURN - quarter + 1))
    room = ring.length / (2 * round(ring.length / ROOM / 2))
    start = ring.far[quarter] % room
    skin = _skin(ring, random.Random("lower coil skin"), start, ring.length, room) + _belly(ring, random.Random("lower coil belly"), ring.length)
    return (
        f'<path fill="currentColor" stroke="var(--paper)" stroke-width="9" stroke-linejoin="round" paint-order="stroke" d="{_path(outer)}"/>'
        f'<path fill="var(--paper)" d="{_paths([inner, _lining(inner[1:half]), _lining(inner[half + 1 :])])}"/>{_cut(_apart(skin, over))}'
    )


def _upper(tail: _Part) -> tuple[str, str, Shape]:
    """The turn that lies above: its far side, its near side, and the outline of the near side.

    The near side rises at the left end and becomes the neck. The two are one stretch, so the skin and
    the edges run on without a seam. `tail` lies on the far side.
    """
    # (where it has come out of the coil)
    seen = tail.one[10:] + tail.other[:9:-1]
    # The opening ends where the tail comes out of it.
    outer, inner = _turn(446, 572, 246, 54, 44, random.Random("upper coil"), 1)
    front = TURN // 4
    rise = _curve([(446, 626), (370, 623), (301, 616), (240, 598), (199, 556), (188, 498), (226, 440), (290, 406), (354, 382), (394, 354), (409, 316), (396, 278), (356, 251), (286, 240)], 8)
    chance = random.Random("neck")
    neck = [_knife(side[1:], chance, 0.8) for side in _beside(rise, lambda t: 44 - 18 * max(0.0, (t - 0.22) / 0.78) ** 1.2)]
    near = _Part(outer[: front + 1] + neck[0], inner[: front + 1] + neck[1], lambda k: -1.0)
    # The skin comes from behind the right end and goes round it.
    before = 18
    bend = _around(outer, inner, range(-before, front + 1))
    whole = _Part(bend.one + neck[0], bend.other + neck[1], lambda k: bend.back[k] if k <= before + front else -1.0)
    striped = whole.length - 278.0
    end = whole.far[before]
    # The last rhomb leaves some room to the stripes.
    room = (striped - 10 - RHOMB - end) / round((striped - 10 - RHOMB - end) / ROOM)
    skin = _apart(_skin(whole, random.Random("upper coil front"), end - room, striped, room), seen)
    marks = skin + _belly(whole, random.Random("upper coil belly"), striped) + _neck_stripes(whole, striped, chance)
    # The far side ends at the left where the neck covers it.
    hidden = 68
    far = _around(outer, inner, range(TURN + front, hidden - 1, -1))
    behind = _around(outer, inner, range(TURN, hidden - 1, -1))
    skin = _apart(_apart(_skin(behind, random.Random("upper coil back"), ROOM, behind.length), near.outline), seen)
    drawn = (
        # (the opening in the middle is in the shade, and its line ends behind the tail)
        f'<path fill="currentColor" d="{_path(inner)}"/>' + _filled(far, skin, (_lining(far.one), _lining(inner[hidden:107])))
    )
    return drawn, _filled(near, marks, (_lining(near.one), _lining(near.other, 9))), near.outline


def _head(x: float, y: float, size: float, chance: random.Random) -> str:
    """The head, which looks to the left. Its measure has the neck at (0, 0)."""

    def put(points: Sequence[Point], depth: float = 0.7) -> Shape:
        return [(x + a * size, y + b * size) for a, b in _knife(points, chance, depth)]

    skull = [(14, -25), (-14, -31), (-40, -41), (-62, -43), (-84, -36), (-106, -25), (-126, -17), (-134, -8), (-135, 3), (-130, 10), (-112, 17), (-84, 23), (-58, 32), (-34, 40), (-14, 39), (0, 31), (14, 27.6)]
    mouth = [(-133, 5), (-112, 8), (-84, 12), (-58, 18), (-32, 25), (-56, 14), (-84, 8.5), (-112, 4)]
    brow = [(-52, -34), (-70, -34), (-90, -26), (-72, -28)]
    stripe = [(-60, -13), (-40, -4), (-20, 12), (-6, 22), (-22, 5), (-42, -11)]
    nostril = [(-121, -8), (-116, -11), (-112, -7), (-117, -4)]
    pit = [(-101, -6), (-95, -9), (-91, -4), (-97, -1)]
    chin = [(-104, 13), (-76, 17), (-52, 26), (-78, 20)]
    scales = [[(a - 4, b), (a, b - 3), (a + 4, b), (a, b + 3)] for a, b in ((-34, -30), (-18, -23), (-36, -18), (-20, -11), (-2, -16), (-4, -3), (-16, 32), (-32, 34))]
    ex, ey, er = x - 75 * size, y - 17 * size, 9.5 * size
    tongue = _knife([(-134, 0), (-160, 5), (-176, -4), (-192, -7), (-178, 1), (-168, 7), (-177, 14), (-190, 21), (-172, 17), (-159, 10), (-134, 5)], chance, 0.5)
    return (
        f'<path class="tongue" fill="currentColor" d="{_path([(x + a * size, y + b * size) for a, b in tongue])}"/>'
        # (its back edge has no line: the neck goes on from there)
        f'<path fill="currentColor" stroke="var(--paper)" stroke-width="7" stroke-linejoin="round" paint-order="stroke" d="{_path(put(skull, 0.9), False)}"/>'
        f'<path fill="var(--paper)" d="{_paths([put(mouth, 0.4), put(brow, 0.4), put(stripe, 0.5), put(nostril, 0.4), put(pit, 0.4), put(chin, 0.4), *(put(it, 0.4) for it in scales)])}"/>'
        f'<circle fill="var(--paper)" cx="{ex:.1f}" cy="{ey:.1f}" r="{er:.1f}"/>'
        f'<path fill="currentColor" d="{_path([(ex, ey - er + 1), (ex + 2.6 * size, ey), (ex, ey + er - 1), (ex - 2.6 * size, ey)])}"/>'
    )


# The tail


# The line that the tail and the rattle follow, from inside the coil to beyond the longest rattle. The tail is its first
# three stretches. `SPAN` is how many pieces a stretch is drawn in.
GESTURE = [(557, 625), (607, 564), (659, 508), (701, 447), (728, 382), (741, 316), (740, 250), (727, 188), (706, 133), (679, 84)]
SPAN = 9


def _tail(tail: _Part, bend: _Part, end: float, grain: float, rings: Sequence[tuple[float, float, int, float]], chance: random.Random, foot: Shape) -> str:
    """The tail: black, with small cuts of light, and with its last ring of scales closed over the root of the rattle.

    It ends at `end` on the line `bend`. `grain` is the size of its marks. Each of `rings` is a ring of cuts: how far up it
    is, where its first cut is, how many it has, and how long they are. `foot` is the lower edge.
    """
    half = tail.half(tail.length)
    # The last ring has four scales, round at the top, between these places across.
    ends = (1.0, 0.5, -0.08, -0.62, -1.0)
    scale = [(0.0, 0.0), (0.05, 4.0), (0.2, 7.6), (0.4, 9.4), (0.62, 9.4), (0.82, 7.6), (0.96, 4.0)]
    scales: Shape = []
    for first, last in zip(ends, ends[1:]):
        for part, s in scale:
            across = first + (last - first) * part
            scales.append(bend.place(end + (s + (3.5 * across + 1.5) * across) * grain, across * half))
    scales = _knife(scales, chance, 0.5 * grain)
    cuts: list[Mark] = []
    for far, first, many, size in rings:
        for k in range(many):
            across = first - 0.38 * k
            s = tail.length * far + 9 * grain * across * across
            long = size * (1 - 0.14 * k) * grain * chance.uniform(0.92, 1.08)
            cuts.append([_wedge(tail.place(s - long, across), tail.place(s + long, across * 0.98), 0.72 * long, chance)])
    return (
        # In the shade the scales and the rattle are both black, so a line of paper parts them.
        f'<path fill="var(--paper)" stroke="var(--paper)" stroke-width="{5.2 * grain:.1f}" stroke-linejoin="round" d="{_path(scales[len(scale) + 3 :])}"/>'
        f'<path fill="currentColor" d="{_path(tail.one + scales + tail.other[::-1] + foot)}"/>{_cut(cuts)}'
    )


def cascavel(segments: Iterable[tuple[str, str]], title: str) -> str:
    """The whole animal, coiled and with its tail up, with one segment of the rattle for each `(address, label)`.

    Each segment is a link with its label. The colours come from the page: `currentColor` is the ink and
    `var(--paper)` the paper that a cut lets through.
    """
    listed = list(segments)
    chance = random.Random("cascavel")
    ground = []
    for x, y, reach in ((84, 700, 74), (120, 728, 96), (246, 756, 70), (420, 766, 120), (610, 752, 96), (742, 724, 84), (800, 696, 60)):
        ground.append(_wedge((x - reach / 2, y), (x + reach / 2, y + chance.uniform(-2, 2)), 7, chance))
    for _ in range(320):
        chance.random()  # (an older tail took these, and the head stays as it was cut)
    line = _curve(GESTURE, SPAN)
    bend = _Part(*_beside(line, lambda t: 1.0), lambda k: 1.0)
    gouge = random.Random("raised tail")
    tail = _Part(*(_knife(side, gouge, 0.8) for side in _beside(line[: 3 * SPAN + 1], lambda t: 36.2 - 2 * t)), lambda k: -1.0)
    rings = [(0.27, 0.73, 1, 7.8), (0.36, 0.54, 2, 7.8), (0.45, 0.73, 4, 7.6), (0.54, 0.54, 3, 7.2), (0.63, 0.73, 3, 6.8)]
    rings += [(0.72, 0.54, 2, 6.4), (0.81, 0.73, 2, 5.8)]
    far, near, over = _upper(tail)
    end = bend.far[3 * SPAN]
    root, length = end + 8, 419 * len(listed) / (len(listed) + 10)
    body = [
        f'<path fill="currentColor" d="{_paths(ground)}"/>',
        _lower(over),
        far,
        _noise(bend, root, length, 34),
        _shaker(listed, bend, root, length, 34),
        f'<path fill="var(--paper)" d="{_paths((_lining(tail.one), _lining(tail.other)))}"/>',
        _tail(tail, bend, end, 1.0, rings, gouge, []),
        near,
        _head(286, 240, 1.0, chance),
    ]
    return (
        f'<svg class="cascavel" viewBox="36 96 800 684" role="group" aria-label="{escape(title)}" xmlns="http://www.w3.org/2000/svg">'
        + "".join(body)
        + "</svg>"
    )


def rattle(segments: Iterable[tuple[str, str]], title: str) -> str:
    """The rattle alone and large, upright, with one segment for each `(address, label)`."""
    listed = list(segments)
    chance = random.Random("tail of the rattle")
    length = 41.0 * len(listed)
    top = 454 - length
    # It leans to the light, as on the animal, and a short one leans less.
    sway = min(1.0, length / 780)
    rise = [(208 + (16 * math.sin(math.pi * k / 6) - 34 * (k / 6) ** 2) * sway, 505 - (length + 60) * k / 6) for k in range(7)]
    line = _curve([(190, 646), (198, 576), *rise], SPAN)
    bend = _Part(*_beside(line, lambda t: 1.0), lambda k: 1.0)
    tail = _Part(*(_knife(side, chance, 0.8) for side in _beside(line[SPAN : 2 * SPAN + 1], lambda t: 79 - 3 * t)), lambda k: 1.0)
    low, end = bend.far[SPAN], bend.far[2 * SPAN]
    # Below, the tail comes apart into its scales: the picture ends there, and not the animal.
    foot = [bend.place(low - 24 * (k % 2), 79 * (k / 6 - 1)) for k in range(1, 12)]
    loose = []
    for below, long, width, first in ((25, 13, 12, 2), (47, 10, 9, 1), (64, 6, 6, 2)):
        for k in range(first, 12, 2):
            x = 79 * (k / 6 - 1)
            loose.append(_wedge(bend.place(low - below - long, x), bend.place(low - below + long, x), width, chance))
    return (
        f'<svg class="rattle" viewBox="30 {top:.0f} 350 {651 - top:.0f}" role="group" aria-label="{escape(title)}" xmlns="http://www.w3.org/2000/svg">'
        f"{_noise(bend, end + 17, length, 76)}{_shaker(listed, bend, end + 17, length, 76)}"
        f'<path fill="currentColor" d="{_paths(loose)}"/>{_tail(tail, bend, end, 2.17, [(0.16, 0.73, 3, 5.8), (0.46, 0.54, 2, 5.4)], chance, foot)}</svg>'
    )


# Small pieces


def bell() -> str:
    """The other thing that the word guizo names: the small round bell with a slit. It is the mark of the project."""
    chance = random.Random("bell")
    ball = _knife([(32 + 25.5 * math.cos(math.tau * k / 26), 37 + 25 * math.sin(math.tau * k / 26)) for k in range(26)], chance, 0.45)
    loop = [(32 + r * math.cos(math.tau * k / 12), 8.6 + r * math.sin(math.tau * k / 12)) for r in (7.4, 3.2) for k in range(12)]
    slit = _knife([(13, 40), (25, 38.4), (39, 38.4), (51, 40), (51, 44), (39, 42.8), (25, 42.8), (13, 44)], chance, 0.3)
    holes = [[(x + 4.9 * math.cos(math.tau * k / 9), 42 + 4.9 * math.sin(math.tau * k / 9)) for k in range(9)] for x in (14.5, 49.5)]
    light = _knife([(15, 29), (20, 21.5), (28, 17), (24, 22), (19, 28)], chance, 0.3)
    return (
        '<svg class="bell" width="32" height="32" viewBox="0 0 64 64" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'
        f'<path fill="currentColor" fill-rule="evenodd" d="{_path(loop[:12])}{_path(loop[12:])}"/>'
        f'<path fill="currentColor" d="{_path(ball)}"/><path fill="var(--paper)" d="{_paths([slit, light, *holes])}"/></svg>'
    )


def edge(name: str) -> str:
    """The lower edge of a cover, as a knife leaves it. It is stretched to the width of the page."""
    chance = random.Random(f"edge {name}")
    line: Shape = [(0, chance.uniform(6, 11))]
    while line[-1][0] < 1180:
        line.append((line[-1][0] + chance.uniform(18, 74), chance.uniform(4, 13)))
    line.append((1240, chance.uniform(6, 11)))
    return f'<svg class="edge" viewBox="0 0 1240 16" preserveAspectRatio="none" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><path d="{_path([(0, 0), *line, (1240, 0)])}"/></svg>'


if __name__ == "__main__":
    import sys

    many = int(sys.argv[2]) if len(sys.argv) > 2 else 9
    print({"rattle": rattle, "cascavel": cascavel}[sys.argv[1]]([(f"#{k}", f"segment {k}") for k in range(many)], "A cascavel"))
