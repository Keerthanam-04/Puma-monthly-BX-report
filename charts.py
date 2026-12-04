"""Matplotlib charts in the report's navy theme. Every function returns PNG bytes (300 DPI)."""
import io
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from . import config as C

warnings.filterwarnings("ignore", category=UserWarning)
_have = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Calibri", "Carlito", "Lato", "DejaVu Sans") if f in _have), "DejaVu Sans")
plt.rcParams["font.family"] = FONT

PANEL = "#" + C.CARD
GRID = "#" + C.BORDER
TXT = "#" + C.TXT
SLATE, RED, GOLD, GREEN = "#" + C.SLATE, "#" + C.RED, "#" + C.GOLD, "#" + C.GREEN


def _fig(w, h):
    fig, ax = plt.subplots(figsize=(w, h), facecolor=PANEL)
    ax.set_facecolor(PANEL)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TXT, labelsize=7, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, alpha=0.7)
    ax.set_axisbelow(True)
    return fig, ax


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, facecolor=PANEL, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    return buf.getvalue()


def _short(label):
    return label.replace(" ", "\n")


def _legend(ax, handles_labels=None, ncol=2):
    leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=ncol, frameon=False, fontsize=7.5)
    for t in leg.get_texts():
        t.set_color(TXT)


def bars(values, title, fmt="{:,.0f}", color=RED, size=(4.5, 2.35), ylim=None, ylabel=None):
    """Single series by channel. values: {label: number or None}"""
    labels = list(values)
    fig, ax = _fig(*size)
    xs = range(len(labels))
    vals = [values[l] or 0 for l in labels]
    b = ax.bar(xs, vals, color=color, width=0.62)
    for r, l in zip(b, labels):
        if values[l] is not None:
            ax.annotate(fmt.format(values[l]), (r.get_x() + r.get_width() / 2, r.get_height()),
                        ha="center", va="bottom", fontsize=6.5, color="white", xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(list(xs)); ax.set_xticklabels([_short(l) for l in labels])
    if ylim: ax.set_ylim(*ylim)
    if ylabel: ax.set_ylabel(ylabel, color=TXT, fontsize=7)
    ax.set_title(title, color="white", fontsize=9, fontweight="bold", pad=6)
    return _png(fig)


def grouped(cur, prev, cur_label, prev_label, title, fmt="{:.1f}", size=(4.5, 3.3), ylim=None, suffix=""):
    """Prev vs current by channel. prev may be {} / missing values -> only current is drawn."""
    labels = list(cur)
    has_prev = any(prev.get(l) is not None for l in labels)
    fig, ax = _fig(*size)
    n = len(labels); w = 0.38 if has_prev else 0.6
    for i, l in enumerate(labels):
        if has_prev:
            pv = prev.get(l)
            if pv is not None:
                ax.bar(i - w / 2, pv, w, color=SLATE)
                ax.annotate(fmt.format(pv) + suffix, (i - w / 2, pv), ha="center", va="bottom", fontsize=5.8,
                            color=TXT, xytext=(0, 2), textcoords="offset points")
        cv = cur.get(l)
        if cv is not None:
            x = i + (w / 2 if has_prev else 0)
            ax.bar(x, cv, w, color=RED)
            ax.annotate(fmt.format(cv) + suffix, (x, cv), ha="center", va="bottom", fontsize=5.8,
                        color="white", xytext=(0, 2), textcoords="offset points")
        elif cur.get(l) is None:
            ax.annotate("n/a", (i, 0), ha="center", va="bottom", fontsize=6, color=TXT, xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(range(n)); ax.set_xticklabels([_short(l) for l in labels])
    if ylim: ax.set_ylim(*ylim)
    else: ax.set_ylim(0, max([v for v in list(cur.values()) + list(prev.values()) if v is not None] + [1]) * 1.18)
    from matplotlib.patches import Patch
    hl = ([Patch(color=SLATE), Patch(color=RED)], [prev_label, cur_label]) if has_prev else ([Patch(color=RED)], [cur_label])
    ax.legend(*hl, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=7.5, labelcolor=TXT)
    ax.set_title(title, color="white", fontsize=9, fontweight="bold", pad=22)
    return _png(fig)


def donut(counts, title, total_label=None, size=(4.3, 3.9), legend=True):
    labels = [k for k, v in counts.items() if v > 0]
    vals = [counts[k] for k in labels]
    fig, ax = plt.subplots(figsize=size, facecolor=PANEL)
    colors = [("#" + c) for c in C.PIE_COLORS][:len(vals)]
    ax.pie(vals, colors=colors, startangle=90, counterclock=False,
           wedgeprops=dict(width=0.38, edgecolor=PANEL, linewidth=1.2))
    tot = sum(vals)
    ax.text(0, 0.06, f"{tot:,}", ha="center", va="center", color="white", fontsize=15, fontweight="bold")
    ax.text(0, -0.16, total_label or "tagged chats", ha="center", va="center", color=TXT, fontsize=7)
    ax.set_title(title, color="white", fontsize=9, fontweight="bold", pad=4)
    if legend:
        lab = [f"{k} — {v:,} ({v / tot * 100:.1f}%)" for k, v in zip(labels, vals)]
        leg = ax.legend(ax.patches, lab, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=1, frameon=False,
                        fontsize=7, labelcolor=TXT, handlelength=1, handleheight=0.8)
    return _png(fig)


def sentiment_donuts(prev, cur, prev_label, cur_label, size=(5.6, 3.1)):
    """Two donuts (prev, cur): positive/negative/neutral shares."""
    fig, axes = plt.subplots(1, 2, figsize=size, facecolor=PANEL)
    cols = [SLATE, GREEN, RED]
    for ax, data, lab in zip(axes, (prev, cur), (prev_label, cur_label)):
        ax.set_facecolor(PANEL)
        if not data or not data.get("total"):
            ax.axis("off"); ax.text(0.5, 0.5, f"{lab}\nn/a", ha="center", va="center", color=TXT, transform=ax.transAxes)
            continue
        vals = [data["neutral"], data["positive"], data["negative"]]
        ax.pie(vals, colors=cols, startangle=90, counterclock=False,
               wedgeprops=dict(width=0.36, edgecolor=PANEL, linewidth=1))
        ax.text(0, 0.05, f"{data['positive'] / data['total'] * 100:.1f}%", ha="center", va="center",
                color="white", fontsize=14, fontweight="bold")
        ax.text(0, -0.2, "positive", ha="center", va="center", color=TXT, fontsize=7)
        ax.set_title(lab, color="white", fontsize=9, fontweight="bold")
    from matplotlib.patches import Patch
    fig.legend([Patch(color=c) for c in cols], ["Neutral", "Positive", "Negative"], loc="lower center", ncol=3,
               frameon=False, fontsize=7.5, labelcolor=TXT)
    return _png(fig)


def drivers_bars(rows, prev_label, cur_label, size=(5.0, 3.3)):
    """rows: [(issue, prev_neg or None, cur_neg)] horizontal grouped bars."""
    fig, ax = _fig(*size)
    ax.yaxis.grid(False); ax.xaxis.grid(True, color=GRID, linewidth=0.5, alpha=0.7)
    ys = list(range(len(rows)))[::-1]
    has_prev = any(r[1] is not None for r in rows)
    h = 0.36 if has_prev else 0.55
    for y, (issue, pv, cv) in zip(ys, rows):
        if has_prev and pv is not None:
            ax.barh(y + h / 2, pv, h, color=SLATE); ax.text(pv, y + h / 2, f" {pv}", va="center", fontsize=6.5, color=TXT)
        ax.barh(y - (h / 2 if has_prev else 0), cv, h, color=RED)
        ax.text(cv, y - (h / 2 if has_prev else 0), f" {cv}", va="center", fontsize=6.5, color="white")
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows])
    ax.spines["bottom"].set_visible(False)
    from matplotlib.patches import Patch
    hl = ([Patch(color=SLATE), Patch(color=RED)], [prev_label, cur_label]) if has_prev else ([Patch(color=RED)], [cur_label])
    ax.legend(*hl, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=7.5, labelcolor=TXT)
    ax.set_xlim(0, max([r[2] for r in rows] + [r[1] or 0 for r in rows] + [1]) * 1.2)
    return _png(fig)


def top_enquiry(data, size=(9.2, 2.1)):
    """data: {channel: (type, count, total)}; one bar per channel with its #1 enquiry label."""
    labels = list(data)
    fig, ax = _fig(*size)
    vals = [data[l][1] for l in labels]
    b = ax.bar(range(len(labels)), vals, color=RED, width=0.5)
    for r, l in zip(b, labels):
        t, c, tot = data[l]
        share = f" ({c / tot * 100:.0f}%)" if tot else ""
        ax.annotate(f"{t}\n{c:,}{share}", (r.get_x() + r.get_width() / 2, r.get_height()), ha="center", va="bottom",
                    fontsize=6.3, color="white", xytext=(0, 2), textcoords="offset points")
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels)
    ax.set_ylim(0, max(vals + [1]) * 1.3)
    return _png(fig)
