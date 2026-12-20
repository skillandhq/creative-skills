"""Human-readable audit report (Markdown) built from the audit dict."""

from __future__ import annotations


def _yes(flag) -> str:
    return "yes" if flag else "no"


def audit_markdown(audit: dict, meta: dict) -> str:
    pr = audit["pricing"]
    out = ["# Audit report — %s" % meta["title"], "",
           "- Language: `%s` · mood: `%s` · slides: %d (quote slides: %d)" % (
               meta["lang"], meta["mood"], meta["slideCount"], audit["deck"]["quoteSlides"]), "",
           "## Quote arithmetic (decimal, half-up)", "",
           "- Currency: %s · decimal places: %d · line items: %d" % (pr["currency"], pr["decimalPlaces"], pr["lineItems"]),
           "", "| # | Qty | Unit price | Amount |", "|---|---:|---:|---:|"]
    for line in pr["lines"]:
        out.append("| %d | %s | %s | %s |" % (line["no"], line["qty"], line["unitPrice"], line["amount"]))
    out += ["", "- Subtotal: %s" % pr["subtotal"], "- Discount: %s" % pr["discount"], "- After discount: %s" % pr["net"],
            "- Tax: %s" % pr["tax"], "- **Total: %s**" % pr["total"], ""]
    for check in pr["statedChecks"]:
        out.append("- Stated %s %s vs computed %s: %s" % (check["what"], check["stated"], check["computed"],
                                                          "match" if check["match"] else "MISMATCH"))
    out += ["- Payment instalments add up to the total: %s" % _yes(pr["paymentSumsToTotal"]),
            "- Every amount on the slides is a computed amount: %s" % _yes(pr["everyAmountShownIsComputed"]),
            "- Slides showing the total: %d" % pr["totalShownOnSlides"], "",
            "## Confirmations and permissions", ""]
    conf = audit["confirmations"]
    logo = audit["clientLogo"]
    out += ["- Prices and scope confirmed by the sender: %s" % _yes(conf["pricesAndScopeConfirmed"]),
            "- Client logo requested: %s · permission confirmed: %s · placed: %s" % (
                _yes(logo["requested"]), _yes(logo["authorized"]), _yes(logo["placed"])),
            "- Promise wording found: %d in %d texts (kept only when commitmentsApproved is true)" % (
                len(audit["promiseWording"]["found"]), audit["promiseWording"]["textsScanned"]),
            "- Figures with a source: %d of %d" % (audit["sources"]["withSource"], audit["sources"]["figures"]),
            "- Dates: proposal %s · valid until %s · order checked" % (audit["dates"]["proposal"],
                                                                      audit["dates"]["validUntil"]), "",
            "## Derived figures", ""]
    for row in audit["derived"]:
        out.append("- %s: %s (from %s)" % (row["what"], row["value"], row["from"]))
    out += ["", "## Contrast (WCAG 2 ratio, worst case under the brightest orb)", ""]
    for row in audit["contrast"]["pairs"]:
        out.append("- %s: %s (needs %s) %s" % (row["pair"], row["ratio"], row["need"], "pass" if row["pass"] else "FAIL"))
    out += ["", "## Notices", ""]
    if audit["warnings"]:
        for w in audit["warnings"]:
            out.append("- `%s` %s" % (w["code"], w["message"]))
    else:
        out.append("- none")
    out.append("")
    return "\n".join(out)
