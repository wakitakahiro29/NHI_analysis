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
INK = "#26313d"
COL = {"rev": "#2F6DB5", "cost": "#C4552D", "group": "#6b7680", "div": "#1D8A68", "loan": "#7A4FA3"}

D = {}
for r in csv.DictReader(open(ROOT / "data/statements.csv", encoding="utf-8")):
    D[r["entity"], r["item"]] = {y: (float(r[y]) / 1000 if r[y] else None) for y in YEARS}  # JPY bn


def income(y):
    """company -> (ins, outs, net income)。各edgeは (相手, 内容, JPY bn, 種類)。負のamountは反対側に移す。"""
    c, p, s, m = ((lambda i, e=e: D[e, i][y]) for e in ("NHI_consolidated", "NHI_parent", "NSC", "NAM"))
    fee = m("fee_paid_to_NSC")
    div_nsc = s("dividend_paid") - s("dividend_paid_from_capital_surplus")
    R, C, G, V = "rev", "cost", "group", "div"
    raw = {
        "NHI連結": ([
            ("client", "委託・投信募集手数料", c("commissions"), R), ("client", "投資銀行手数料", c("investment_banking_fees"), R),
            ("client", "asset management手数料", c("asset_management_fees"), R), ("market", "trading", c("trading"), R),
            ("market", "interest（net）", c("net_interest"), R), ("market", "投資損益（PE・株式）", c("private_equity_debt") + c("investment_equity_securities"), R),
            ("other", "その他のrevenue", c("other_revenue"), R)], [
            ("employee", "人件費", c("compensation"), C), ("broker", "支払手数料", c("commissions_paid"), C), ("vendor", "IT・通信", c("it_communication"), C),
            ("landlord", "不動産", c("occupancy"), C), ("vendor", "事業促進", c("business_development"), C), ("other", "その他のcost", c("other_expense"), C),
            ("government", "tax", c("income_tax"), C), ("NCI", "非支配持分", c("non_controlling_interest"), C)], c("net_income")),
        "NHI単体": ([
            ("NSC", "dividend", div_nsc, V), ("NAM", "dividend", m("dividend_paid"), V),
            ("other affiliates", "dividend", p("dividend_from_affiliates") - div_nsc - m("dividend_paid"), V),
            ("NSC", "loan interest", s("interest_paid_to_NHI"), G), ("NAM", "loan interest", m("interest_paid_to_NHI"), G),
            ("other affiliates", "loan interest", p("loan_interest_from_affiliates") - s("interest_paid_to_NHI") - m("interest_paid_to_NHI"), G),
            ("NSC", "system利用料", s("system_fee_paid_to_NHI"), G),
            ("other affiliates", "system利用料", p("asset_usage_fee") - s("system_fee_paid_to_NHI"), G),
            ("affiliates", "商標使用料", p("trademark_fee"), G), ("affiliates", "rent・その他", p("rent_income") + p("other_revenue"), G),
            ("market", "asset saleなど", p("extraordinary_gain") + p("ordinary_profit") - p("operating_revenue") + p("operating_expense"), R)], [
            ("lender", "interest", p("interest_expense"), C), ("employee", "人件費", p("personnel"), C), ("vendor", "事務・IT", p("office_it"), C),
            ("landlord", "不動産", p("occupancy"), C), ("-", "減価償却", p("depreciation"), C),
            ("other", "その他のcost", p("taxes_and_dues") + p("other_expense"), C), ("-", "特別損失", p("extraordinary_loss"), C),
            ("government", "tax", p("income_tax"), C)], p("net_income")),
        "NSC": ([
            ("NAM", "sales fee", fee, G), ("client", "その他の受入手数料", s("commissions_received") - fee, R), ("market", "trading", s("trading"), R),
            ("market", "interest（net、NHI以外）", s("financial_revenue") - s("financial_expense") + s("interest_paid_to_NHI"), R)], [
            ("NHI", "loan interest", s("interest_paid_to_NHI"), G), ("NHI", "system利用料", s("system_fee_paid_to_NHI"), G),
            ("employee", "人件費", s("personnel"), C), ("vendor", "取引関係費", s("transaction_related"), C),
            ("vendor", "事務費（NHI以外）", s("office_it") - s("system_fee_paid_to_NHI"), C), ("landlord", "不動産", s("occupancy"), C),
            ("other", "その他のcost", s("depreciation") + s("taxes_and_dues") + s("other_expense"), C),
            ("-", "営業外・特別損益", s("operating_profit") - s("pretax_profit"), C), ("government", "tax", s("income_tax"), C)], s("net_income")),
        "NAM": ([
            ("client", "投信のfee（委託者報酬）", m("fund_management_fee"), R), ("client", "advisory fee（運用受託報酬）", m("advisory_fee") + m("other_revenue"), R),
            ("NAMのsubsidiary", "dividend", m("dividend_received"), V),
            ("other", "営業外・特別損益", m("pretax_profit") - m("operating_profit") - m("dividend_received") - m("money_trust_pl") + m("interest_paid_to_NHI"), R)], [
            ("NSC", "sales fee", fee, G), ("他のdistributor", "sales fee", m("commissions_paid_total") - fee, C),
            ("他のmanagerなど", "調査・運用委託費", m("research_expense"), C),
            ("vendor", "その他の営業費用", m("operating_cost_total") - m("commissions_paid_total") - m("research_expense"), C),
            ("employee", "人件費", m("salaries") + m("retirement_benefit"), C),
            ("other", "その他の一般管理費", m("sga_total") - m("salaries") - m("retirement_benefit"), C),
            ("NHI", "loan interest", m("interest_paid_to_NHI"), G), ("market", "金銭の信託のloss", -m("money_trust_pl"), C),
            ("government", "tax", m("pretax_profit") - m("net_income"), C)], m("net_income")),
    }
    out = {}
    for k, (i, o, ni) in raw.items():
        flip = lambda e, t: (e[0], e[1], -e[2], t if e[3] in ("rev", "cost") else e[3])
        ins = [e for e in i if e[2] > 0] + [flip(e, "rev") for e in o if e[2] < 0]
        outs = [e for e in o if e[2] > 0] + [flip(e, "cost") for e in i if e[2] < 0]
        gap = sum(e[2] for e in ins) - sum(e[2] for e in outs) - ni
        assert abs(gap) < .006, (y, k, gap)  # arrowとnet incomeの整合（百万円の端数だけallow）
        assert all(e[2] >= 0 for e in i + o if e[3] in ("group", "div")), (y, k)
        out[k] = (ins, outs, ni)
    return out


def capital(y):
    p, s, m = ((lambda i, e=e: D[e, i][y]) for e in ("NHI_parent", "NSC", "NAM"))
    dn = s("dividend_paid") - s("dividend_paid_from_capital_surplus")
    nsc_l, nam_l = s("short_term_borrowing_from_NHI") + s("long_term_borrowing_from_NHI"), m("borrowing_from_NHI")
    return {
        "dividend": [("NSC", "NHI", "dividend", s("dividend_paid")), ("NAM", "NHI", "dividend", m("dividend_paid")),
                     ("other affiliates", "NHI", "dividend", p("dividend_from_affiliates") - dn - m("dividend_paid")),
                     ("NHI", "shareholder", "dividend", p("dividend_paid")), ("NHI", "shareholder", "share buyback", p("share_buyback"))],
        "loan": [("bank・market", "NHI", "短期借入金", p("short_term_borrowings")), ("bank・market", "NHI", "長期借入金", p("long_term_borrowings")),
                 ("bank・market", "NHI", "社債", p("bonds") + p("bonds_due_within_1y")), ("NHI", "NSC", "loan", nsc_l), ("NHI", "NAM", "loan", nam_l),
                 ("NHI", "other affiliates", "loan", p("short_term_loans_made") + p("long_term_loans_to_affiliates") - nsc_l - nam_l)],
    }


def box(ax, x, y, w, h, t, sub="", main=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=.12", fc="#DAD8F5" if main else "#EEF1F4", ec=INK, lw=.9, zorder=3))
    ax.text(x, y + (.36 if sub else 0), t, ha="center", va="center", fontsize=14, weight="bold", color=INK, zorder=4)
    if sub:
        ax.text(x, y - .3, sub, ha="center", va="center", fontsize=11.5, color=INK, zorder=4, linespacing=1.35)


def arrow(ax, a, b, v, full, color):
    lw = 1 + 9 * v / full
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9 + 1.3 * lw, lw=lw, color=color, shrinkA=0, shrinkB=0, zorder=2))


def new_fig(hs, y, title):
    fig, axs = plt.subplots(len(hs), 1, figsize=(10, 10 * sum(hs) / 12 + .6), height_ratios=hs)
    for ax, h in zip(axs, hs):
        ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, h)
    H = fig.get_figheight()
    fig.subplots_adjust(left=.02, right=.98, top=1 - .55 / H, bottom=.05 / H, hspace=0)
    fig.text(.5, 1 - .3 / H, f"{title}  {y}（{int(y[2:])}年3月期、JPY bn）", ha="center", va="center", fontsize=16, weight="bold", color=INK)
    return fig, axs


def save(fig, name):
    fig.savefig(ROOT / f"figures/{name}.png", dpi=120, facecolor="white")
    fig.savefig(ROOT / f"figures/{name}.svg", facecolor="white", metadata={"Date": None})
    plt.close(fig)


def draw_income(y, inc):
    S = .56
    hs = [max(len(i), len(o)) * S + 1.0 for i, o, _ in inc.values()]
    fig, axs = new_fig(hs, y, "Income：revenue − cost = net income")
    for ax, h, (name, (ins, outs, ni)) in zip(axs, hs, inc.items()):
        n = max(len(ins), len(outs)); mid = (h - .45) / 2
        full = max(e[2] for e in ins + outs)
        a, b = sum(e[2] for e in ins), sum(e[2] for e in outs)
        box(ax, 6, mid, 2.3, n * S, name, f"in {a:,.1f} − out {b:,.1f}\nnet income {ni:,.1f}", True)
        for side, es in ((0, ins), (1, outs)):
            step = n * S / len(es)
            for k, (who, what, v, t) in enumerate(es):
                yy = mid + n * S / 2 - (k + .5) * step
                w = "" if who == "-" else f"（{who}）"
                if side == 0:
                    arrow(ax, (3.95, yy), (4.8, yy), v, full, COL[t]); ax.text(3.8, yy, f"{what}{w}  {v:,.1f}", ha="right", va="center", fontsize=10, color=INK)
                else:
                    arrow(ax, (7.2, yy), (8.05, yy), v, full, COL[t]); ax.text(8.2, yy, f"{what}{w}  {v:,.1f}", ha="left", va="center", fontsize=10, color=INK)
    save(fig, f"income_{y}")


def draw_capital(y, cap):
    fig, (A, B) = new_fig([5.9, 5.9], y, "Dividendとloan")
    f = {k: {(a, b, l): v for a, b, l, v in es} for k, es in cap.items()}
    t = lambda ax, s: ax.text(.1, 5.55, s, fontsize=12.5, weight="bold", color=INK, va="center")
    def nodes(ax, top):
        box(ax, 6, 4.75, 2.6, .75, top); box(ax, 6, 2.75, 2.6, .85, "NHI単体", main=True)
        for x, n in ((2.2, "NSC"), (6, "NAM"), (9.8, "other affiliates")):
            box(ax, x, .55, 2.6, .8, n)
    def e(ax, key, a, b, lab, ha, full, col, name=None):
        v = f["dividend" if ax is A else "loan"][key]
        if v:
            arrow(ax, a, b, v, full, col); ax.text(*lab, f"{name or key[2]} {v:,.1f}", ha=ha, va="center", fontsize=10.5, color=INK)
        else:
            ax.text(*lab, f"{name or key[2]} 0", ha=ha, va="center", fontsize=10.5, color=INK)
    t(A, "Dividendとshare buyback（1年のflow）"); nodes(A, "shareholder"); c = COL["div"]
    e(A, ("NHI", "shareholder", "dividend"), (5.5, 3.25), (5.5, 4.3), (5.25, 3.75), "right", 220, c)
    e(A, ("NHI", "shareholder", "share buyback"), (6.5, 3.25), (6.5, 4.3), (6.75, 3.75), "left", 220, c)
    e(A, ("NSC", "NHI", "dividend"), (2.7, 1.02), (4.62, 2.4), (3.2, 1.95), "right", 220, c)
    e(A, ("NAM", "NHI", "dividend"), (6, 1.02), (6, 2.25), (6.2, 1.62), "left", 220, c)
    e(A, ("other affiliates", "NHI", "dividend"), (9.3, 1.02), (7.38, 2.4), (8.8, 1.95), "left", 220, c)
    t(B, "Loan（期末残高。arrowはlendしたmoneyの方向）"); nodes(B, "bank・market"); c = COL["loan"]; F = 8000
    e(B, ("bank・market", "NHI", "短期借入金"), (5.1, 4.3), (5.1, 3.25), (4.85, 3.75), "right", F, c)
    e(B, ("bank・market", "NHI", "長期借入金"), (6, 4.3), (6, 3.25), (7.15, 3.95), "left", F, c)
    e(B, ("bank・market", "NHI", "社債"), (6.9, 4.3), (6.9, 3.25), (7.15, 3.55), "left", F, c)
    e(B, ("NHI", "NSC", "loan"), (4.62, 2.4), (2.7, 1.02), (3.2, 1.95), "right", F, c)
    e(B, ("NHI", "NAM", "loan"), (6, 2.25), (6, 1.02), (6.2, 1.62), "left", F, c)
    e(B, ("NHI", "other affiliates", "loan"), (7.38, 2.4), (9.3, 1.02), (8.8, 1.95), "left", F, c)
    save(fig, f"dividend_loan_{y}")


def check():
    c = lambda e, *i: sum(D[e, k][y] for k in i)
    for y in YEARS:
        assert abs(c("NHI_consolidated", "commissions", "investment_banking_fees", "asset_management_fees", "trading", "private_equity_debt", "investment_equity_securities", "other_revenue", "net_interest") - c("NHI_consolidated", "net_revenue")) < .005
        assert abs(c("NHI_parent", "personnel", "occupancy", "office_it", "depreciation", "taxes_and_dues", "other_expense", "interest_expense") - c("NHI_parent", "operating_expense")) < .01
        assert abs(c("NAM", "operating_profit", "operating_cost_total", "sga_total") - c("NAM", "revenue")) < .005
    for a, y in zip(YEARS, YEARS[1:]):  # net assets のroll-forward（差は有価証券評価差額、mergerなど）
        for e in ("NSC", "NAM"):
            d = D[e, "net_assets"][a] + c(e, "net_income") - c(e, "dividend_paid") - c(e, "net_assets")
            assert abs(d) < 5, (e, y, d)
            print(f"roll-forward {e} {y}: {d:+.3f} bn")


def table(rows):
    out = ["| JPY bn | " + " | ".join(y[2:] + "/3" for y in YEARS) + " |", "|---|" + "---:|" * 5]
    return "\n".join(out + [f"| {n} | " + " | ".join("n/a" if v is None else f"{v:,.1f}" for v in vs) + " |" for n, vs in rows])


def main():
    check()
    for f in (ROOT / "figures").glob("*"):
        f.unlink()
    with open(ROOT / "data/edges.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["year", "graph", "from", "to", "flow", "JPY_bn"])
        for y in YEARS:
            inc, cap = income(y), capital(y)
            for k, (i, o, _) in inc.items():
                w.writerows([y, "income:" + k, a, k, l, f"{v:.3f}"] for a, l, v, _ in i)
                w.writerows([y, "income:" + k, k, b, l, f"{v:.3f}"] for b, l, v, _ in o)
            for k, es in cap.items():
                w.writerows([y, k, a, b, l, f"{v:.3f}"] for a, b, l, v in es)
            draw_income(y, inc); draw_capital(y, cap)
    s = (ROOT / "README.md").read_text(encoding="utf-8")
    for e, tag in {"NHI_consolidated": "CONS", "NHI_parent": "PARENT", "NSC": "NSC", "NAM": "NAM"}.items():
        a, b = f"<!-- {tag} -->", f"<!-- /{tag} -->"
        v = table([(i.replace("_", " "), [D[e, i][y] for y in YEARS]) for (x, i) in D if x == e])
        s = s[: s.index(a) + len(a)] + "\n" + v + "\n" + s[s.index(b):]
    (ROOT / "README.md").write_text(s, encoding="utf-8")


main()
