"""data/statements.csv から、data/edges.csv、figures/*、README の表を作る。"""
import csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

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


def network(y):
    """1枚のgraphのedge。(from, to, label, JPY bn, 種類)。loan以外がnet incomeに入る（payするdividendは除く）。"""
    c, p, s, m = ((lambda i, e=e: D[e, i][y]) for e in ("NHI_consolidated", "NHI_parent", "NSC", "NAM"))
    inc = income(y)
    pick = lambda k, side, *w: sum(e[2] for e in inc[k][side] if any(x in e[1] for x in w))
    net = lambda k, *w: pick(k, 0, *w) - pick(k, 1, *w)
    nsc_l, nam_l = s("short_term_borrowing_from_NHI") + s("long_term_borrowing_from_NHI"), m("borrowing_from_NHI")
    div = {who: v for who, what, v, _ in inc["NHI単体"][0] if what == "dividend"}
    li = {who: v for who, what, v, _ in inc["NHI単体"][0] if what == "loan interest"}
    cap = s("dividend_paid_from_capital_surplus")
    fee, sysfee = m("fee_paid_to_NSC"), s("system_fee_paid_to_NHI")
    E = [
        ("other", "NHI", "dividend", div["other affiliates"], "div"), ("other", "NHI", "interest", li["other affiliates"], "group"),
        ("other", "NHI", "usage fee\nなど", p("asset_usage_fee") - sysfee + p("trademark_fee") + p("rent_income") + p("other_revenue"), "group"),
        ("NHI", "other", "loan", p("short_term_loans_made") + p("long_term_loans_to_affiliates") - nsc_l - nam_l, "loan"),
        ("NSC", "NHI", "dividend" + (f"\n※ +{cap:.1f}" if cap else ""), div["NSC"], "div"), ("NSC", "NHI", "system利用料\ninterest", sysfee + li["NSC"], "group"), ("NHI", "NSC", "loan", nsc_l, "loan"),
        ("NAM", "NHI", "dividend", div["NAM"], "div"), ("NAM", "NHI", "interest", li.get("NAM", 0), "group"), ("NHI", "NAM", "loan", nam_l, "loan"),
        ("NAM", "NSC", "sales fee", fee, "group"),
        ("NHI", "shareholder", "dividend\nbuyback", p("dividend_paid") + p("share_buyback"), "div"),
        ("bank", "NHI", "borrowing\nbond", p("short_term_borrowings") + p("long_term_borrowings") + p("bonds") + p("bonds_due_within_1y"), "loan"),
        ("NHI", "bank", "interest", p("interest_expense"), "cost"), ("bank", "NHI", "asset sale\nなど", pick("NHI単体", 0, "asset sale"), "rev"),
        ("NHI", "outside", "人件費・IT\ntaxなど", p("operating_expense") - p("interest_expense") + p("extraordinary_loss") + p("income_tax"), "cost"),
        ("outside", "NSC", "client\nfee", s("commissions_received") - fee, "rev"), ("outside", "NSC", "trading\nなど", net("NSC", "trading", "interest（net", "営業外"), "rev"),
        ("NSC", "outside", "人件費", s("personnel"), "cost"),
        ("NSC", "outside", "その他の\ncost", pick("NSC", 1, "取引関係費", "事務費", "不動産", "その他のcost"), "cost"), ("NSC", "outside", "tax", s("income_tax"), "cost"),
        ("outside", "NAM", "client\nfee", m("revenue"), "rev"), ("outside", "NAM", "dividend\nなど", net("NAM", "dividend", "営業外", "金銭の信託"), "rev"),
        ("NAM", "outside", "運用委託\nsales fee", pick("NAM", 1, "調査") + m("commissions_paid_total") - fee, "cost"),
        ("NAM", "outside", "人件費\nその他", pick("NAM", 1, "人件費", "その他の"), "cost"), ("NAM", "outside", "tax", pick("NAM", 1, "tax"), "cost"),
    ]
    tot = {}
    for k, ent in (("NHI", "NHI_parent"), ("NSC", "NSC"), ("NAM", "NAM")):
        i = sum(e[3] for e in E if e[1] == k and e[4] != "loan")
        o = sum(e[3] for e in E if e[0] == k and e[4] not in ("loan", "div"))
        assert abs(i - o - D[ent, "net_income"][y]) < .01, (y, k, i - o)  # arrowとnet incomeの整合
        tot[k] = (i, o, D[ent, "net_income"][y])
    assert all(e[3] >= 0 for e in E), y
    return E, tot


def draw(y):
    E, tot = network(y)
    fig, ax = plt.subplots(figsize=(12, 11.8)); ax.axis("off"); ax.set_xlim(0, 17.2); ax.set_ylim(0, 16.9)
    fig.subplots_adjust(0.005, 0.005, .995, .995)
    c = lambda i: D["NHI_consolidated", i][y]
    ax.text(8.6, 16.45, f"NHI group  {y}（{int(y[2:])}年3月期、JPY bn）", ha="center", va="center", fontsize=18, weight="bold", color=INK)
    ax.text(8.6, 15.75, f"NHI連結（dashed lineのinside全体）：revenue {c('net_revenue'):,.1f} − cost {c('net_revenue') - c('net_income'):,.1f} = net income {c('net_income'):,.1f}",
            ha="center", va="center", fontsize=12.5, color=INK)
    ax.add_patch(Polygon([(.2, 2.75), (15.75, 2.75), (15.75, 10.95), (7.75, 10.95), (7.75, 15.05), (.2, 15.05)], closed=True, fc="#F7F8FA", ec="#8894a0", ls=(0, (6, 4)), lw=1.4, zorder=0))

    def node(x0, x1, y0, y1, t, sub="", main=True):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=.15", fc="#DAD8F5" if main else "#EEF1F4", ec=INK, lw=1, zorder=3))
        cy = (y0 + y1) / 2
        ax.text((x0 + x1) / 2, cy + (.5 if sub else 0), t, ha="center", va="center", fontsize=16, weight="bold", color=INK, zorder=4)
        if sub:
            ax.text((x0 + x1) / 2, cy - .38, sub, ha="center", va="center", fontsize=12.5, color=INK, zorder=4, linespacing=1.4)
    ni = lambda k: f"in {tot[k][0]:,.1f} − out {tot[k][1]:,.1f}\nnet income {tot[k][2]:,.1f}"
    T, N, S_ = (13.3, 14.75), (8.2, 10.4), (3.2, 5.4)
    node(2.5, 7.45, *T, "other affiliates", main=False); node(8.0, 9.9, *T, "share-\nholder", main=False); node(10.25, 14.3, *T, "bank・market", main=False)
    node(2.5, 14.0, *N, "NHI単体", ni("NHI")); node(.5, 6.7, *S_, "NSC", ni("NSC")); node(9.3, 15.5, *S_, "NAM", ni("NAM"))

    def arrow(a, b, e, lab, ha="left", va="center"):
        _, _, l, v, k = e
        if v < .05:
            return
        lw = 1.9 if k == "loan" else 1.2 + 9 * v / 650
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=12 + 1.3 * lw, lw=lw, color=COL[k], ls=(0, (4, 2)) if k == "loan" else "-", shrinkA=0, shrinkB=0, zorder=2))
        ax.text(*lab, f"{l}\n{v:,.1f}", ha=ha, va=va, fontsize=10.5, color=INK, zorder=5, linespacing=1.2)
    get = lambda a, b: [e for e in E if e[0] == a and e[1] == b]
    def vert(x, y0, y1, up, e):
        g = .07
        arrow((x, y0 + g) if up else (x, y1 - g), (x, y1 - g) if up else (x, y0 + g), e, (x + .2, (y0 + y1) / 2))
    for x, e in zip((2.8, 4.0, 5.2), get("other", "NHI")): vert(x, N[1], T[0], False, e)
    vert(6.55, N[1], T[0], True, get("NHI", "other")[0])
    vert(8.55, N[1], T[0], True, get("NHI", "shareholder")[0])
    bo, sale = get("bank", "NHI")
    vert(10.55, N[1], T[0], False, bo); vert(11.95, N[1], T[0], True, get("NHI", "bank")[0]); vert(13.1, N[1], T[0], False, sale)
    for k, xs in (("NSC", (2.9, 4.2, 6.0)), ("NAM", (10.0, 11.5, 12.9))):
        for x, e in zip(xs, get(k, "NHI")): vert(x, S_[1], N[0], True, e)
        vert(xs[2], S_[1], N[0], False, get("NHI", k)[0])
    arrow((14.07, 9.3), (16.5, 9.3), get("NHI", "outside")[0], (15.9, 10.05), "left", "center")
    arrow((9.23, 4.3), (6.77, 4.3), get("NAM", "NSC")[0], (8.0, 4.95), "center", "center")
    for k, x0 in (("NSC", 1.0), ("NAM", 9.8)):
        for n, e in enumerate(get("outside", k) + get(k, "outside")):
            x = x0 + 1.3 * n
            i = e[1] == k
            arrow((x, 1.35) if i else (x, 3.13), (x, 3.13) if i else (x, 1.35), e, (x, 1.2), "center", "top")
    for x, k, t in ((.3, "rev", "revenue"), (2.7, "cost", "cost"), (4.6, "group", "group内部のfee・interest"), (9.2, "div", "dividend・buyback"), (12.9, "loan", "loan（期末残高）")):
        ax.plot([x, x + .5], [.18, .18], color=COL[k], lw=3.5 if k != "loan" else 1.9, ls="-" if k != "loan" else (0, (4, 2)))
        ax.text(x + .65, .18, t, va="center", fontsize=10.5, color=INK)
    fig.savefig(ROOT / f"figures/network_{y}.png", dpi=115, facecolor="white")
    fig.savefig(ROOT / f"figures/network_{y}.svg", facecolor="white", metadata={"Date": None})
    plt.close(fig)


OPEN = {"NHI_parent": 2510.710, "NSC": 642.888, "NAM": 87.654}  # FY2021末のnet assets（JPY bn）


def bs(y):
    """company -> (assets, liabilities + net assets)。各cellは (label, JPY bn, 種類)。"""
    p, s, m = ((lambda i, e=e: D[e, i][y]) for e in ("NHI_parent", "NSC", "NAM"))
    nl, ml = s("short_term_borrowing_from_NHI") + s("long_term_borrowing_from_NHI"), m("borrowing_from_NHI")
    ol = p("short_term_loans_made") + p("long_term_loans_to_affiliates") - nl - ml
    debt = p("short_term_borrowings") + p("long_term_borrowings") + p("bonds") + p("bonds_due_within_1y")
    rest = lambda t, *v: t - sum(v)
    B = {
        "NHI": ([("NSCへのloan", nl, "loan"), ("関係会社の株式", p("shares_of_affiliates"), "eq"), ("NAMへのloan", ml, "loan"), ("other affiliatesへのloan", ol, "loan"),
                 ("その他", rest(p("total_assets"), nl, ml, ol, p("shares_of_affiliates")), "")],
                [("borrowing・bond", debt, "debt"), ("その他", rest(p("total_assets"), debt, p("net_assets")), ""), ("net assets", p("net_assets"), "eq")]),
        "NSC": ([("trading商品", s("asset_trading"), ""), ("有価証券担保貸付金", s("asset_securities_financing"), ""), ("現金・預金", s("asset_cash"), ""),
                 ("その他", rest(s("total_assets"), s("asset_trading"), s("asset_securities_financing"), s("asset_cash")), "")],
                [("trading商品", s("liability_trading"), ""), ("有価証券担保借入金", s("liability_securities_financing"), ""),
                 ("その他", rest(s("total_assets"), s("liability_trading"), s("liability_securities_financing"), nl, s("net_assets")), ""),
                 ("NHIからのloan", nl, "loan"), ("net assets", s("net_assets"), "eq")]),
        "NAM": ([("金銭の信託", m("asset_money_trust"), ""), ("有価証券", m("asset_securities"), ""),
                 ("その他", rest(m("total_assets"), m("asset_money_trust"), m("asset_securities")), "")],
                [("その他", rest(m("total_assets"), ml, m("net_assets")), ""), ("NHIからのloan", ml, "loan"), ("net assets", m("net_assets"), "eq")]),
    }
    for k, (l, r) in B.items():
        assert all(v >= 0 for _, v, _ in l + r), (y, k)
        assert abs(sum(v for _, v, _ in l) - sum(v for _, v, _ in r)) < .01, (y, k)
    return B


def bridge(e, y):
    """net assets：期首 + net income − dividend − buyback + その他 = 期末"""
    n = YEARS.index(y)
    op = D[e, "net_assets"][YEARS[n - 1]] if n else OPEN[e]
    ni, dv, bb = D[e, "net_income"][y], D[e, "dividend_paid"][y], D[e, "share_buyback"][y] if e == "NHI_parent" else 0
    cl = D[e, "net_assets"][y]
    return op, ni, dv, bb, cl - (op + ni - dv - bb), cl


def ratios(e, y):
    op, ni, *_, cl = bridge(e, y)
    return 100 * ni / ((op + cl) / 2), 100 * cl / D[e, "total_assets"][y]


def draw_bs(y):
    B, E = bs(y), network(y)[0]
    flow = lambda a, b, w: sum(e[3] for e in E if e[0] == a and e[1] == b and w in e[2])
    s = lambda i: D["NSC", i][y]
    fig, ax = plt.subplots(figsize=(13.4, 11.2)); ax.axis("off"); ax.set_xlim(0, 21.6); ax.set_ylim(0, 18.05)
    fig.subplots_adjust(.005, .005, .995, .995)
    FC = {"": "#F1F3F5", "loan": "#DCCFEA", "eq": "#BFE3D3", "debt": "#F3D3C6"}
    ax.text(10.8, 17.6, f"BSとPLのconnection  {y}（{int(y[2:])}年3月期、JPY bn）", ha="center", va="center", fontsize=18, weight="bold", color=INK)
    pos = {}

    def sheet(k, x, w, y0, h, mn):
        e = {"NHI": "NHI_parent"}.get(k, k)
        ax.text(x + w, y0 + h + .75, "NHI単体" if k == "NHI" else k, ha="center", va="center", fontsize=15, weight="bold", color=INK)
        ax.text(x + w / 2, y0 + h + .27, "assets", ha="center", va="center", fontsize=10.5, color="#5d6974")
        ax.text(x + 1.5 * w, y0 + h + .27, "liabilities・net assets", ha="center", va="center", fontsize=10.5, color="#5d6974")
        for side, cells in enumerate(B[k]):
            cells = [q for q in cells if q[1] >= .05]; tot = sum(q[1] for q in cells); top = y0 + h
            for l, v, t in cells:
                ch = mn + (h - mn * len(cells)) * v / tot
                ax.add_patch(Rectangle((x + side * w, top - ch), w, ch, fc=FC[t], ec=INK, lw=.8, zorder=3))
                ax.text(x + (side + .5) * w, top - ch / 2, f"{l}\n{v:,.1f}", ha="center", va="center", fontsize=10, color=INK, zorder=4, linespacing=1.15)
                pos[k, side, l] = (x + side * w, top - ch / 2, w); top -= ch
        op, ni, dv, bb, ot, cl = bridge(e, y); roe, eqr = ratios(e, y)
        ax.text(x, y0 - .2, f"net assets：期首 {op:,.1f}\n＋ net income {ni:,.1f} − dividend {dv:,.1f}" + (f" − buyback {bb:,.1f}" if bb else "") + f" {'＋' if ot >= -.05 else '−'} その他 {abs(ot):,.1f}\n= 期末 {cl:,.1f}",
                ha="left", va="top", fontsize=10.2, color=INK, linespacing=1.4)
        ax.text(x + 2 * w, y0 - .2, f"ROE {roe:.1f}%\n\nnet assets / assets {eqr:.1f}%" if k == "NHI" else f"ROE {roe:.1f}%", ha="right", va="top", fontsize=10.2, weight="bold", color=INK, linespacing=1.4)

    sheet("NSC", .3, 3.05, 10.95, 4.9, .74); sheet("NAM", .3, 3.05, 4.9, 3.1, .74); sheet("NHI", 11.4, 3.05, 2.6, 13.25, .8)
    ax.add_patch(FancyBboxPatch((.3, .75), 6.1, 1.5, boxstyle="round,pad=0,rounding_size=.15", fc="#EEF1F4", ec=INK, lw=.8, zorder=3))
    ax.text(3.35, 1.5, "other affiliates\n（海外のsubsidiaryなど。BSはn/a）", ha="center", va="center", fontsize=11, color=INK, zorder=4, linespacing=1.4)
    for yy, t in ((pos["NHI", 1, "borrowing・bond"][1], "bank\nmarket"), (pos["NHI", 1, "net assets"][1], "share-\nholder")):
        ax.add_patch(FancyBboxPatch((19.95, yy - .7), 1.45, 1.4, boxstyle="round,pad=0,rounding_size=.15", fc="#EEF1F4", ec=INK, lw=.8, zorder=3))
        ax.text(20.67, yy, t, ha="center", va="center", fontsize=11, weight="bold", color=INK, zorder=4)

    def link(a, b, col, txt, lab, ha="left", va="bottom"):
        mid = [9.0] if a[0] < 9 else []  # subsidiaryからのlineは、labelのために最初を水平にする
        ax.plot([a[0], *mid, b[0]], [a[1], *([a[1]] * len(mid)), b[1]], color=col, lw=3, zorder=2, solid_capstyle="round", solid_joinstyle="round")
        ax.text(*lab, txt, ha=ha, va=va, fontsize=10.2, color=INK, zorder=5, linespacing=1.25)
    P, G, X = COL["loan"], COL["div"], 6.4
    right = lambda *k: (pos[k][0] + pos[k][2], pos[k][1]); left = lambda *k: (pos[k][0], pos[k][1])
    sh = left("NHI", 0, "関係会社の株式")
    pct = lambda f, st: f"（{100 * f / st:.1f}%）"
    for k, dy in (("NSC", .5), ("NAM", 0)):
        fl = s("interest_paid_to_NHI") if k == "NSC" else flow("NAM", "NHI", "interest")
        if (k, 1, "NHIからのloan") in pos:
            a = right(k, 1, "NHIからのloan"); st = next(v for l, v, _ in B[k][1] if l == "NHIからのloan")
            link(a, left("NHI", 0, f"{k}へのloan"), P, f"loan {st:,.1f}\ninterest {fl:,.1f}{pct(fl, st)}", (X + .15, a[1] + .12))
        a = right(k, 1, "net assets"); dv = D[k, "dividend_paid"][y]
        link(a, (sh[0], sh[1] + dy), G, f"100% hold\ndividend {dv:,.1f}", (X + .15, a[1] - .12), va="top")
    ol = next(v for l, v, _ in B["NHI"][0] if l.startswith("other")); oi = flow("other", "NHI", "interest")
    link((X, 1.3), left("NHI", 0, "other affiliatesへのloan"), P, f"loan {ol:,.1f}\ninterest {oi:,.1f}{pct(oi, ol)}", (X + .15, 1.18), va="top")
    link((X, 1.85), (sh[0], sh[1] - .5), G, f"dividend {flow('other', 'NHI', 'dividend'):,.1f}", (X + .15, 1.97), va="bottom")
    a = right("NHI", 1, "borrowing・bond"); st = B["NHI"][1][0][1]; f = D["NHI_parent", "interest_expense"][y]
    link(a, (19.95, a[1]), COL["cost"], f"interest\n{f:,.1f}\n{pct(f, st)}", (18.75, a[1] + .15), "center")
    a = right("NHI", 1, "net assets"); f = flow("NHI", "shareholder", "dividend")
    link(a, (19.95, a[1]), G, f"dividend\nbuyback\n{f:,.1f}", (18.75, a[1] + .15), "center")
    c = lambda i: D["NHI_consolidated", i][y]
    ax.text(11.4, .55, f"NHI連結：assets {c('total_assets'):,.1f}、equity {c('total_equity'):,.1f}、net income {c('net_income'):,.1f}", ha="left", va="center", fontsize=11, color=INK)
    ax.text(.3, .3, "purple = NHIのloan　green = net assetsと株式　%はinterest / 期末残高", ha="left", va="center", fontsize=10, color="#5d6974")
    fig.savefig(ROOT / f"figures/bs_{y}.png", dpi=110, facecolor="white")
    fig.savefig(ROOT / f"figures/bs_{y}.svg", facecolor="white", metadata={"Date": None})
    plt.close(fig)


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
    with open(ROOT / "data/edges.csv", "w", newline="", encoding="utf-8") as fh, open(ROOT / "data/income_detail.csv", "w", newline="", encoding="utf-8") as fd:
        w, d = csv.writer(fh, lineterminator="\n"), csv.writer(fd, lineterminator="\n")
        w.writerow(["year", "from", "to", "flow", "JPY_bn", "type"]); d.writerow(["year", "company", "direction", "counterparty", "item", "JPY_bn"])
        for y in YEARS:
            w.writerows([y, a, b, l.replace("\n", " "), f"{v:.3f}", k] for a, b, l, v, k in network(y)[0])
            for k, (i, o, _) in income(y).items():
                d.writerows([y, k, "in", a, l, f"{v:.3f}"] for a, l, v, _ in i)
                d.writerows([y, k, "out", a, l, f"{v:.3f}"] for a, l, v, _ in o)
            draw(y); draw_bs(y)
    s = (ROOT / "README.md").read_text(encoding="utf-8")
    P = lambda i, y: D["NHI_parent", i][y]
    loans = lambda y: P("short_term_loans_made", y) + P("long_term_loans_to_affiliates", y)
    debt = lambda y: P("short_term_borrowings", y) + P("long_term_borrowings", y) + P("bonds", y) + P("bonds_due_within_1y", y)
    rt = [(f"ROE {n}", [ratios(e, y)[0] for y in YEARS]) for n, e in (("NHI単体", "NHI_parent"), ("NSC", "NSC"), ("NAM", "NAM"))]
    rt += [(f"net assets / assets {n}", [ratios(e, y)[1] for y in YEARS]) for n, e in (("NHI単体", "NHI_parent"), ("NSC", "NSC"), ("NAM", "NAM"))]
    rt += [("NHI単体：receiveするinterest / loan残高", [100 * P("loan_interest_from_affiliates", y) / loans(y) for y in YEARS]),
           ("NHI単体：payするinterest / borrowing・bond残高", [100 * P("interest_expense", y) / debt(y) for y in YEARS]),
           ("NAM：金銭の信託 / net assets", [100 * D["NAM", "asset_money_trust"][y] / D["NAM", "net_assets"][y] for y in YEARS])]
    x, z = "<!-- RATIO -->", "<!-- /RATIO -->"
    s = s[: s.index(x) + len(x)] + "\n" + table(rt).replace("| JPY bn |", "| % |", 1) + "\n" + s[s.index(z):]
    for e, tag in {"NHI_consolidated": "CONS", "NHI_parent": "PARENT", "NSC": "NSC", "NAM": "NAM"}.items():
        a, b = f"<!-- {tag} -->", f"<!-- /{tag} -->"
        v = table([(i.replace("_", " "), [D[e, i][y] for y in YEARS]) for (x, i) in D if x == e])
        s = s[: s.index(a) + len(a)] + "\n" + v + "\n" + s[s.index(b):]
    (ROOT / "README.md").write_text(s, encoding="utf-8")


main()
