"""data/statements.csv から、data/edges.csv、figures/*、README の表を作る。"""
import csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = pathlib.Path(__file__).resolve().parents[1]
YEARS = ["FY2022", "FY2023", "FY2024", "FY2025", "FY2026"]
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = next((f for f in ("Noto Sans CJK JP", "Hiragino Sans", "Yu Gothic") if f in have), "sans-serif")
plt.rcParams["svg.hashsalt"] = "nhi"

D = {}
for r in csv.DictReader(open(ROOT / "data/statements.csv", encoding="utf-8")):
    D[r["entity"], r["item"]] = {y: (float(r[y]) / 1000 if r[y] else None) for y in YEARS}  # JPY bn
g = lambda e, i, y: D[e, i][y]


def flows(y):
    c = lambda i: g("NHI_consolidated", i, y)
    p = lambda i: g("NHI_parent", i, y)
    m = lambda i: g("NAM", i, y)
    n = lambda i: g("NSC", i, y)
    fee = m("fee_paid_to_NSC")
    cap = n("dividend_paid_from_capital_surplus") or 0
    non_op = p("ordinary_profit") - (p("operating_revenue") - p("operating_expense"))  # 営業外損益（net）
    return [  # panel, from, to, 内容, JPY bn, 種類
        ("A", "Outside", "NHI group", "revenue", c("net_revenue"), "reported"),
        ("A", "NHI group", "Outside", "cost", c("net_revenue") - c("net_income"), "derived"),
        ("B", "Affiliates", "NHI", "revenue（interest・usage fee）", p("operating_revenue") - p("dividend_from_affiliates"), "derived"),
        ("B", "Outside", "NHI", "revenue（asset saleなど）", p("extraordinary_gain") + non_op, "derived"),
        ("B", "NHI", "Outside", "cost", p("operating_expense") + p("extraordinary_loss") + p("income_tax"), "derived"),
        ("B", "Outside", "NSC", "revenue", n("net_revenue") - fee, "derived"),
        ("B", "NSC", "Outside", "cost", n("net_revenue") - n("net_income"), "derived"),
        ("B", "Outside", "NAM", "revenue", m("revenue"), "reported"),
        ("B", "NAM", "NSC", "sales fee", fee, "reported"),
        ("B", "NAM", "Outside", "cost", m("revenue") - m("net_income") - fee, "derived"),
        ("C", "NSC", "NHI", "dividend", n("dividend_paid"), "derived" if y == "FY2026" else "reported"),
        ("C", "NAM", "NHI", "dividend", m("dividend_paid"), "reported"),
        ("C", "Other affiliates", "NHI", "dividend", p("dividend_from_affiliates") - (n("dividend_paid") - cap) - m("dividend_paid"), "derived"),
        ("C", "NHI", "Shareholders", "dividend", p("dividend_paid"), "reported"),
        ("C", "NHI", "Shareholders", "share buyback", p("share_buyback"), "reported"),
    ]


def check():
    for y in YEARS:
        p = lambda i: g("NHI_parent", i, y)
        parts = ("asset_usage_fee", "rent_income", "trademark_fee", "dividend_from_affiliates", "loan_interest_from_affiliates", "other_revenue")
        assert abs(sum(p(i) for i in parts) - p("operating_revenue")) < .01, y
        assert abs(p("ordinary_profit") + p("extraordinary_gain") - p("extraordinary_loss") - p("income_tax") - p("net_income")) < .01, y
        fl = flows(y)
        assert all(f[4] >= 0 for f in fl), y
        # revenue − cost が各社のnet incomeとmatchするか
        net = lambda e, P: sum(f[4] for f in fl if f[0] == P and f[2] == e) - sum(f[4] for f in fl if f[0] == P and f[1] == e)
        assert abs(net("NHI group", "A") - g("NHI_consolidated", "net_income", y)) < .01, y
        assert abs(net("NHI", "B") + p("dividend_from_affiliates") - p("net_income")) < .01, y
        assert abs(net("NSC", "B") - g("NSC", "net_income", y)) < .01, y
        assert abs(net("NAM", "B") - g("NAM", "net_income", y)) < .01, y
    for a, b in zip(YEARS, YEARS[1:]):  # net assets の roll-forward（差は有価証券評価差額など）
        for e in ("NSC", "NAM"):
            if g(e, "net_assets", a):
                d = g(e, "net_assets", a) + g(e, "net_income", b) - g(e, "dividend_paid", b) - g(e, "net_assets", b)
                print(f"roll-forward {e} {b}: diff {d:+.3f} bn")
                assert abs(d) < 5


INK, REV, COST, INNER, DIV, BOX = "#26313d", "#2F6DB5", "#C4552D", "#6b7680", "#1D8A68", "#EEF1F4"


def node(ax, x, y, t, w=2.0, h=1.5, fc=BOX):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=.12", fc=fc, ec=INK, lw=.9, zorder=3))
    ax.text(x, y, t, ha="center", va="center", fontsize=13, weight="bold", color=INK, zorder=4)


def edge(ax, a, b, v, label, lab, color, full, ha="center"):
    lw = 1 + 9 * v / full
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11 + 1.5 * lw, lw=lw, color=color, shrinkA=0, shrinkB=0, zorder=2))
    ax.text(*lab, f"{label} {v:,.1f}", ha=ha, va="center", fontsize=10.5, color=INK, zorder=5)


def draw(y):
    f = {(p, a, b, l): v for p, a, b, l, v, _ in flows(y)}
    H = (2.6, 6.2, 5.6)
    fig, axs = plt.subplots(3, 1, figsize=(10, 12.6), height_ratios=H)
    for ax, h in zip(axs, H):
        ax.axis("off"); ax.set_aspect("equal"); ax.set_xlim(0, 12); ax.set_ylim(0, h)
    fig.suptitle(f"NHI money flow  {y}（{int(y[2:])}年3月期、JPY bn）", fontsize=16, weight="bold", color=INK, y=.985)
    title = lambda ax, h, t: ax.text(.1, h - .25, t, fontsize=12.5, weight="bold", color=INK, va="center")
    A, B, C = axs
    title(A, H[0], "A. 連結：revenueとcost")
    e = lambda *k: f[("A",) + k]
    node(A, 6, 1.1, "NHI group", w=2.4, h=1.2, fc="#DAD8F5")
    edge(A, (1.2, 1.1), (4.7, 1.1), e("Outside", "NHI group", "revenue"), "revenue", (2.9, 1.6), REV, 2200)
    edge(A, (7.25, 1.1), (10.8, 1.1), e("NHI group", "Outside", "cost"), "cost", (9.0, 1.6), COST, 2200)

    title(B, H[1], "B. 各company：revenueとcost（dividendはCにseparate）")
    e = lambda *k: f[("B",) + k]
    F = 850
    node(B, 6, 4.5, "NHI単体", w=2.4, fc="#DAD8F5"); node(B, 4.0, 1.4, "NSC"); node(B, 8.0, 1.4, "NAM")
    edge(B, (1.2, 4.85), (4.75, 4.85), e("Affiliates", "NHI", "revenue（interest・usage fee）"), "groupからのrevenue", (2.9, 5.3), INNER, F)
    edge(B, (1.2, 4.1), (4.75, 4.1), e("Outside", "NHI", "revenue（asset saleなど）"), "asset saleなど", (2.9, 3.75), REV, F)
    edge(B, (7.25, 4.5), (10.8, 4.5), e("NHI", "Outside", "cost"), "cost", (9.0, 4.95), COST, F)
    edge(B, (.3, 1.8), (2.95, 1.8), e("Outside", "NSC", "revenue"), "revenue", (1.55, 2.3), REV, F)
    edge(B, (2.95, 1.0), (.3, 1.0), e("NSC", "Outside", "cost"), "cost", (1.65, .5), COST, F)
    edge(B, (11.7, 1.8), (9.05, 1.8), e("Outside", "NAM", "revenue"), "revenue", (10.4, 2.3), REV, F)
    edge(B, (9.05, 1.0), (11.7, 1.0), e("NAM", "Outside", "cost"), "cost", (10.4, .5), COST, F)
    edge(B, (6.95, 1.4), (5.05, 1.4), e("NAM", "NSC", "sales fee"), "sales fee", (6.0, 1.8), INNER, F)

    title(C, H[2], "C. Dividendとshare buyback（revenueとcostのoutside）")
    e = lambda *k: f[("C",) + k]
    F = 220
    node(C, 6, 4.4, "Shareholders", w=2.6, h=.7); node(C, 6, 2.55, "NHI単体", w=2.6, h=.8, fc="#DAD8F5")
    node(C, 2.2, .55, "NSC", h=.8); node(C, 6, .55, "NAM", h=.8); node(C, 9.8, .55, "Other affiliates", w=2.6, h=.8)
    edge(C, (5.5, 3.0), (5.5, 3.98), e("NHI", "Shareholders", "dividend"), "dividend", (5.25, 3.45), DIV, F, "right")
    edge(C, (6.5, 3.0), (6.5, 3.98), e("NHI", "Shareholders", "share buyback"), "share buyback", (6.75, 3.45), DIV, F, "left")
    edge(C, (2.6, 1.0), (4.65, 2.3), e("NSC", "NHI", "dividend"), "dividend", (3.2, 1.85), DIV, F, "right")
    edge(C, (6, 1.0), (6, 2.1), e("NAM", "NHI", "dividend"), "dividend", (6.2, 1.5), DIV, F, "left")
    edge(C, (9.4, 1.0), (7.35, 2.3), e("Other affiliates", "NHI", "dividend"), "dividend", (8.8, 1.85), DIV, F, "left")
    fig.subplots_adjust(left=.02, right=.98, top=.955, bottom=.01, hspace=.03)
    fig.savefig(ROOT / f"figures/flow_{y}.png", dpi=130, facecolor="white")
    fig.savefig(ROOT / f"figures/flow_{y}.svg", facecolor="white", metadata={"Date": None})
    plt.close(fig)


def table(rows):
    out = ["| JPY bn | " + " | ".join(y[2:] + "/3" for y in YEARS) + " |", "|---|" + "---:|" * 5]
    for n, vals in rows:
        out.append(f"| {n} | " + " | ".join("n/a" if v is None else f"{v:,.1f}" for v in vals) + " |")
    return "\n".join(out)


def main():
    check()
    fl = {y: flows(y) for y in YEARS}
    with open(ROOT / "data/edges.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["year", "panel", "from", "to", "flow", "JPY_bn", "type"])
        for y in YEARS:
            for p, a, b, l, v, k in fl[y]:
                w.writerow([y, p, a, b, l, f"{v:.3f}", k])
    for y in YEARS:
        draw(y)
    T = {"EDGES": table([(f"{p}. {a} → {b}：{l}", [fl[y][n][4] for y in YEARS]) for n, (p, a, b, l, _, _) in enumerate(fl["FY2022"])])}
    names = {"NHI_consolidated": "CONS", "NHI_parent": "PARENT", "NSC": "NSC", "NAM": "NAM"}
    for e, tag in names.items():
        T[tag] = table([(i.replace("_", " "), [D[e, i][y] for y in YEARS]) for (x, i) in D if x == e])
    s = (ROOT / "README.md").read_text(encoding="utf-8")
    for k, v in T.items():
        a, b = f"<!-- {k} -->", f"<!-- /{k} -->"
        if a in s:
            s = s[: s.index(a) + len(a)] + "\n" + v + "\n" + s[s.index(b):]
    (ROOT / "README.md").write_text(s, encoding="utf-8")


main()
