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
