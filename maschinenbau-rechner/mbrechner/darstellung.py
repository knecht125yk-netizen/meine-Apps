"""Formeldarstellung (Mathtext → PNG) und Diagramme/Skizzen mit Matplotlib.

Wird von der GUI und vom PDF-/Word-Export gemeinsam genutzt.
"""
from __future__ import annotations

import io
import math
from functools import lru_cache

import matplotlib

matplotlib.use("Agg", force=False)
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib import mathtext  # noqa: E402
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch  # noqa: E402
from .rechnung import fmt  # noqa: E402

# Gemeinsame Farbpalette für Desktop, Web, Diagramme und Export
FARBEN = {
    "akzent": "#2563eb", "akzent_dunkel": "#1d4ed8", "akzent_hell": "#dbeafe",
    "text": "#0f172a", "grau": "#64748b", "rand": "#e2e8f0", "flaeche": "#f8fafc",
    "hintergrund": "#f1f5f9", "nav": "#0f172a",
    "gruen": "#16a34a", "gruen_hell": "#dcfce7", "gruen_dunkel": "#166534",
    "rot": "#dc2626", "rot_hell": "#fee2e2", "rot_dunkel": "#991b1b",
    "gelb_hell": "#fef9c3", "gelb_dunkel": "#854d0e", "orange": "#f59e0b",
}
BLAU = FARBEN["akzent"]
ROT = FARBEN["rot"]
GRUEN = FARBEN["gruen"]
GRAU = FARBEN["grau"]
ORANGE = FARBEN["orange"]

matplotlib.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#cbd5e1",
    "axes.labelcolor": "#334155",
    "axes.titlecolor": FARBEN["text"],
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "grid.color": "#e2e8f0",
    "grid.alpha": 1.0,
    "xtick.color": "#64748b",
    "ytick.color": "#64748b",
    "legend.frameon": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


@lru_cache(maxsize=512)
def formel_png(latex: str, groesse: int = 15, dpi: int = 130, farbe: str = "black") -> bytes:
    """Formel (Mathtext, ohne $) als PNG rendern."""
    buf = io.BytesIO()
    latex = latex.replace(r"\frac", r"\dfrac")  # Brüche in voller Größe
    try:
        mathtext.math_to_image(f"${latex}$", buf, prop=FontProperties(size=groesse), dpi=dpi,
                               format="png", color=farbe)
    except Exception:  # Fallback: Formel als Klartext
        buf = io.BytesIO()
        fig = Figure(figsize=(6, 0.4), dpi=dpi)
        fig.text(0, 0.3, latex, fontsize=groesse * 0.7)
        fig.savefig(buf, format="png", bbox_inches="tight", transparent=True)
    return buf.getvalue()


def diagramm_png(plot: dict, breite=7.0, hoehe=4.2, dpi=150) -> bytes | None:
    if not plot:
        return None
    fig = Figure(figsize=(breite, hoehe), dpi=dpi)
    zeichne(plot, fig)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="white")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Zeichenfunktionen
# ---------------------------------------------------------------------------

def zeichne(plot: dict, fig: Figure):
    fig.clear()
    if not plot:
        return
    typ = plot.get("typ")
    fn = {
        "biegung": _biegung, "knickung": _knickung, "torsion": _torsion,
        "querschnitt": _querschnitt, "stab": _stab, "pressung": _pressung,
        "mohr": _mohr, "balken": _balken, "passfeder": _passfeder, "zahnrad": _zahnrad, "zylinder": _zylinder,
        "skizze": _skizze, "auflager": _auflager, "verlauf": _verlauf, "toleranz": _toleranz, "biegebalken": _biegebalken,
    }.get(typ)
    if fn:
        fn(plot, fig)
    try:
        fig.tight_layout()
    except Exception:
        pass


def _biegung(p, fig):
    l, a, lf = p["l"], p["a"], p["lastfall"]
    ax0 = fig.add_subplot(3, 1, 1)
    ax1 = fig.add_subplot(3, 1, 2, sharex=ax0)
    ax2 = fig.add_subplot(3, 1, 3, sharex=ax0)
    # Systemskizze
    ax0.set_title("System", fontsize=9, loc="left")
    ax0.plot([0, l], [0, 0], color="black", lw=4)
    krag = lf.startswith("Krag")
    if krag:
        ax0.add_patch(Rectangle((-0.03 * l, -0.6), 0.03 * l, 1.2, color=GRAU, hatch="///", fill=False))
    else:
        for x in (0, l):
            ax0.add_patch(Polygon([[x, 0], [x - 0.02 * l, -0.5], [x + 0.02 * l, -0.5]], color=GRAU))
    if "Einzellast" in lf:
        xF = l if krag else a
        ax0.annotate("", xy=(xF, 0.05), xytext=(xF, 1.0),
                     arrowprops=dict(arrowstyle="-|>", color=ROT, lw=2))
        ax0.text(xF, 1.05, "F", color=ROT, ha="center", fontsize=9)
    else:
        for k in range(11):
            x = l * k / 10
            ax0.annotate("", xy=(x, 0.05), xytext=(x, 0.6),
                         arrowprops=dict(arrowstyle="-|>", color=ROT, lw=1))
        ax0.plot([0, l], [0.6, 0.6], color=ROT, lw=1)
        ax0.text(l / 2, 0.7, "q", color=ROT, ha="center", fontsize=9)
    ax0.set_ylim(-0.8, 1.4)
    ax0.axis("off")
    # Momentenverlauf
    x, M = p["x"], [m / 1000 for m in p["M"]]
    ax1.fill_between(x, M, color=BLAU, alpha=0.25)
    ax1.plot(x, M, color=BLAU)
    ax1.set_ylabel("M in N·m", fontsize=8)
    ax1.invert_yaxis()
    ax1.grid(alpha=0.3)
    ax1.set_title("Biegemomentenverlauf", fontsize=9, loc="left")
    # Biegelinie
    w = [-v for v in p["w"]]
    ax2.plot(x, w, color=ROT, lw=2)
    ax2.axhline(0, color="black", lw=0.8)
    i = max(range(len(w)), key=lambda k: abs(w[k]))
    ax2.plot(x[i], w[i], "o", color=ROT)
    ax2.annotate(f"f = {abs(w[i]):.3g} mm", (x[i], w[i]), textcoords="offset points",
                 xytext=(5, -12), fontsize=8)
    ax2.set_ylabel("w in mm", fontsize=8)
    ax2.set_xlabel("x in mm", fontsize=8)
    ax2.grid(alpha=0.3)
    ax2.set_title("Biegelinie", fontsize=9, loc="left")
    for ax in (ax1, ax2):
        ax.tick_params(labelsize=7)


def _knickung(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(p["lams"], p["linie"], color=BLAU, lw=2, label="Knickspannungslinie")
    ax.plot(p["lams"], p["euler"], color=GRAU, lw=1, ls="--", label="Euler-Hyperbel")
    ax.axvline(p["lam0"], color=GRUEN, ls=":", label=f"λ0 = {p['lam0']:.0f}")
    ax.axhline(p["Re"], color=GRAU, lw=0.8, ls="-.", label="Re")
    ax.plot(p["lam"], p["sK"], "o", color=ROT, ms=8, label=f"Stab: λ = {p['lam']:.1f}")
    ax.set_ylim(0, p["Re"] * 1.4)
    ax.set_xlabel("Schlankheitsgrad λ")
    ax.set_ylabel("σ_K in N/mm²")
    ax.set_title("Knickspannungsdiagramm", fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    # kleine Skizze des Eulerfalls
    ins = fig.add_axes([0.80, 0.42, 0.14, 0.3])
    _eulerfall_skizze(ins, p["fall"])


def _eulerfall_skizze(ax, fall):
    ax.axis("off")
    ax.set_xlim(-1, 1)
    ax.set_ylim(-0.3, 2.4)
    import numpy as np
    y = np.linspace(0, 2, 50)
    if fall == 1:
        x = 0.5 * (1 - np.cos(np.pi * y / 4))
    elif fall == 2:
        x = 0.4 * np.sin(np.pi * y / 2)
    elif fall == 3:
        x = 0.35 * np.sin(np.pi * y / 2) * (1 - y / 2.6)
    else:
        x = 0.3 * (1 - np.cos(np.pi * y))
    ax.plot(x, y, color=BLAU, lw=2)
    ax.plot([0, 0], [0, 2], color=GRAU, lw=0.8, ls="--")
    ax.add_patch(Rectangle((-0.4, -0.15), 0.8, 0.15, color=GRAU))
    if fall == 4:
        ax.add_patch(Rectangle((-0.4, 2), 0.8, 0.15, color=GRAU))
    elif fall in (2, 3):
        ax.plot([0], [2], "o", color=GRAU)
    ax.annotate("", xy=(x[-1], 2.0), xytext=(x[-1], 2.4), arrowprops=dict(arrowstyle="-|>", color=ROT))
    ax.set_title(f"Fall {fall}", fontsize=8)


def _querschnitt(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    umriss = p["umriss"]
    if umriss:
        aussen = umriss[0]
        ax.add_patch(Polygon(aussen, closed=True, facecolor=BLAU, alpha=0.35, edgecolor=BLAU, lw=2))
        for innen in umriss[1:]:
            ax.add_patch(Polygon(innen, closed=True, facecolor="white", edgecolor=BLAU, lw=2))
        xs = [pt[0] for poly in umriss for pt in poly]
        ys = [pt[1] for poly in umriss for pt in poly]
        r = max(max(map(abs, xs)), max(map(abs, ys))) * 1.25
        ax.set_xlim(-r, r)
        ax.set_ylim(-r, r)
        ax.axhline(0, color=ROT, lw=0.8, ls="-.")
        ax.axvline(0, color=ROT, lw=0.8, ls="-.")
        ax.text(r * 0.92, r * 0.03, "y", color=ROT)
        ax.text(r * 0.03, r * 0.9, "z", color=ROT)
    ax.set_aspect("equal")
    ax.set_title(p.get("titel", ""), fontsize=9)
    ax.tick_params(labelsize=7)


def _stab(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    l = p["l"]
    ax.add_patch(Rectangle((0, -0.2), l, 0.4, facecolor=BLAU, alpha=0.4, edgecolor=BLAU))
    ax.add_patch(Rectangle((-0.04 * l, -0.6), 0.04 * l, 1.2, color=GRAU))
    zug = p["F"] >= 0
    start, ende = (l, l * 1.2) if zug else (l * 1.2, l)
    ax.annotate("", xy=(ende, 0), xytext=(start, 0), arrowprops=dict(arrowstyle="-|>", color=ROT, lw=2))
    ax.text(l * 1.1, 0.3, f"F = {abs(p['F']):.4g} N ({'Zug' if zug else 'Druck'})", ha="center", fontsize=9)
    ax.text(l / 2, -0.5, f"l = {l:.4g} mm,  Δl = {p['dl']:.3g} mm", ha="center", fontsize=9)
    ax.set_xlim(-0.1 * l, 1.3 * l)
    ax.set_ylim(-1, 1)
    ax.axis("off")


def _pressung(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    farben = [ROT if p["p"] > p["p_zul"] else GRUEN, GRAU]
    ax.barh(["p vorhanden", "p zulässig"], [p["p"], p["p_zul"]], color=farben)
    ax.set_xlabel("N/mm²")
    ax.set_title("Flächenpressung", fontsize=10)
    ax.grid(alpha=0.3, axis="x")


def _mohr(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    m, R = p["m"], p["R"]
    ax.add_patch(Circle((m, 0), R, fill=False, color=BLAU, lw=2))
    ax.plot([p["sx"], p["sy"]], [p["tau"], -p["tau"]], "o-", color=ROT)
    ax.plot([m - R, m + R], [0, 0], "s", color=GRUEN)
    ax.text(m + R, 0, "  σ1", va="bottom", color=GRUEN)
    ax.text(m - R, 0, "σ2  ", va="bottom", ha="right", color=GRUEN)
    ax.axhline(0, color="black", lw=0.8)
    ax.axvline(0, color="black", lw=0.8)
    lim = abs(m) + R + 1
    ax.set_xlim(min(-1, m - R) - 0.1 * lim, max(1, m + R) + 0.1 * lim)
    ax.set_ylim(-R * 1.3 - 1, R * 1.3 + 1)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("σ in N/mm²")
    ax.set_ylabel("τ in N/mm²")
    ax.set_title("Mohrscher Spannungskreis", fontsize=10)
    ax.grid(alpha=0.3)


def _balken(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    namen = list(p["werte"].keys())
    werte = list(p["werte"].values())
    g = p.get("grenze")
    farben = []
    for n, v in zip(namen, werte):
        if g is not None and ("zul" in n or "grenz" in n):
            farben.append(GRAU)
        elif g is not None and v > g:
            farben.append(ROT)
        else:
            farben.append(BLAU)
    ax.bar(namen, werte, color=farben)
    if g is not None:
        ax.axhline(g, color=GRUEN, ls="--", lw=1.2)
    for i, v in enumerate(werte):
        ax.text(i, v, f"{v:.4g}", ha="center", va="bottom", fontsize=8)
    ax.set_ylabel(p.get("einheit", ""))
    ax.set_title(p.get("titel", ""), fontsize=10)
    ax.grid(alpha=0.3, axis="y")


def _torsion(p, fig):
    ax = fig.add_subplot(1, 2, 1)
    D, d = p["D"], p["d"] or 0
    ax.add_patch(Circle((0, 0), D / 2, facecolor=BLAU, alpha=0.35, edgecolor=BLAU, lw=2))
    if d:
        ax.add_patch(Circle((0, 0), d / 2, facecolor="white", edgecolor=BLAU, lw=2))
    ax.add_patch(FancyArrowPatch((D * 0.35, -D * 0.35), (D * 0.35, D * 0.35),
                                 connectionstyle="arc3,rad=0.6", arrowstyle="-|>", mutation_scale=15,
                                 color=ROT, lw=2))
    ax.text(D * 0.62, 0, "Mt", color=ROT)
    ax.set_xlim(-D * 0.8, D * 0.8)
    ax.set_ylim(-D * 0.8, D * 0.8)
    ax.set_aspect("equal")
    ax.set_title("Querschnitt", fontsize=9)
    ax.tick_params(labelsize=7)
    ax2 = fig.add_subplot(1, 2, 2)
    r = [D / 2 * k / 50 for k in range(51)]
    t = [p["tau"] * x / (D / 2) if x >= d / 2 else 0 for x in r]
    ax2.plot(r, t, color=ROT, lw=2)
    ax2.fill_between(r, t, color=ROT, alpha=0.2)
    ax2.set_xlabel("Radius r in mm")
    ax2.set_ylabel("τ in N/mm²")
    ax2.set_title("Schubspannungsverteilung", fontsize=9)
    ax2.grid(alpha=0.3)


def _passfeder(p, fig):
    ax = fig.add_subplot(1, 1, 1)
    d, b, h, t1 = p["d"], p["b"], p["h"], p["t1"]
    R = d / 2
    ax.add_patch(Circle((0, 0), R * 1.6, facecolor="#e2e8f0", edgecolor=GRAU, lw=1.5))  # Nabe
    ax.add_patch(Circle((0, 0), R, facecolor=BLAU, alpha=0.4, edgecolor=BLAU, lw=2))   # Welle
    ax.add_patch(Rectangle((-b / 2, R - t1), b, h, facecolor=ORANGE, edgecolor="black", lw=1.2))
    ax.text(0, R - t1 + h + R * 0.1, f"Passfeder {b:g}×{h:g}", ha="center", fontsize=9)
    ax.text(0, 0, f"Ø{d:g}", ha="center", va="center", fontsize=9)
    lim = R * 1.8
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Wellen-Naben-Verbindung", fontsize=10)


def _zahnkontur(z, d, mn, mx, phase):
    """Vereinfachte Zahnkontur (Trapezzähne) als Punktliste."""
    rf, ra = d / 2 - 1.25 * mn, d / 2 + mn
    tau = 2 * math.pi / z
    pts = []
    for k in range(z):
        c = phase + k * tau
        for r, w in ((rf, -0.5), (rf, -0.32), (ra, -0.14), (ra, 0.14), (rf, 0.32)):
            pts.append((mx + r * math.cos(c + w * tau), r * math.sin(c + w * tau)))
    return pts


def _zahnrad(p, fig):
    ax = fig.add_subplot(1, 2, 1)
    d1, d2, a, mn = p["d1"], p["d2"], p["a"], p["mn"]
    z1, z2 = p["z1"], p["z2"]
    ax.add_patch(Polygon(_zahnkontur(z1, d1, mn, 0, 0), closed=True, facecolor=BLAU, alpha=0.45,
                         edgecolor=BLAU, lw=1))
    ax.add_patch(Polygon(_zahnkontur(z2, d2, mn, a, math.pi + math.pi / z2), closed=True,
                         facecolor=ORANGE, alpha=0.45, edgecolor="#d97706", lw=1))
    for mx, d in ((0, d1), (a, d2)):
        ax.add_patch(Circle((mx, 0), d / 2, fill=False, color=GRAU, ls="--", lw=0.8))
        ax.plot([mx], [0], "+", color="black")
    ax.annotate("", xy=(a, -d2 / 2 - 2 * mn), xytext=(0, -d2 / 2 - 2 * mn),
                arrowprops=dict(arrowstyle="<->", color=GRAU))
    ax.text(a / 2, -d2 / 2 - 2.5 * mn, f"a = {a:.4g} mm", ha="center", va="top", fontsize=8)
    ax.text(0, 0, f"  z1={z1}", fontsize=8, va="bottom")
    ax.text(a, 0, f"  z2={z2}", fontsize=8, va="bottom")
    ax.set_xlim(-d1 / 2 - 2 * mn, a + d2 / 2 + 2 * mn)
    ax.set_ylim(-d2 / 2 - 5 * mn, d2 / 2 + 2 * mn)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Radpaar (Teilkreise gestrichelt)", fontsize=9)

    ax2 = fig.add_subplot(1, 2, 2)
    namen = list(p["sicherheiten"].keys())
    werte = [min(v, 10) for v in p["sicherheiten"].values()]
    erf = [p["erf"][n] for n in namen]
    farben = [GRUEN if v >= e else ROT for v, e in zip(werte, erf)]
    ax2.bar(namen, werte, color=farben)
    for i, (v, e) in enumerate(zip(werte, erf)):
        ax2.plot([i - 0.4, i + 0.4], [e, e], color="black", ls="--", lw=1.2)
        ax2.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    ax2.set_ylabel("Sicherheit")
    ax2.set_title("Sicherheiten (-- = erforderlich)", fontsize=9)
    ax2.grid(alpha=0.3, axis="y")
    ax2.tick_params(labelsize=8)


def _zylinder(p, fig):
    """Schnittskizze des Zylinders und benötigte Anzahl je Baugröße."""
    ax = fig.add_subplot(1, 2, 1)
    D, d, hub = p["D"], p["d"], p["hub"]
    L = max(hub, 2 * D)          # Darstellungslänge des Rohrs
    k = L * 0.12                 # Kolbenbreite
    w = D * 0.12                 # Wandstärke (Skizze)
    pos = 0.7 * (L - k) if p["aus"] else 0.15 * (L - k)
    farbe_druck = "#fde68a" if not p["hydraulik"] else "#fdba74"
    # Rohr
    ax.add_patch(Rectangle((0, -D / 2 - w), L, w, color="#94a3b8"))
    ax.add_patch(Rectangle((0, D / 2), L, w, color="#94a3b8"))
    ax.add_patch(Rectangle((-w, -D / 2 - w), w, D + 2 * w, color="#64748b"))
    ax.add_patch(Rectangle((L, -D / 2 - w), w, D + 2 * w, color="#64748b"))
    # Druckraum
    if p["aus"]:
        ax.add_patch(Rectangle((0, -D / 2), pos, D, color=farbe_druck))
    else:
        ax.add_patch(Rectangle((pos + k, -D / 2), L - pos - k, D, color=farbe_druck))
    # Kolben + Stange
    ax.add_patch(Rectangle((pos, -D / 2), k, D, color=BLAU))
    ax.add_patch(Rectangle((pos + k, -d / 2), L + w + 0.5 * hub - pos - k + 0.3 * L, d, color="#cbd5e1",
                           ec="#64748b", lw=0.8))
    spitze = L + w + 0.5 * hub + 0.3 * L
    richtung = 1 if p["aus"] else -1
    ax.annotate("", xy=(spitze + richtung * 0.25 * L + (0 if p["aus"] else 0.25 * L), 0),
                xytext=(spitze + (0 if p["aus"] else 0.25 * L), 0),
                arrowprops=dict(arrowstyle="-|>", color=ROT, lw=2.5))
    F = p["F_aus"] if p["aus"] else p["F_ein"]
    ax.text(spitze + 0.12 * L, D * 0.35, f"F = {F:,.0f} N".replace(",", "."), color=ROT, ha="center", fontsize=8)
    ax.text(L / 2, -D / 2 - w - D * 0.25, f"Ø{D:g} / Ø{d:g}, Hub {hub:g} mm, {p['p']:g} bar",
            ha="center", va="top", fontsize=8)
    ax.set_xlim(-0.1 * L, spitze + 0.45 * L)
    ax.set_ylim(-D * 1.1, D * 0.9)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{'Hydraulik' if p['hydraulik'] else 'Pneumatik'}zylinder – {p['n']} Stück", fontsize=9)

    ax2 = fig.add_subplot(1, 2, 2)
    gr = p["groessen"]
    namen = [str(g["D"]) for g in gr]
    werte = [g["n"] for g in gr]
    farben = [BLAU if g["D"] == D else "#cbd5e1" for g in gr]
    ax2.bar(namen, werte, color=farben)
    ax2.set_yscale("log")
    from matplotlib.ticker import FuncFormatter
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    for i, v in enumerate(werte):
        if v <= 20:
            ax2.text(i, v, str(v), ha="center", va="bottom", fontsize=7)
    ax2.set_xlabel("Kolben-Ø in mm")
    ax2.set_ylabel("benötigte Anzahl")
    ax2.set_title(f"Anzahl je Baugröße für {p['F_erf']:,.0f} N".replace(",", "."), fontsize=9)
    ax2.tick_params(axis="x", labelsize=7, rotation=60)
    ax2.grid(alpha=0.6, axis="y")


# ---------------------------------------------------------------------------
# Geometrie-Skizzen und Auflagerkräfte
# ---------------------------------------------------------------------------

def _ton_farbe(ton):
    """Helligkeit 0 … 1 → Blauton (dunkel → hell)."""
    a, b = (29, 78, 216), (219, 234, 254)
    return tuple((a[k] + (b[k] - a[k]) * max(0.0, min(1.0, ton))) / 255 for k in range(3))


def _mass_zeichnen(ax, m, skala):
    (x1, y1), (x2, y2) = m["von"], m["bis"]
    lg = math.hypot(x2 - x1, y2 - y1) or 1
    nx, ny = -(y2 - y1) / lg, (x2 - x1) / lg
    a = m["abstand"]
    p1, p2 = (x1 + nx * a, y1 + ny * a), (x2 + nx * a, y2 + ny * a)
    if abs(a) > 1e-9:
        ue = math.copysign(skala * 0.02, a)
        for (x, y), (px, py) in (((x1, y1), p1), ((x2, y2), p2)):
            ax.plot([x, px + nx * ue], [y, py + ny * ue], color=GRAU, lw=0.6)
    ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="<|-|>", color=FARBEN["text"], lw=0.9,
                                                       shrinkA=0, shrinkB=0, mutation_scale=8))
    s = 1 if a >= 0 else -1
    if abs(a) < 1e-9:
        s = 1
    ax.text((p1[0] + p2[0]) / 2 + nx * skala * 0.035 * s, (p1[1] + p2[1]) / 2 + ny * skala * 0.035 * s, m["text"],
            ha="center", va="center", fontsize=8, color=FARBEN["text"],
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def _skizze(p, fig):
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    ax = fig.add_subplot(1, 1, 1)
    alle = [pt for f in p["flaechen"] for pf in f["pfade"] for pt in pf] + [pt for l in p["linien"] for pt in l]
    alle += [pt for m in p["masse"] for pt in (m["von"], m["bis"])]
    xs, ys = [q[0] for q in alle], [q[1] for q in alle]
    skala = max(max(xs) - min(xs), max(ys) - min(ys)) or 1
    for f in p["flaechen"]:
        verts, codes = [], []
        for pf in f["pfade"]:
            verts += list(pf) + [pf[0]]
            codes += [Path.MOVETO] + [Path.LINETO] * (len(pf) - 1) + [Path.CLOSEPOLY]
        farbe = _ton_farbe(f["ton"])
        ax.add_patch(PathPatch(Path(verts, codes), facecolor=farbe, edgecolor=BLAU if f.get("rand") else farbe,
                               lw=1.8 if f.get("rand") else 0.3, alpha=0.55 if f.get("rand") else 1.0))
    for l in p["hilfs"]:
        ax.plot([q[0] for q in l], [q[1] for q in l], color=ROT, lw=0.7, ls="-.")
    for l in p["verdeckt"]:
        ax.plot([q[0] for q in l], [q[1] for q in l], color=GRAU, lw=0.8, ls=(0, (4, 3)))
    for l in p["linien"]:
        ax.plot([q[0] for q in l], [q[1] for q in l], color=FARBEN["akzent_dunkel"], lw=1.6)
    for m in p["masse"]:
        _mass_zeichnen(ax, m, skala)
    for pt in p["punkte"]:
        ax.text(pt["p"][0], pt["p"][1], " " + pt["text"], fontsize=8, color=FARBEN["text"], va="bottom")
    ax.set_xlim(min(xs) - skala * 0.12, max(xs) + skala * 0.12)
    ax.set_ylim(min(ys) - skala * 0.12, max(ys) + skala * 0.12)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(p.get("titel", ""), fontsize=9)


def _auflager(p, fig):
    a, b, R, E = p["a"], p["b"], p["R"], p["einheit"]
    ax = fig.add_subplot(1, 2, 1)
    xs = [0, a] + [l["x"] for l in p["lasten"]]
    ys = [0, b] + [l["y"] for l in p["lasten"]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    rand = max(x1 - x0, y1 - y0) * 0.08
    ax.add_patch(Rectangle((x0 - rand, y0 - rand), x1 - x0 + 2 * rand, y1 - y0 + 2 * rand,
                           facecolor="#f1f5f9", edgecolor="#cbd5e1", lw=1))
    ax.add_patch(Rectangle((0, 0), a, b, facecolor="none", edgecolor=GRAU, lw=0.8, ls="--"))
    rmax = max(abs(v) for v in R) or 1
    for (x, y), n, v in zip([(0, 0), (a, 0), (a, b), (0, b)], "ABCD", R):
        farbe = ROT if v < -1e-9 else (GRAU if n == p.get("abgehoben") else GRUEN)
        ax.add_patch(Circle((x, y), max(a, b) * (0.02 + 0.05 * abs(v) / rmax), color=farbe, alpha=0.8))
        ax.text(x, y - max(a, b) * 0.1 if y == 0 else y + max(a, b) * 0.1, f"{n}: {v:.4g} {E}".replace(".", ","),
                ha="center", va="center", fontsize=8, fontweight="bold")
    for l in p["lasten"]:
        ax.plot(l["x"], l["y"], marker="v", color=ORANGE, ms=9)
        name = l["name"].replace("Last ", "L") if len(p["lasten"]) > 6 else l["name"]
        ax.text(l["x"], l["y"] + max(a, b) * 0.035, name, ha="center", fontsize=7)
    ax.plot(p["xs"], p["ys"], marker="x", color=FARBEN["text"], ms=9, mew=2)
    ax.set_aspect("equal")
    ax.set_xlim(x0 - 3 * rand, x1 + 3 * rand)
    ax.set_ylim(y0 - 3 * rand, y1 + 3 * rand)
    ax.set_xlabel("x in mm")
    ax.set_ylabel("y in mm")
    ax.set_title("Draufsicht (× = Resultierende)", fontsize=9)
    ax2 = fig.add_subplot(1, 2, 2)
    farben = [ROT if v < 0 else GRUEN for v in R]
    ax2.bar(list("ABCD"), R, color=farben)
    ax2.axhline(0, color=GRAU, lw=0.8)
    for i, v in enumerate(R):
        ax2.text(i, v, f"{v:.4g}".replace(".", ","), ha="center", va="bottom" if v >= 0 else "top", fontsize=8)
    ax2.set_ylabel(f"Auflagerkraft in {E}")
    ax2.set_title("Auflagerkräfte", fontsize=9)
    ax2.grid(alpha=0.6, axis="y")


PALETTE = ["#2563eb", "#f59e0b", "#16a34a", "#dc2626", "#64748b", "#7c3aed"]


def _verlauf(p, fig):
    felder = p["felder"]
    axes = fig.subplots(len(felder), 1, sharex=True, squeeze=False)[:, 0]
    for ax, f in zip(axes, felder):
        for i, k in enumerate(f["kurven"]):
            farbe = PALETTE[(k.get("farbe") if k.get("farbe") is not None else i) % len(PALETTE)]
            xs = [x for x, y in zip(k["x"], k["y"]) if y is not None]
            ys = [y for y in k["y"] if y is not None]
            ax.plot(xs, ys, color=farbe, lw=1.8, ls="--" if k.get("gestrichelt") else "-", label=k["name"])
            if f.get("fuellen") and i == 0:
                ax.fill_between(xs, ys, 0, color=farbe, alpha=0.12)
        if f.get("grenze") is not None:
            ax.axhline(f["grenze"], color=ROT, ls="--", lw=1)
        if f.get("log"):
            ax.set_yscale("log")
        for mk in p.get("marken", []):
            ax.axvline(mk["x"], color=GRAU, ls=":", lw=0.8)
        for pt in [q for q in p.get("punkte", []) if q.get("feld", 0) == felder.index(f)]:
            ax.plot(pt["x"], pt["y"], "o", color=ROT)
            if pt.get("text"):
                ax.annotate(pt["text"], (pt["x"], pt["y"]), textcoords="offset points", xytext=(6, 6), fontsize=7, color=ROT)
        ax.set_title(f.get("titel", ""), fontsize=9, loc="left")
        ax.set_ylabel(f.get("einheit", ""))
        ax.grid(alpha=0.6)
        if len(f["kurven"]) > 1:
            ax.legend(fontsize=7)
    axes[-1].set_xlabel(p.get("xlabel", ""))
    if p.get("titel"):
        fig.suptitle(p["titel"], fontsize=10, fontweight="bold")


def _vz(x):
    return ("+" if x > 0 else "") + fmt(x)


def _toleranz(p, fig):
    """Toleranzfelder von Bohrung und Welle relativ zur Nulllinie (Abmaße in µm)."""
    ax = fig.add_subplot(1, 1, 1)
    b, w = p["bohrung"], p["welle"]
    werte = [b["oben"], b["unten"], w["oben"], w["unten"], 0]
    lo, hi = min(werte), max(werte)
    rand = (hi - lo) * 0.18 or 5
    ax.set_ylim(lo - rand, hi + rand)
    ax.set_xlim(0, 10)
    ax.axhline(0, color=FARBEN["text"], lw=1, ls=(0, (5, 4)))
    ax.text(0.1, 0, " Nulllinie", va="bottom", fontsize=8, color=GRAU)
    for x0, t, farbe, hell in ((1.5, b, BLAU, "#bfdbfe"), (4.2, w, "#ea580c", "#fed7aa")):
        ax.add_patch(Rectangle((x0, t["unten"]), 2.0, t["oben"] - t["unten"], facecolor=hell, edgecolor=farbe, lw=1.6))
        ax.text(x0 + 2.08, t["oben"], _vz(t["oben"]), va="center", fontsize=8.5, color=FARBEN["text"])
        ax.text(x0 + 2.08, t["unten"], _vz(t["unten"]), va="center", fontsize=8.5, color=FARBEN["text"])
        ax.text(x0 + 1.0, (t["oben"] + t["unten"]) / 2, t["name"], ha="center", va="center", fontsize=10,
                fontweight="bold", color=farbe)
    # Höchst- und Mindestspiel als Maßpfeile
    for x, y1, y2, pos, neg in ((7.6, w["unten"], b["oben"], "Höchstspiel", "Mindestübermaß"),
                                (8.9, w["oben"], b["unten"], "Mindestspiel", "Höchstübermaß")):
        ax.annotate("", xy=(x, y2), xytext=(x, y1), arrowprops=dict(arrowstyle="<|-|>", color=FARBEN["text"], lw=0.9,
                                                                    shrinkA=0, shrinkB=0))
        for y in (y1, y2):
            ax.plot([x - 0.25, x + 0.25], [y, y], color=GRAU, lw=0.8)
        wert = y2 - y1
        ax.text(x + 0.12, (y1 + y2) / 2, f"{pos if wert >= 0 else neg}\n{fmt(abs(wert))} µm", fontsize=7.5,
                va="center", color=FARBEN["text"])
    ax.set_ylabel("Abmaß in µm")
    ax.set_xticks([])
    ax.set_title(f"{p['titel']} – {p['art']}", fontsize=10, loc="left")


def _biegebalken(p, fig):
    """Systemskizze mit Biegelinie sowie Querkraft-, Momenten- und Durchbiegungsverlauf."""
    Lg, xs = p["Lg"], p["x"]
    axs = [fig.add_subplot(4, 1, i + 1) for i in range(4)]
    for ax in axs[1:]:
        ax.sharex(axs[0])
    ax = axs[0]
    ax.set_title(p["titel"], fontsize=9.5, loc="left")
    wmax = max(abs(v) for v in p["w"]) or 1
    ax.plot([0, Lg], [0, 0], color=FARBEN["text"], lw=3.5, solid_capstyle="round")
    ax.plot(xs, [-v / wmax * 0.35 for v in p["w"]], color=BLAU, lw=1.6)
    for x, art, name in p["lager"]:
        if art == "einspannung":
            d = 1 if x > Lg / 2 else -1
            ax.add_patch(Rectangle((x if d > 0 else x - 0.025 * Lg, -0.45), 0.025 * Lg, 0.9, facecolor="#cbd5e1",
                                   edgecolor=GRAU, hatch="///"))
        else:
            ax.add_patch(Polygon([[x, -0.03], [x - 0.018 * Lg, -0.3], [x + 0.018 * Lg, -0.3]], facecolor="white",
                                 edgecolor=FARBEN["text"], lw=1.3))
        ax.text(x, -0.55, name, ha="center", va="top", fontsize=8, fontweight="bold")
    qs = [l for l in p["lasten"] if l["art"] == "q"]
    qmax = max([max(abs(l["q1"]), abs(l["q2"])) for l in qs] + [1e-12])
    for l in p["lasten"]:
        if l["art"] == "F":
            ab = l["wert"] >= 0
            ax.annotate("", xy=(l["x"], 0.04 if ab else -0.04), xytext=(l["x"], 0.75 if ab else -0.75),
                        arrowprops=dict(arrowstyle="-|>", color=ROT, lw=1.8))
            ax.text(l["x"], 0.8 if ab else -0.95, f"{l['name']} = {fmt(abs(l['wert']))} N", color=ROT, ha="center",
                    fontsize=7.5)
        elif l["art"] == "M":
            ax.text(l["x"], 0.25, "↻" if l["wert"] >= 0 else "↺", color=ROT, ha="center", fontsize=16)
            ax.text(l["x"], 0.75, f"{l['name']} = {fmt(abs(l['wert']) / 1000)} Nm", color=ROT, ha="center", fontsize=7.5)
        elif l["art"] == "q":
            eg = l["name"] == "q_eg"
            h1 = 0.12 if eg else 0.15 + 0.45 * abs(l["q1"]) / qmax
            h2 = 0.12 if eg else 0.15 + 0.45 * abs(l["q2"]) / qmax
            ax.add_patch(Polygon([[l["x"], 0.05], [l["x"], 0.05 + h1], [l["x2"], 0.05 + h2], [l["x2"], 0.05]],
                                 facecolor="#e2e8f0" if eg else "#fed7aa", edgecolor=GRAU if eg else ORANGE, lw=0.8,
                                 alpha=0.8))
    ax.set_ylim(-1.1, 1.1)
    ax.axis("off")
    for ax, key, titel, farbe, unten in ((axs[1], "Q", "Querkraft Q [N]", BLAU, False),
                                          (axs[2], "M", "Biegemoment M [Nm]", ORANGE, True),
                                          (axs[3], "w", "Durchbiegung w [mm]", GRUEN, True)):
        ys = p[key]
        ax.fill_between(xs, ys, 0, color=farbe, alpha=0.18, lw=0)
        ax.plot(xs, ys, color=farbe, lw=1.5)
        ax.axhline(0, color=FARBEN["text"], lw=0.8)
        if unten:
            ax.invert_yaxis()
        ax.set_ylabel(titel, fontsize=8)
        ax.tick_params(labelsize=7.5)
        ax.grid(alpha=0.25)
        i_max = max(range(len(ys)), key=lambda i: ys[i])
        i_min = min(range(len(ys)), key=lambda i: ys[i])
        for i in {i_max, i_min}:
            if abs(ys[i]) > 1e-9:
                ax.annotate(fmt(ys[i]), (xs[i], ys[i]), fontsize=7.5, ha="center",
                            xytext=(0, 6 if (ys[i] > 0) != unten else -11), textcoords="offset points")
        for x, _, _ in p["lager"]:
            ax.axvline(x, color=GRAU, lw=0.6, ls=":")
    axs[3].set_xlabel("x in mm", fontsize=8)
    fig.set_size_inches(fig.get_size_inches()[0], max(fig.get_size_inches()[1], fig.get_size_inches()[0] * 0.95))
