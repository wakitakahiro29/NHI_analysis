"""data/statements.csv から、data/edges.csv、figures/*、README の表を作る。"""
import csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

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
    p = lambda i: g("NHI_parent", i, y)
    cap = g("NSC", "dividend_paid_from_capital_surplus", y) or 0
    nsc, nam = g("NSC", "dividend_paid", y), g("NAM", "dividend_paid", y)
    c = lambda i: g("NHI_consolidated", i, y)
    return [  # panel, from, to, 内容, JPY bn, 種類
        ("A", "Outside", "NHI group", "net revenue", c("net_revenue"), "reported"),
        ("A", "NHI group", "Cost", "non-interest expense", c("net_revenue") - c("pretax_profit"), "derived"),
        ("A", "NHI group", "Tax・NCI", "tax + non-controlling interest", c("pretax_profit") - c("net_income"), "derived"),
        ("A", "NHI group", "Net income", "net income", c("net_income"), "reported"),
        ("B", "NSC", "NHI", "dividend", nsc, "derived" if y == "FY2026" else "reported"),
        ("B", "NAM", "NHI", "dividend", nam, "reported"),
        ("B", "Other affiliates", "NHI", "dividend", p("dividend_from_affiliates") - (nsc - cap) - nam, "derived"),
        ("B", "NAM", "NSC", "fund sales fee", g("NAM", "fee_paid_to_NSC", y), "reported"),
        ("B", "NHI", "NAM", "loan (year-end balance)", g("NAM", "borrowing_from_NHI_year_end", y), "reported"),
        ("B", "Affiliates total", "NHI", "loan interest", p("loan_interest_from_affiliates"), "reported"),
        ("B", "Affiliates total", "NHI", "asset usage, rent, trademark, other", sum(p(i) for i in ("asset_usage_fee", "rent_income", "trademark_fee", "other_revenue")), "derived"),
        ("B", "NHI", "Lenders", "interest expense", p("interest_expense"), "reported"),
        ("B", "NHI", "Other cost", "other operating expense", p("operating_expense") - p("interest_expense"), "derived"),
        ("B", "NHI", "Shareholders", "dividend", p("dividend_paid"), "reported"),
        ("B", "NHI", "Shareholders", "share buyback", p("share_buyback"), "reported"),
    ]


def check():
    for y in YEARS:
        p = lambda i: g("NHI_parent", i, y)
        parts = ("asset_usage_fee", "rent_income", "trademark_fee", "dividend_from_affiliates", "loan_interest_from_affiliates", "other_revenue")
        assert abs(sum(p(i) for i in parts) - p("operating_revenue")) < .01, y
        assert abs(p("ordinary_profit") + p("extraordinary_gain") - p("extraordinary_loss") - p("income_tax") - p("net_income")) < .01, y
        assert all(f[4] >= 0 for f in flows(y)), y
    for a, b in zip(YEARS, YEARS[1:]):  # net assets の roll-forward（差は有価証券評価差額など）
        for e in ("NSC", "NAM"):
            if g(e, "net_assets", a):
                d = g(e, "net_assets", a) + g(e, "net_income", b) - g(e, "dividend_paid", b) - g(e, "net_assets", b)
                print(f"roll-forward {e} {b}: diff {d:+.3f} bn")
                assert abs(d) < 5


INK, IN, OUT, BOX = "#26313d", "#C4552D", "#5B54B8", "#EEF1F4"


def node(ax, x, y, t, sub="", w=1.9, h=.95, fc=BOX):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=.12", fc=fc, ec=INK, lw=.9, zorder=3))
    ax.text(x, y + (.2 if sub else 0), t, ha="center", va="center", fontsize=12, weight="bold", color=INK, zorder=4)
    if sub:
        ax.text(x, y - .18, sub, ha="center", va="center", fontsize=8.8, color=INK, zorder=4, linespacing=1.25)


def edge(ax, a, b, v, label, lab, color, ls="-", ha="center"):
    if not v:
        return
    lw = 1 + 6 * min(v, 330) / 330
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11 + 1.6 * lw, lw=lw, color=color, ls=ls, shrinkA=0, shrinkB=0, zorder=2))
    ax.text(*lab, f"{label}\n{v:,.1f}", ha=ha, va="center", fontsize=9.5, color=INK, zorder=5, linespacing=1.2)


def draw(y):
    f = {(p, a, b, l): v for p, a, b, l, v, _ in flows(y)}
    fig, (t, ax) = plt.subplots(2, 1, figsize=(10.5, 11.2), height_ratios=[1, 2.55])
    for q in (t, ax):
        q.axis("off"); q.set_aspect("equal")
    fig.suptitle(f"NHI money flow  {y}（{int(y[2:])}年3月期、JPY bn）", fontsize=16, weight="bold", color=INK, y=.975)
    # A 連結
    t.set_xlim(0, 12); t.set_ylim(0, 3.7)
    t.text(.1, 3.45, "A. 連結（groupのoutsideとのflow）", fontsize=12, weight="bold", color=INK)
    c = lambda i: g("NHI_consolidated", i, y)
    node(t, 1.3, 1.6, "Outside", "client・market")
    node(t, 5.6, 1.6, "NHI group", f"assets {c('total_assets'):,.0f}\nequity {c('total_equity'):,.0f}", w=2.3, h=1.15, fc="#DAD8F5")
    for yy, n in ((2.9, "Cost"), (1.6, "Tax・NCI"), (.3, "Net income")):
        node(t, 10.6, yy, n, w=2.1, h=.6)
    def ea(a, b, v, l, lab):
        lw = 1 + 9 * v / 2200
        t.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11 + 1.5 * lw, lw=lw, color=OUT, shrinkA=0, shrinkB=0, zorder=2))
        t.text(*lab, f"{l} {v:,.1f}", ha="center", va="center", fontsize=9.8, color=INK, zorder=5)
    ea((2.3, 1.6), (4.4, 1.6), f["A", "Outside", "NHI group", "net revenue"], "net revenue\n", (3.35, 2.15))
    ea((6.8, 1.9), (9.5, 2.9), f["A", "NHI group", "Cost", "non-interest expense"], "", (7.7, 2.75))
    ea((6.8, 1.6), (9.5, 1.6), f["A", "NHI group", "Tax・NCI", "tax + non-controlling interest"], "", (8.5, 1.83))
    ea((6.8, 1.3), (9.5, .3), f["A", "NHI group", "Net income", "net income"], "", (7.7, .45))
    # B 単体
    ax.set_xlim(0, 12); ax.set_ylim(0, 9.4)
    ax.text(.1, 9.1, "B. group内部とNHI単体のflow", fontsize=12, weight="bold", color=INK)
    ax.add_patch(Rectangle((.05, .2), 9.0, 6.9, fill=False, ec="#8894a0", ls=(0, (6, 4)), lw=1.2))
    ax.text(.2, 6.8, "連結のboundary", fontsize=9.5, color="#5d6974")
    e = lambda *k: f[("B",) + k]
    node(ax, 5.3, 8.5, "Shareholders", w=2.4, h=.7)
    node(ax, 5.3, 5.2, "NHI単体", f"net income {g('NHI_parent','net_income',y):,.1f}\nnet assets {g('NHI_parent','net_assets',y):,.0f}", w=2.4, h=1.2, fc="#DAD8F5")
    node(ax, 1.25, 5.2, "Affiliates", "total（NSC・NAMも\ninclude）", w=2.0, h=1.15)
    node(ax, 1.25, 1.2, "Other affiliates", w=2.1, h=.8)
    node(ax, 4.2, 1.2, "NSC", f"net revenue {g('NSC','net_revenue',y):,.1f}\nnet income {g('NSC','net_income',y):,.1f}", w=2.1, h=1.2)
    node(ax, 7.7, 1.2, "NAM", f"revenue {g('NAM','revenue',y):,.1f}\nnet income {g('NAM','net_income',y):,.1f}", w=2.1, h=1.2)
    node(ax, 10.75, 6.1, "Lenders", w=1.9, h=.7); node(ax, 10.75, 4.3, "Other cost", w=1.9, h=.7)
    edge(ax, (4.8, 5.85), (4.8, 8.1), e("NHI", "Shareholders", "dividend"), "dividend", (4.0, 7.55), OUT)
    edge(ax, (5.8, 5.85), (5.8, 8.1), e("NHI", "Shareholders", "share buyback"), "share buyback", (6.75, 7.55), OUT)
    edge(ax, (2.3, 5.5), (4.05, 5.5), e("Affiliates total", "NHI", "loan interest"), "loan interest", (3.15, 6.05), IN)
    edge(ax, (2.3, 4.9), (4.05, 4.9), e("Affiliates total", "NHI", "asset usage, rent, trademark, other"), "usage fee etc.", (3.15, 4.38), IN)
    edge(ax, (1.6, 1.65), (4.25, 4.55), e("Other affiliates", "NHI", "dividend"), "dividend", (1.95, 3.0), IN)
    edge(ax, (4.3, 1.85), (5.0, 4.55), e("NSC", "NHI", "dividend"), "dividend", (3.9, 2.75), IN)
    edge(ax, (7.2, 1.85), (5.6, 4.55), e("NAM", "NHI", "dividend"), "dividend", (5.75, 2.75), IN)
    edge(ax, (6.4, 4.55), (8.1, 1.85), e("NHI", "NAM", "loan (year-end balance)"), "loan（期末残高）", (8.05, 3.3), "#6b7680", (0, (4, 2)))
    edge(ax, (6.6, 1.2), (5.3, 1.2), e("NAM", "NSC", "fund sales fee"), "sales fee", (5.95, .7), IN)
    edge(ax, (6.55, 5.45), (9.75, 6.1), e("NHI", "Lenders", "interest expense"), "interest", (8.1, 6.35), OUT)
    edge(ax, (6.55, 4.95), (9.75, 4.3), e("NHI", "Other cost", "other operating expense"), "other cost", (8.25, 5.05), OUT)
    fig.subplots_adjust(left=.02, right=.98, top=.95, bottom=.01, hspace=.02)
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
    T = {"EDGES": table([(f"{a} → {b}：{l}", [fl[y][n][4] for y in YEARS]) for n, (p, a, b, l, _, _) in enumerate(fl["FY2022"]) if p == "B"])}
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
