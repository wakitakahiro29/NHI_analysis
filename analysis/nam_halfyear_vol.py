"""NAM（単体）の半期net incomeのボラティリティ。Excelを読んで計算し、chartにする。
input：nam_halfyear_net_income.xlsx の「Data」sheet（JPY mn）
model：p_t = a + b t + c d_t + u_t（t：半期の番号、d_t：上期なら1、下期なら0）
       sigma^2 = sum u_t^2 / (T - 3)、年率 = sigma * sqrt(2)
直近2年（25/3・26/3）はoutlierとしてfitから除く
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
rows = [r for r in load_workbook(HERE / "nam_halfyear_net_income.xlsx")["Data"].iter_rows(min_row=5, max_col=3, values_only=True) if r[2] is not None]
years = [r[0] for r in rows]
full, h1 = (np.array([r[k] for r in rows]) / 1000 for k in (1, 2))  # JPY bn
p = np.column_stack([h1, full - h1]).ravel()                        # 上期、下期、上期、…
N, T = len(p), len(p) - 4                                           # T：直近2年（4期）を除いた数

t = np.arange(N)
d = (t % 2 == 0).astype(float)
X = np.column_stack([np.ones(N), t, d])
coef = np.linalg.lstsq(X[:T], p[:T], rcond=None)[0]
fit = X @ coef
u = p - fit
sigma = np.sqrt((u[:T] ** 2).sum() / (T - 3))
mean = p[:T].mean()
print(f"T = {T}、半期average {mean:.2f} bn、trend {coef[1]:+.3f} bn/半期、上期 − 下期 {coef[2]:+.2f} bn")
print(f"半期 sigma {sigma:.2f} bn（{sigma / mean:.1%}）、年率 {sigma * 2 ** .5:.2f} bn（{sigma * 2 ** .5 / (2 * mean):.1%}）")
print("直近2年の u / sigma：", (u[T:] / sigma).round(1))

have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next((f for f in ("Noto Sans CJK JP", "Hiragino Sans", "Yu Gothic") if f in have), "sans-serif")
INK, C1, C2, OUT, BAND, C_FIT = "#26313d", "#2F6FB3", "#9CC3E6", "#D3D7DB", "#E8E6F7", "#C4552D"
fig, (a, b) = plt.subplots(2, 1, figsize=(10, 11.5), layout="constrained")
fig.get_layout_engine().set(hspace=0.08, h_pad=0.15)
used = t < T
for k, c, name in ((1, C1, "上期（4〜9月）"), (0, C2, "下期（10〜3月）")):
    m = used & (d == k)
    a.bar(t[m], p[m], 0.74, color=c, label=name)
    b.bar(t[m], u[m], 0.74, color=c)
a.bar(t[~used], p[~used], 0.74, color=OUT, label="直近2年（計算から除外）")
a.hlines(fit[:T], t[:T] - 0.46, t[:T] + 0.46, color=C_FIT, lw=3, label="fit（trend + 上期/下期の差）", zorder=3)
for i in t:
    a.text(i, 0.6, f"{p[i]:.1f}", ha="center", fontsize=11, weight="bold", color="white" if used[i] and d[i] else INK)
a.set_title("1. NAM（単体）の半期net income（JPY bn）", loc="left", fontsize=14, weight="bold", color=INK, pad=12)
a.set_ylim(0, 30)
a.legend(frameon=False, fontsize=11.5, loc="upper left", ncol=2)
b.axhspan(-sigma, sigma, color=BAND, zorder=0, label=f"±σ（σ = {sigma:.2f} bn、半期averageの{sigma / mean:.1%}）")
for i in t[:T]:
    b.text(i, u[i] + (0.06 if u[i] >= 0 else -0.06), f"{u[i]:+.1f}".replace("-", "−"), ha="center", va="bottom" if u[i] >= 0 else "top", fontsize=10.5, color=INK)
b.set_title("2. fitからのずれ u（JPY bn、17/3〜24/3）", loc="left", fontsize=14, weight="bold", color=INK, pad=12)
b.set_ylim(-2.1, 2.7)
b.legend(frameon=False, fontsize=11.5, loc="upper right")
for ax, n in ((a, N), (b, T)):
    ax.set_xticks(np.arange(0.5, n, 2), years[: n // 2], fontsize=11)
    ax.tick_params(axis="x", length=0)
    ax.axhline(0, color=INK, lw=1)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.set_xlim(-0.8, n - 0.2)
fig.savefig(HERE / "nam_halfyear_net_income.png", dpi=135, facecolor="white")
