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
    """company -> {"L": assets, "R": liabilities + net assets, "l": BSにひもづかないrevenue, "r": 同cost}
    BSのcellは (label, 残高, flowの名前, flow)。flowは生んだPL（assetsは＋がrevenue、liabilitiesは＋がcost）。"""
    p, s, m = ((lambda i, e=e: D[e, i][y]) for e in ("NHI_parent", "NSC", "NAM"))
    nl, ml = s("short_term_borrowing_from_NHI") + s("long_term_borrowing_from_NHI"), m("borrowing_from_NHI")
    ol = p("short_term_loans_made") + p("long_term_loans_to_affiliates") - nl - ml
    debt = p("short_term_borrowings") + p("long_term_borrowings") + p("bonds") + p("bonds_due_within_1y")
    si, mi, fee, sysfee = s("interest_paid_to_NHI"), m("interest_paid_to_NHI"), m("fee_paid_to_NSC"), s("system_fee_paid_to_NHI")
    non_op = p("ordinary_profit") - p("operating_revenue") + p("operating_expense")
    m_other = m("pretax_profit") - m("operating_profit") - m("dividend_received") - m("money_trust_pl") + mi
    B = {
        "NHI": {
            "L": [("NSCへのloan", nl, "interest", si), ("関係会社の株式", p("shares_of_affiliates"), "dividend", p("dividend_from_affiliates")),
                  ("NAMへのloan", ml, "interest", mi), ("other affiliatesへのloan", ol, "interest", p("loan_interest_from_affiliates") - si - mi),
                  ("その他（systemなど）", p("total_assets") - nl - ml - ol - p("shares_of_affiliates"), "利用料・rent", p("asset_usage_fee") + p("rent_income"))],
            "R": [("borrowing・bond", debt, "interest", p("interest_expense")), ("その他", p("total_assets") - debt - p("net_assets"), "", 0), ("net assets", p("net_assets"), "", 0)],
            "l": [("商標使用料・その他", p("trademark_fee") + p("other_revenue")), ("asset saleなど", p("extraordinary_gain") + non_op)],
            "r": [("人件費・IT・不動産など", p("operating_expense") - p("interest_expense")), ("tax・特別損失", p("income_tax") + p("extraordinary_loss"))]},
        "NSC": {
            "L": [("trading商品", s("asset_trading"), "trading", s("trading")),
                  ("担保貸付金・現金など", s("total_assets") - s("asset_trading"), "金融収益 ※", s("financial_revenue"))],
            "R": [("trading商品", s("liability_trading"), "左のtradingにnetで入る", 0),
                  ("担保借入金など", s("total_assets") - s("liability_trading") - nl - s("net_assets"), "金融費用 ※", s("financial_expense") - si),
                  ("NHIからのloan", nl, "interest", si), ("net assets", s("net_assets"), "", 0)],
            "l": [("client fee", s("commissions_received") - fee), ("NAMからのsales fee", fee)],
            "r": [("人件費", s("personnel")), ("NHIへのsystem利用料", sysfee), ("その他のcost", s("net_revenue") - s("operating_profit") - s("personnel") - sysfee),
                  ("tax・特別損益", s("operating_profit") - s("net_income"))]},
        "NAM": {
            "L": [("金銭の信託", m("asset_money_trust"), "P/L", m("money_trust_pl")), ("関係会社の株式", m("asset_shares_of_affiliates"), "dividend", m("dividend_received")),
                  ("その他（未収feeなど）", m("total_assets") - m("asset_money_trust") - m("asset_shares_of_affiliates"), "", 0)],
            "R": [("その他", m("total_assets") - ml - m("net_assets"), "", 0), ("NHIからのloan", ml, "interest", mi), ("net assets", m("net_assets"), "", 0)],
            "l": [("client fee", m("revenue"))],
            "r": [("NSCへのsales fee", fee), ("運用委託・他のsales fee", m("commissions_paid_total") - fee + m("research_expense")),
                  ("人件費・その他", m("operating_cost_total") + m("sga_total") - m("commissions_paid_total") - m("research_expense")),
                  ("tax・営業外など", m("pretax_profit") - m("net_income") - m_other)]},
    }
    for k, q in B.items():
        e = {"NHI": "NHI_parent"}.get(k, k)
        assert all(c[1] >= 0 for c in q["L"] + q["R"]) and all(v >= 0 for _, v in q["l"] + q["r"]), (y, k)
        assert abs(sum(c[1] for c in q["L"]) - sum(c[1] for c in q["R"])) < .01, (y, k)
        i, o = sum(c[3] for c in q["L"]) + sum(v for _, v in q["l"]), sum(c[3] for c in q["R"]) + sum(v for _, v in q["r"])
        assert abs(i - o - D[e, "net_income"][y]) < .01, (y, k, i - o)  # 全部のflowのsum = net income
        q["io"] = (i, o)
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
    fig, ax = plt.subplots(figsize=(13.8, 13.2)); ax.axis("off"); ax.set_xlim(0, 23); ax.set_ylim(0, 22)
    fig.subplots_adjust(.005, .005, .995, .995)
    FC = {"rev": "#D3E4F6", "cost": "#F8DBD0", "eq": "#C6E6D8", "": "#F3F4F6"}
    ax.text(11.5, 21.5, f"どのasset・liabilityがflowを生んだか  {y}（{int(y[2:])}年3月期、JPY bn）", ha="center", va="center", fontsize=18, weight="bold", color=INK)
    for x, c, t in ((.4, "rev", "revenueを生んだもの"), (5.2, "cost", "costを生んだもの"), (9.4, "", "flowを生まない、または小さいもの"), (15.6, "eq", "net assets")):
        ax.add_patch(Rectangle((x, 20.62), .55, .36, fc=FC[c], ec=INK, lw=.7)); ax.text(x + .7, 20.8, t, va="center", fontsize=11, color=INK)
    pos, W = {}, 3.75

    def sheet(k, x, y0, h, hb):
        """y0 = 下のpart（BSにひもづかないflow）の底、hb = そのheight、h = BSのheight"""
        q, e = B[k], {"NHI": "NHI_parent"}.get(k, k)
        op, ni, dv, bb, ot, cl = bridge(e, y); roe = ratios(e, y)[0]; top0 = y0 + hb + h
        ax.text(x + W, top0 + .78, "NHI単体" if k == "NHI" else k, ha="center", va="center", fontsize=16, weight="bold", color=INK)
        ax.text(x + W / 2, top0 + .26, "assets", ha="center", va="center", fontsize=11, color="#5d6974")
        ax.text(x + 1.5 * W, top0 + .26, "liabilities・net assets", ha="center", va="center", fontsize=11, color="#5d6974")
        for side, cells in enumerate((q["L"], q["R"])):
            cells = [c for c in cells if c[1] >= .05]; tot = sum(c[1] for c in cells); top, mn = top0, 1.16
            for l, v, fn, f in cells:
                ch = mn + (h - mn * len(cells)) * v / tot
                t = "eq" if l == "net assets" else "" if abs(f) < .05 else "rev" if (f > 0) == (side == 0) else "cost"
                ax.add_patch(Rectangle((x + side * W, top - ch), W, ch, fc=FC[t], ec=INK, lw=.9, zorder=3))
                cx, cy = x + (side + .5) * W, top - ch / 2
                if t == "eq":
                    f2, col = f"＋net income {ni:,.1f}\n−dividend{'・buyback' if bb else ''} {dv + bb:,.1f}", COL["div"]
                elif abs(f) >= .05:
                    f2, col = f"→ {fn} {'＋' if t == 'rev' else '−'}{abs(f):,.1f}（{100 * abs(f) / v:.1f}%）", COL[t]
                else:
                    f2, col = (f"（{fn}）" if fn else ""), "#5d6974"
                two = t == "eq"
                ax.text(cx, cy + (.32 if two else .22 if f2 else 0), f"{l}  {v:,.1f}", ha="center", va="center", fontsize=10, color=INK, zorder=4)
                if f2:
                    ax.text(cx, cy - .2, f2, ha="center", va="center", fontsize=10 if t else 9, weight="bold" if t else "normal", color=col, zorder=4, linespacing=1.15)
                pos[k, side, l] = (x + side * W, cy); top -= ch
        ax.add_patch(Rectangle((x, y0), 2 * W, hb, fc="white", ec=INK, lw=.9, ls=(0, (4, 3)), zorder=3))
        ax.text(x + W, y0 + hb - .27, "BSのitemにひもづかないflow", ha="center", va="center", fontsize=10, color="#5d6974", zorder=4)
        for side, (items, sg, c) in enumerate(((q["l"], "＋", "rev"), (q["r"], "−", "cost"))):
            for n, (l, v) in enumerate(items):
                ax.text(x + side * W + .2, y0 + hb - .72 - .43 * n, f"{l}", ha="left", va="center", fontsize=10, color=INK, zorder=4)
                ax.text(x + (side + 1) * W - .15, y0 + hb - .72 - .43 * n, f"{sg}{v:,.1f}", ha="right", va="center", fontsize=10, weight="bold", color=COL[c], zorder=4)
        i, o = q["io"]
        ax.text(x + W, y0 - .32, f"in {i:,.1f} − out {o:,.1f} = net income {ni:,.1f}　（ROE {roe:.1f}%）", ha="center", va="center", fontsize=11, weight="bold", color=INK)

    sheet("NSC", .3, 11.5, 5.3, 2.35); sheet("NAM", .3, 3.0, 4.15, 2.35); sheet("NHI", 12.0, 3.0, 14.65, 1.5)
    ax.add_patch(FancyBboxPatch((.3, .45), 2 * W, 1.45, boxstyle="round,pad=0,rounding_size=.15", fc=FC[""], ec=INK, lw=.8, zorder=3))
    ax.text(.3 + W, 1.18, "other affiliates\n（海外のsubsidiaryなど。BSはn/a）", ha="center", va="center", fontsize=11, color=INK, zorder=4, linespacing=1.4)
    NW = 12.0 + 2 * W
    for key, t in (("borrowing・bond", "bank\nmarket"), ("net assets", "share-\nholder")):
        yy = pos["NHI", 1, key][1]
        ax.add_patch(FancyBboxPatch((21.45, yy - .7), 1.4, 1.4, boxstyle="round,pad=0,rounding_size=.15", fc=FC[""], ec=INK, lw=.8, zorder=3))
        ax.text(22.15, yy, t, ha="center", va="center", fontsize=10.5, weight="bold", color=INK, zorder=4)
    X, M = .3 + 2 * W, 10.35

    def link(y1, y2, col, txt, above):
        ax.plot([X, M], [y1, y1], color=col, lw=2.6, zorder=2)
        ax.add_patch(FancyArrowPatch((M, y1), (11.95, y2), arrowstyle="-|>", mutation_scale=16, lw=2.6, color=col, shrinkA=0, shrinkB=0, zorder=2))
        ax.text(X + .12, y1 + (.1 if above else -.12), txt, ha="left", va="bottom" if above else "top", fontsize=10.3, color=INK)
    sh = pos["NHI", 0, "関係会社の株式"][1]
    for k, dy in (("NSC", .55), ("NAM", 0)):
        if (k, 1, "NHIからのloan") in pos:
            link(pos[k, 1, "NHIからのloan"][1], pos["NHI", 0, f"{k}へのloan"][1], COL["loan"], f"interest {D[k, 'interest_paid_to_NHI'][y]:,.1f}", True)
        cap = D["NSC", "dividend_paid_from_capital_surplus"][y] if k == "NSC" else 0
        link(pos[k, 1, "net assets"][1], sh + dy, COL["div"], f"dividend {D[k, 'dividend_paid'][y]:,.1f}" + (f"\n（うち{cap:.1f}はNHIの\nincomeに入らない）" if cap else ""), False)
    link(1.55, sh - .55, COL["div"], f"dividend {flow('other', 'NHI', 'dividend'):,.1f}", True)
    link(.8, pos["NHI", 0, "other affiliatesへのloan"][1], COL["loan"], f"interest {flow('other', 'NHI', 'interest'):,.1f}", False)
    for key, col, t in (("borrowing・bond", COL["cost"], f"interest\n{D['NHI_parent', 'interest_expense'][y]:,.1f}"), ("net assets", COL["div"], f"dividend\nbuyback\n{flow('NHI', 'shareholder', 'dividend'):,.1f}")):
        yy = pos["NHI", 1, key][1]
        ax.add_patch(FancyArrowPatch((NW + .05, yy), (21.4, yy), arrowstyle="-|>", mutation_scale=16, lw=2.6, color=col, shrinkA=0, shrinkB=0))
        ax.text((NW + 21.45) / 2, yy + .15, t, ha="center", va="bottom", fontsize=10.3, color=INK, linespacing=1.2)
    c = lambda i: D["NHI_consolidated", i][y]
    ax.text(12.0, 1.7, "%は flow / 期末残高。", ha="left", va="center", fontsize=10.5, color=INK)
    ax.text(12.0, 1.2, "※ 金融収益・金融費用にはtrading商品のinterestも入る（内訳はn/a）。", ha="left", va="center", fontsize=10.5, color=INK)
    ax.text(12.0, .7, f"NHI連結：assets {c('total_assets'):,.1f}、equity {c('total_equity'):,.1f}、net income {c('net_income'):,.1f}", ha="left", va="center", fontsize=10.5, color=INK)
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
