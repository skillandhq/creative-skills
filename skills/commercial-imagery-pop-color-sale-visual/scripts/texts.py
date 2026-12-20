"""Customer-facing copy, sale rules markdown and calculation verification reports."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pricing import MARKETS, Problems, clock_text, day_text, format_money, range_text

BASIS_NOTE = {
    "en": {
        "prior_price": "Struck prices are the regular prices we charged before the sale.",
        "msrp": "Struck prices are manufacturer recommended retail prices.",
        "lowest_30_days": "Struck prices are the lowest price of the 30 days before the reduction.",
        "lowest_7_days": "Struck prices are the lowest transaction price of the 7 days before the sale.",
        "mixed": "Struck prices are verified reference prices; see the item table below.",
    },
    "zh": {
        "prior_price": "划线价为活动前的实际销售价，具体依据见下表。",
        "msrp": "划线价为厂商建议零售价。",
        "lowest_30_days": "划线价为降价前 30 天内的最低价。",
        "lowest_7_days": "划线价为活动前 7 日内最低成交价。",
        "mixed": "划线价均为已核实的参考价，依据见下表。",
    },
}


def was_label(market: str, basis_type: str, lang: str) -> str:
    if lang == "zh":
        return {"msrp": "建议零售价", "lowest_30_days": "30天最低价"}.get(basis_type, "原价")
    if market == "EU" or basis_type == "lowest_30_days":
        return "30-day low"
    if basis_type == "msrp":
        return "RRP"
    return "Was"


def parse_dt(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M")


class Copy:
    """Display strings built strictly from the computed campaign."""

    def __init__(self, campaign: dict, lang: str) -> None:
        self.c = campaign
        self.lang = lang
        self.zh = lang == "zh"
        self.cur = campaign["currency"]
        self.market = campaign["market"]
        self.m = MARKETS[self.market]
        self.start = parse_dt(campaign["time"]["start_local"])
        self.end = parse_dt(campaign["time"]["end_local"])

    def money(self, val: str, *, short: bool = False) -> str:
        return format_money(Decimal(val), self.cur, short=short)

    def badge(self, item: dict) -> str:
        kind = item["offer_type"]
        if kind == "bogo":
            return "买一送一" if self.zh else "BUY 1 GET 1"
        if kind == "second_half":
            return "第2件半价" if self.zh else "2ND HALF OFF"
        if not item["shows_was"]:
            return "活动价" if self.zh else "SALE PRICE"
        if kind == "amount_off":
            amt = self.money(item["saving"], short=True)
            return ("立减" + amt) if self.zh else ("SAVE " + amt)
        if kind == "fixed_price":
            amt = self.money(item["saving"], short=True)
            return ("省" + amt) if self.zh else ("SAVE " + amt)
        if self.zh:
            return "%s折" % item["zhe_ceil"]
        return "%d%% OFF" % item["rate_floor"]

    def hero_burst(self, hero: dict) -> tuple[str, str]:
        """Short kicker + big value for the Pop Color Block flash burst tile."""
        kind = hero["offer_type"]
        if kind == "bogo":
            return ("限时特惠", "买一送一") if self.zh else ("FLASH OFFER", "BUY 1 GET 1")
        if kind == "second_half":
            return ("限时特惠", "第2件半价") if self.zh else ("FLASH OFFER", "2ND HALF OFF")
        if hero["shows_was"]:
            if kind in ("percent", "zhe"):
                if self.zh:
                    return ("限时直降", "%s折" % hero["zhe_ceil"])
                return ("FLASH DEAL", "%d%% OFF" % hero["rate_floor"])
            amt = self.money(hero["saving"], short=True)
            if self.zh:
                return ("直降立减", amt)
            return ("SAVE NOW", amt)
        return ("活动价", self.money(hero["sale"], short=True)) if self.zh else ("SALE PRICE", self.money(hero["sale"], short=True))

    def limit_line(self, item: dict) -> str:
        parts = []
        if item.get("limit_per_customer"):
            n = item["limit_per_customer"]
            parts.append("限购%d件" % n if self.zh else "Limit %d" % n)
        if item.get("member_only"):
            parts.append("会员专享" if self.zh else "Members only")
        if item.get("note"):
            parts.append(item["note"])
        return " · ".join(parts)

    def item_view(self, item: dict) -> dict:
        return {
            "id": item["id"],
            "name": item["name"],
            "unit": item.get("unit", ""),
            "price_short": self.money(item["sale"], short=True),
            "price_full": self.money(item["sale"]),
            "was_full": self.money(item["regular"]) if item["shows_was"] and item["regular"] else "",
            "was_label": was_label(self.market, item["price_basis_type"], self.lang) if item["shows_was"] else "",
            "shows_was": item["shows_was"],
            "badge": self.badge(item),
            "limit": self.limit_line(item),
            "member_only": item.get("member_only", False),
            "multibuy": item["offer_type"] in ("bogo", "second_half"),
        }

    def date_range(self) -> str:
        return range_text(self.start.date(), self.end.date(), self.m["dates"], self.lang)

    def end_line(self) -> str:
        tz = self.c["time"]["label"] or self.c["time"]["utc_offset"]
        day = day_text(self.end.date(), self.m["dates"], self.lang, weekday=True)
        tm = clock_text(self.end, self.m["clock"])
        if self.zh:
            return "截止 %s %s（%s）" % (day, tm, tz)
        return "Ends %s %s %s" % (day, tm, tz)

    def spend_save_line(self) -> str:
        if not self.c["spend_save"]:
            return ""
        r = self.c["spend_save"][0]
        thr = self.money(r["threshold"], short=True)
        amt = self.money(r["amount"], short=True)
        if self.zh:
            prefix = "每满" if r["mode"] == "every" else "满"
            text = "%s %s 减 %s" % (prefix, thr, amt)
            if r.get("cap"):
                text += "（封顶 %s）" % self.money(r["cap"], short=True)
            return text
        prefix = "Every" if r["mode"] == "every" else "Spend"
        text = "%s %s, save %s" % (prefix, thr, amt)
        if r.get("cap"):
            text += " (up to %s)" % self.money(r["cap"], short=True)
        return text

    def coupon_line(self) -> str:
        if not self.c["coupons"]:
            return ""
        cp = self.c["coupons"][0]
        if cp["percent"] is not None:
            val = ("%s%% OFF" % cp["percent"]) if not self.zh else ("%s%% 券" % cp["percent"])
        else:
            val = self.money(cp["amount"], short=True)
            val = ("减 %s" % val) if self.zh else ("%s off" % val)
        thr = Decimal(cp["threshold"])
        if self.zh:
            cond = ("满 %s 可用" % self.money(cp["threshold"], short=True)) if thr > 0 else "无门槛"
            return "券码 %s：%s%s" % (cp["code"], cond, val)
        cond = ("on %s+" % self.money(cp["threshold"], short=True)) if thr > 0 else "any order"
        return "Code %s: %s %s" % (cp["code"], val, cond)

    def stacking_line(self) -> str:
        if not (self.c["spend_save"] and self.c["coupons"]):
            return ""
        if self.c["coupon_with_spend_save"]:
            return "满减与优惠券可叠加使用。" if self.zh else "Coupon stacks with spend-and-save."
        return "满减与优惠券不可叠加，结算取更优。" if self.zh else "Coupon cannot combine with spend-and-save."

    def cta_line(self) -> str:
        if self.c["cta"]:
            return self.c["cta"]
        if self.c["contact"]:
            return ("咨询与门店：%s" % self.c["contact"]) if self.zh else ("Shop & rules: %s" % self.c["contact"])
        return "门店及线上同步发售" if self.zh else "In store & online while live"

    def basis_summary(self) -> str:
        types = {item["price_basis_type"] for item in self.c["items"] if item["shows_was"]}
        if not types:
            return ""
        key = next(iter(types)) if len(types) == 1 else "mixed"
        return BASIS_NOTE[self.lang][key]

    def fine_print(self) -> str:
        parts = [self.end_line()]
        stk = self.stacking_line()
        if stk:
            parts.append(stk.rstrip("。."))
        if self.c["excluded"]:
            ex = ("、".join(self.c["excluded"])) if self.zh else (", ".join(self.c["excluded"]))
            parts.append(("不参与：%s" % ex) if self.zh else ("Excludes: %s" % ex))
        bs = self.basis_summary()
        if bs:
            parts.append(bs.rstrip("。."))
        return ("；".join(parts) + "。") if self.zh else (". ".join(parts) + ".")


def render_rules_md(campaign: dict, lang: str) -> str:
    """Full campaign rules document in English or Simplified Chinese."""
    cp = Copy(campaign, lang)
    t = campaign["time"]
    tz = "%s (%s)" % (t["label"], t["utc_offset"]) if t["label"] else t["utc_offset"]
    ex = campaign["example"]

    if lang == "zh":
        lines = [
            "# %s — %s 活动规则" % (campaign["store_name"], campaign["event_name"]),
            "",
            "- **活动时间：** %s 至 %s，时区 %s（共 %d 个日历日）。" % (
                t["start_local"].replace("T", " "), t["end_local"].replace("T", " "), tz, t["calendar_days"]),
            "- **适用范围：** %s。" % ("仅限会员" if campaign["audience"] == "members" else "全体顾客"),
            "- **计价与尾数：** 币种 %s，尾数规则 `%s`（步长 %s）。" % (
                campaign["currency"], campaign["rounding"]["mode"], campaign["rounding"]["unit"]),
            "",
            "## 活动商品与价格核对",
            "",
            "| 商品 | 优惠说明 | 划线原价 | 活动价 | 限购/备注 | 原价依据 |",
            "|---|---|---|---|---|---|",
        ]
        for item in campaign["items"]:
            v = cp.item_view(item)
            was = ("%s %s" % (v["was_label"], v["was_full"])) if v["shows_was"] else "不显示（原价未核实）"
            basis = item["price_basis"] if v["shows_was"] else "—"
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                v["name"], v["badge"], was, v["price_full"], v["limit"] or "—", basis))
        lines.append("")
        if campaign["spend_save"] or campaign["coupons"]:
            lines.append("## 满减与优惠券")
            lines.append("")
            if campaign["spend_save"]:
                lines.append("- **满减：** %s。" % cp.spend_save_line())
            if campaign["coupons"]:
                c0 = campaign["coupons"][0]
                lines.append("- **优惠券：** %s%s。" % (cp.coupon_line(), "（%s）" % c0["scope"] if c0["scope"] else ""))
            if cp.stacking_line():
                lines.append("- **叠加规则：** %s" % cp.stacking_line())
            lines.append("")
        lines.append("## 示例订单结算")
        lines.append("")
        for ln in ex["lines"]:
            lines.append("- %s × %d：%s" % (ln["name"], ln["qty"], cp.money(ln["total"])))
        lines.append("- **商品折后小计：** %s" % cp.money(ex["subtotal"]))
        best = ex["paths"][ex["best"]]
        lines.append("- **满减优惠：** -%s；**优惠券优惠：** -%s" % (cp.money(best["spend_save"]), cp.money(best["coupon"])))
        lines.append("- **最终应付：** **%s**" % cp.money(best["total"]))
        lines.append("")
        if campaign["excluded"]:
            lines.append("- **不参与商品：** %s。" % "、".join(campaign["excluded"]))
        if campaign["refund_policy"]:
            lines.append("- **退换说明：** %s" % campaign["refund_policy"])
        if campaign["contact"]:
            lines.append("- **联系方式：** %s" % campaign["contact"])
        return "\n".join(lines).strip() + "\n"

    title_suffix = "Rules" if campaign["event_name"].lower().endswith("sale") else "Sale Rules"
    lines = [
        "# %s — %s %s" % (campaign["store_name"], campaign["event_name"], title_suffix),
        "",
        "- **Sale window:** %s to %s, time zone %s (%d calendar days)." % (
            t["start_local"].replace("T", " "), t["end_local"].replace("T", " "), tz, t["calendar_days"]),
        "- **Eligibility:** %s." % ("Members only" if campaign["audience"] == "members" else "All customers"),
        "- **Currency & rounding:** %s, rounding `%s` to %s." % (
            campaign["currency"], campaign["rounding"]["mode"], campaign["rounding"]["unit"]),
        "",
        "## Items & Verified Prices",
        "",
        "| Item | Offer | Struck price | Sale price | Limits / notes | Reference price basis |",
        "|---|---|---|---|---|---|",
    ]
    for item in campaign["items"]:
        v = cp.item_view(item)
        was = ("%s %s" % (v["was_label"], v["was_full"])) if v["shows_was"] else "Not shown (unverified)"
        basis = item["price_basis"] if v["shows_was"] else "—"
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            v["name"], v["badge"], was, v["price_full"], v["limit"] or "—", basis))
    lines.append("")
    if campaign["spend_save"] or campaign["coupons"]:
        lines.append("## Spend-and-Save & Coupons")
        lines.append("")
        if campaign["spend_save"]:
            lines.append("- **Spend-and-save:** %s." % cp.spend_save_line())
        if campaign["coupons"]:
            c0 = campaign["coupons"][0]
            lines.append("- **Coupon:** %s%s." % (cp.coupon_line(), " (%s)" % c0["scope"] if c0["scope"] else ""))
        if cp.stacking_line():
            lines.append("- **Stacking:** %s" % cp.stacking_line())
        lines.append("")
    lines.append("## Worked Example Cart")
    lines.append("")
    for ln in ex["lines"]:
        lines.append("- %s x %d: %s" % (ln["name"], ln["qty"], cp.money(ln["total"])))
    lines.append("- **Discounted subtotal:** %s" % cp.money(ex["subtotal"]))
    best = ex["paths"][ex["best"]]
    lines.append("- **Spend-and-save off:** -%s; **Coupon off:** -%s" % (cp.money(best["spend_save"]), cp.money(best["coupon"])))
    lines.append("- **Final payable:** **%s**" % cp.money(best["total"]))
    lines.append("")
    if campaign["excluded"]:
        lines.append("- **Excluded:** %s." % ", ".join(campaign["excluded"]))
    if campaign["refund_policy"]:
        lines.append("- **Returns:** %s" % campaign["refund_policy"])
    if campaign["contact"]:
        lines.append("- **Contact:** %s" % campaign["contact"])
    return "\n".join(lines).strip() + "\n"


def render_problems_md(problems: Problems) -> str:
    lines = ["# Offer Verification Failed", "", "Fix every blocking issue below before rendering:", ""]
    for i, item in enumerate(problems.blocks, 1):
        lines.append("%d. **%s**: %s" % (i, item["field"], item["en"]))
    if problems.notes:
        lines += ["", "## Additional Notes", ""]
        for n in problems.notes:
            lines.append("- **%s**: %s" % (n["field"], n["en"]))
    return "\n".join(lines) + "\n"


def render_check_md(campaign: dict, problems: Problems, readback: dict | None = None, untraced: list[dict] | None = None) -> str:
    cur = campaign["currency"]
    lines = [
        "# Offer & Number Verification Report",
        "",
        "- Store: %s" % campaign["store_name"],
        "- Event: %s" % campaign["event_name"],
        "- Market / Currency: %s / %s" % (campaign["market"], cur),
        "- Window: %s to %s (%s)" % (campaign["time"]["start_local"], campaign["time"]["end_local"], campaign["time"]["utc_offset"]),
        "",
        "## Item Calculations",
        "",
        "| ID | Item | Regular | Verified | Offer | Computed Sale | Formula | Struck Shown |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in campaign["items"]:
        reg = format_money(Decimal(item["regular"]), cur) if item["regular"] else "—"
        sale = format_money(Decimal(item["sale"]), cur)
        lines.append("| %s | %s | %s | %s | %s | %s | `%s` | %s |" % (
            item["id"], item["name"], reg, "yes" if item["regular_verified"] else "no",
            item["offer_type"], sale, item["formula"], "yes" if item["shows_was"] else "no"))
    ex = campaign["example"]
    best = ex["paths"][ex["best"]]
    lines += [
        "",
        "## Worked Example Summary",
        "",
        "- Subtotal: %s" % format_money(Decimal(ex["subtotal"]), cur),
        "- Best path: %s -> Final payable %s" % (", ".join(best["uses"]) or "item offers only", format_money(Decimal(best["total"]), cur)),
    ]
    if problems.notes:
        lines += ["", "## Compliance Notes", ""]
        for n in problems.notes:
            lines.append("- **%s**: %s" % (n["field"], n["en"]))
    if readback is not None:
        lines += ["", "## Rendered Artwork Verification", ""]
        for fmt, info in readback.items():
            lines.append("- **%s**: %d prices checked, %s; layout issues: %d; contrast issues: %d (min %.2f:1)" % (
                fmt, info["price_count"], "all match" if info["prices_match"] else "MISMATCH",
                info["layout_issues"], info["contrast_issues"], info.get("min_contrast") or 0.0))
        if untraced:
            lines.append("- **Untraced numbers**: %d found (%s)" % (len(untraced), ", ".join(x["number"] for x in untraced)))
        else:
            lines.append("- **Number trace (`sk_numbers`)**: 0 untraced numbers across all rendered pieces.")
        if any(k in readback for k in ("poster-a4", "poster-a3")):
            lines += [
                "",
                "## Print Note (A4 / A3 PDF)",
                "",
                "- A4 PDF is 216 x 303 mm (210 x 297 mm trim + 3 mm bleed on all sides) with four-corner trim marks.",
                "- A3 PDF is 303 x 426 mm (297 x 420 mm trim + 3 mm bleed on all sides) with four-corner trim marks.",
                "- Headless Chrome exports RGB PDFs and converts variable fonts to vector Type 3 outlines; convert to CMYK and proof with your print shop before commercial press runs.",
            ]
    return "\n".join(lines) + "\n"
