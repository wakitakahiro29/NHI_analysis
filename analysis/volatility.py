"""pre-tax profitのボラティリティの分析。run：python analysis/volatility.py
measure：p_t = a + b t + u_t、ボラティリティ = sqrt(sum u_t^2 / (T-2)) / average(p)
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
with open(HERE / "pretax_history.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
YEARS = [k for k in rows[0] if "/" in k]
D = {r["item"]: np.array([float(r[y]) for y in YEARS]) / 1000 for r in rows}  # JPY bn
BASE = 8  # 17/3〜24/3。直近2年のprofit growthはlinear trendに乗らないので除く

have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next((f for f in ("Noto Sans CJK JP", "Hiragino Sans", "Yu Gothic") if f in have), "sans-serif")
INK, GRAY, BLUE, RED = "#26313d", "#7A8794", "#2F6FB3", "#C4552D"


def detrend(p):
    t = np.arange(len(p))
    b, a = np.polyfit(t, p, 1)
    u = p - (a + b * t)
    return a + b * t, u, np.sqrt((u ** 2).sum() / (len(p) - 2)) / p.mean()


def style(ax, title, ticks):
    ax.set_title(title, loc="left", fontsize=14, weight="bold", color=INK, pad=12)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.axhline(0, color=INK, lw=1)
    ax.set_xticks(range(len(ticks)), ticks, fontsize=11)
    ax.tick_params(axis="x", length=0)


def bars(ax, v, dx, w, color, gap, fmt="{:+.0f}", label=None):
    x = np.arange(len(v)) + dx
    ax.bar(x, v, w, color=color, label=label)
    for i, y in zip(x, v):
        s = fmt.format(y)
        s = "0" if float(s) == 0 else s.replace("-", "−")
        ax.text(i, y + (gap if y >= 0 else -gap), s, ha="center", va="bottom" if y >= 0 else "top", fontsize=10.5, color=color, weight="bold")


def panels():
    fig, ax = plt.subplots(2, 1, figsize=(9.5, 11), layout="constrained")
    fig.get_layout_engine().set(hspace=0.08, h_pad=0.15)
    return fig, ax


def save(fig, name):
    fig.savefig(HERE / name, dpi=135, facecolor="white")
    plt.close(fig)


def compare(other):
    """other（NHI連結 or NSC）とNAMを、trendを引いてcompareする"""
    fig, (a, b) = panels()
    hi = lo = 0
    for name, color, dx in ((other, GRAY, -0.18), ("NAM", BLUE, 0.18)):
        p = D[f"{name}_pretax"][:BASE]
        trend, u, _ = detrend(p)
        k = 100 / p.mean()
        a.plot(p * k, color=color, lw=3, marker="o", ms=7, label=name)
        a.plot(trend * k, color=color, lw=1.8, ls="--", label=f"{name}のtrend")
        bars(b, u * k, dx, 0.36, color, 1.5, label=name)
        hi, lo = max(hi, (u * k).max()), min(lo, (u * k).min())
    style(a, "1. pre-tax profitとtrend（それぞれの8年average = 100）", YEARS[:BASE])
    style(b, "2. trendからのずれ（8年average profitに対する%）", YEARS[:BASE])
    a.set_ylim(min(0, a.get_ylim()[0]), 215)
    b.set_ylim(lo * 1.15, hi + 25)
    a.legend(frameon=False, fontsize=12, loc="upper right", ncol=2)
    b.legend(frameon=False, fontsize=12, loc="upper left", ncol=2)
    save(fig, f"{other.lower()}_vs_nam.png")


def money_trust():
    """NAMのprofitを金銭の信託とそれ以外に分け、金銭の信託のreturnを出す"""
    pl, bal, pre = D["NAM_money_trust_pl"], D["NAM_money_trust_balance"], D["NAM_pretax"]
    r = pl[1:] / ((bal[1:] + bal[:-1]) / 2) * 100  # 期首と期末のaverage balanceで割る
    fig, (a, b) = panels()
    x, rest = np.arange(len(YEARS)), pre - pl
    a.bar(x, rest, 0.62, color="#8FB4DC", label="それ以外（main business）")
    a.bar(x, pl, 0.62, bottom=np.where(pl > 0, rest, 0), color=RED, label="金銭の信託")
    for i in x:
        a.text(i, max(pre[i], rest[i]) + 1, f"{pre[i]:.1f}", ha="center", fontsize=12, weight="bold", color=INK)
        a.text(i, -2.6, f"{pl[i]:+.1f}".replace("-", "−"), ha="center", va="top", fontsize=11, weight="bold", color=RED)
    style(a, "1. NAMのpre-tax profit（JPY bn）", YEARS)
    a.set_ylim(-6, 70)
    a.legend(frameon=False, fontsize=11.5, loc="upper left")
    bars(b, r, 0, 0.62, RED, 0.12, "{:+.1f}")
    style(b, f"2. 金銭の信託のreturn（%）：average {r.mean():.1f}%、ボラティリティ {r.std(ddof=1):.1f}%".replace("-", "−"), YEARS[1:])
    b.set_ylim(-5.5, 5.5)
    save(fig, "nam_money_trust.png")
    return r


for n in ("NHI", "NSC", "NAM"):
    p = D[f"{n}_pretax"]
    print(f"{n}: average {p[:BASE].mean():.1f} bn、ボラティリティ {detrend(p[:BASE])[2]:.1%}（17/3〜24/3）、{detrend(p)[2]:.1%}（17/3〜26/3）")
core = D["NAM_pretax"] - D["NAM_money_trust_pl"]
print(f"NAM main business: {detrend(core[:BASE])[2]:.1%}（17/3〜24/3）")
compare("NHI")
compare("NSC")
r = money_trust()
print(f"金銭の信託のreturn: average {r.mean():.2f}%、ボラティリティ {r.std(ddof=1):.2f}%、worst {r.min():.2f}%")
