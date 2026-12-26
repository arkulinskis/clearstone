from anvil import *
import anvil.js

from ._anvil_designer import RiskMapTemplate

TONE = [(2, "low"), (4, "medium"), (8, "high"), (12, "very"), (16, "stop")]


class RiskMap(RiskMapTemplate):
    """The risks on a 4 by 4 grid: where each one is today (outline) and where the measure brings it (solid). Only numbers are drawn."""

    def draw(self, risks):
        cell, pad = 64, 22
        out = []
        for s in range(1, 5):
            for k in range(1, 5):
                tone = next(t for top, t in TONE if s * k <= top)
                out.append("<rect class='pi-c pi-c-%s' x='%d' y='%d' width='%d' height='%d' rx='7'></rect>" % (tone, pad + (k - 1) * cell + 2, (4 - s) * cell + 2, cell - 4, cell - 4))
        for n in range(1, 5):
            out.append("<text class='pi-ax' x='%d' y='%d'>%d</text><text class='pi-ax' x='8' y='%d'>%d</text>" % (pad + (n - 0.5) * cell, 4 * cell + 16, n, (4 - n + 0.5) * cell + 4, n))
        spots, said = {}, []

        def place(sev, lik):
            i = spots.get((sev, lik), 0)
            spots[(sev, lik)] = i + 1
            return pad + (lik - 1) * cell + 18 + (i % 3) * 15, (4 - sev) * cell + 20 + (i // 3 % 3) * 14
        for r in risks:
            a = place(r["sev"], r["lik"]) if r["before"] else None
            b = place(r["sev2"], r["lik2"]) if r["after"] else None
            if a and b and a != b:
                out.append("<line class='pi-move' x1='%d' y1='%d' x2='%d' y2='%d'></line>" % (a[0], a[1], b[0], b[1]))
            if a:
                out.append("<circle class='pi-was' cx='%d' cy='%d' r='9'></circle><text class='pi-wn' x='%d' y='%d'>%d</text>" % (a[0], a[1], a[0], a[1] + 4, r["pos"]))
            if b:
                out.append("<circle class='pi-is' cx='%d' cy='%d' r='9'></circle><text class='pi-in' x='%d' y='%d'>%d</text>" % (b[0], b[1], b[0], b[1] + 4, r["pos"]))
                said.append("risk %d ends at %d" % (r["pos"], r["after"][2]))
        anvil.js.get_dom_node(self.grid).innerHTML = "<svg viewBox='0 0 %d %d' role='img' aria-label='Risk map: %s'>%s</svg>" % (pad + 4 * cell, 4 * cell + 22, ", ".join(said) or "nothing scored yet", "".join(out))
