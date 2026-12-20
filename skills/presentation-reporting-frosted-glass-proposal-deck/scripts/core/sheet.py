"""Quote sheet: a small spreadsheet plan (cells, live formulas, cached values) and a CSV text.

The local writer turns the plan into quote.xlsx. Formulas mirror the decimal arithmetic of
pricing.py, so the sheet recalculates to the same figures when a quantity or price is edited.
"""

from __future__ import annotations

from .i18n import fmt_date, lab


def _s(text, style="text"):
    return {"k": "s", "v": str(text), "st": style}


def _n(text, style):
    return {"k": "n", "v": str(text), "st": style}


def _f(formula, cached, style):
    return {"k": "f", "f": formula, "v": str(cached), "st": style}


def build_sheet(model: dict, quote: dict, lang: str) -> dict:
    places = quote["places"]
    p = model["proposal"]
    rows = [
        [_s(lab("quote_title", lang) % p["reference"] if p["reference"] else p["title"], "title")],
        [_s("%s  →  %s" % (model["studio"]["name"], model["client"]["name"]), "muted")],
        [_s("%s: %s    %s: %s    %s" % (lab("date", lang), fmt_date(p["dateObj"], lang), lab("valid_until", lang),
                                         fmt_date(p["validObj"], lang), quote["currency"]), "muted")],
        [],
        [_s(lab(k, lang), "head") for k in ("th_no", "th_item", "th_qty", "th_unit", "th_price", "th_amount")],
    ]
    first = len(rows) + 1
    for item in quote["items"]:
        r = len(rows) + 1
        name = item["name"] if not item["detail"] else "%s — %s" % (item["name"], item["detail"])
        rows.append([_n(item["no"], "int"), _s(name), _n(item["qty"], "qty"), _s(item["unit"]),
                     _n(item["unitPrice"], "money"),
                     _f("ROUND(C%d*E%d,%d)" % (r, r, places), item["amount"], "money")])
    last = len(rows)
    sub_r = len(rows) + 1
    rows.append([None, None, None, None, _s(lab("subtotal", lang), "label"),
                 _f("SUM(F%d:F%d)" % (first, last), quote["subtotal"], "money")])
    net_ref = "F%d" % sub_r
    if quote["discount"]:
        d = quote["discount"]
        r = len(rows) + 1
        if d["percent"]:
            rows.append([None, None, None, _n(d["percent"], "qty"), _s("%s (%s%%)" % (d["label"], d["percent"]), "label"),
                         _f("-ROUND(F%d*D%d/100,%d)" % (sub_r, r, places), "-" + d["amount"], "money")])
        else:
            rows.append([None, None, None, None, _s(d["label"], "label"), _n("-" + d["amount"], "money")])
        r2 = len(rows) + 1
        rows.append([None, None, None, None, _s(lab("after_discount", lang), "label"),
                     _f("F%d+F%d" % (sub_r, r), quote["net"], "money")])
        net_ref = "F%d" % r2
    total_formula = net_ref
    if quote["tax"]:
        t = quote["tax"]
        r = len(rows) + 1
        rows.append([None, None, None, _n(t["rate"], "qty"), _s("%s (%s%%)" % (t["label"], t["rate"]), "label"),
                     _f("ROUND(%s*D%d/100,%d)" % (net_ref, r, places), t["amount"], "money")])
        total_formula = "%s+F%d" % (net_ref, r)
    total_r = len(rows) + 1
    rows.append([None, None, None, None, _s(lab("total", lang), "labelB"), _f(total_formula, quote["total"], "moneyB")])
    if quote["payment"]:
        rows.append([])
        rows.append([None, _s(lab("payment_schedule", lang), "head"), None, _s("%", "head"), None,
                     _s(lab("th_amount", lang), "head")])
        start = len(rows) + 1
        for i, pay in enumerate(quote["payment"]):
            r = len(rows) + 1
            label = pay["label"] if not pay["when"] else "%s — %s" % (pay["label"], pay["when"])
            if i == len(quote["payment"]) - 1 and i > 0:
                formula = "F%d-SUM(F%d:F%d)" % (total_r, start, r - 1)
            else:
                formula = "ROUND(F%d*D%d/100,%d)" % (total_r, r, places)
            rows.append([None, _s(label), None, _n(pay["percent"], "qty"), None, _f(formula, pay["amount"], "money")])
    rows.append([])
    rows.append([None, _s(lab("prices_note", lang) % (model["studio"]["name"], fmt_date(p["validObj"], lang)), "muted")])
    if not quote["tax"]:
        rows.append([None, _s(lab("tax_excluded", lang), "muted")])
    return {"name": lab("sheet_quote", lang), "cols": [7, 58, 10, 12, 26, 18], "rows": rows, "headerRow": 5,
            "moneyFormat": "#,##0" + ("." + "0" * places if places else ""), "totalCell": "F%d" % total_r,
            "firstItemRow": first, "lastItemRow": last}


def _csv_cell(text: str) -> str:
    text = str(text)
    if text[:1] in ("=", "+", "@") or (text[:1] == "-" and not text[1:].replace(".", "").isdigit()):
        text = "'" + text
    if any(ch in text for ch in ',"\n\r'):
        return '"' + text.replace('"', '""') + '"'
    return text


def build_csv(quote: dict, lang: str) -> str:
    out = [[lab(k, lang) for k in ("th_no", "th_item", "th_qty", "th_unit", "th_price", "th_amount")]]
    for item in quote["items"]:
        name = item["name"] if not item["detail"] else "%s — %s" % (item["name"], item["detail"])
        out.append([item["no"], name, item["qty"], item["unit"], item["unitPrice"], item["amount"]])
    out.append(["", lab("subtotal", lang), "", "", "", quote["subtotal"]])
    if quote["discount"]:
        d = quote["discount"]
        label = "%s (%s%%)" % (d["label"], d["percent"]) if d["percent"] else d["label"]
        out.append(["", label, "", "", "", "-" + d["amount"]])
        out.append(["", lab("after_discount", lang), "", "", "", quote["net"]])
    if quote["tax"]:
        t = quote["tax"]
        out.append(["", "%s (%s%%)" % (t["label"], t["rate"]), "", "", "", t["amount"]])
    out.append(["", "%s (%s)" % (lab("total", lang), quote["currency"]), "", "", "", quote["total"]])
    for pay in quote["payment"]:
        out.append(["", "%s: %s" % (lab("payment_schedule", lang), pay["label"]), pay["percent"] + "%", "", "",
                    pay["amount"]])
    return "\r\n".join(",".join(_csv_cell(c) for c in row) for row in out) + "\r\n"
