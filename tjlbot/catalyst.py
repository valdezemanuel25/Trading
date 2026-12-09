"""Mechanical stand-in for the catalyst read (box 6). The manual routine had Claude judge it; unattended, the
bot classifies Alpaca/Benzinga headlines since the prior close. Claude's daily report re-reads the headlines
of every traded name and notes any disagreement (see docs/tjl-bot.md). Tagged "catalyst: auto" in Notes."""
import re

from tjl import config as C

# her ranking: earnings/guidance > M&A > FDA > index inclusion > sympathy > analyst upgrade > none
CLASSES = [
    ("Earnings/guidance", r"\bearnings\b|\bresults\b|\brevenue\b|\bguidance\b|\bquarter|\bq[1-4]\b|\beps\b|\boutlook\b|raises (its )?forecast"),
    ("M&A", r"acqui(re|res|sition)|\bmerger\b|\bto buy\b|takeover|buyout|deal to (buy|acquire)"),
    ("FDA", r"\bfda\b|approval|phase (1|2|3|i|ii|iii)\b"),
    ("Index inclusion", r"s&p 500|join(s|ing)? the .*index|added to the .*index"),
    ("Analyst upgrade", r"upgrade|price target|initiat(es|ed) .*(buy|overweight|outperform)"),
]
# "up on bad news" and denied rumors are traps: skip the name (doc: "denied rumor = skip")
TRAP = r"\boffering\b|dilut|\bprobe\b|investigat|subpoena|\bdenie[sd]\b|\bmiss(es|ed)?\b|(cuts?|lowers?) (its )?(guidance|outlook|forecast)|downgrade|lawsuit|\brecall\b|\bdelist"


def names_company(headline, ticker):
    """True if the headline names the company or its ticker. Company names match case-sensitively as whole words;
    an ambiguous ticker (NET, NOW, ...) counts only as "$NET" or after an exchange ("NYSE: NET")."""
    if not ticker:
        return True
    for name in C.COMPANY_NAMES.get(ticker, []):
        if re.search(rf"(?<![\w&]){re.escape(name)}(?![\w&-])", headline):
            return True
    t = re.escape(ticker)
    if re.search(rf"\${t}\b|\b(?:NYSE|NASDAQ|Nasdaq|NYSEARCA|AMEX)\s*:\s*{t}\b", headline):
        return True
    return ticker not in C.AMBIGUOUS_TICKERS and re.search(rf"(?<![\w$]){t}\b", headline) is not None


def classify(items, ticker=None):
    """items: Alpaca news dicts (headline, summary) tagged with ticker. Returns catalyst (bool), type, trap, headline.
    Only the headline is read, and only headlines that name the company or ticker count: a summary or a sector story
    that mentions "revenue" is not the company's catalyst (12-03 audit B3: NET got "Earnings/guidance" from an
    industry post-quantum letter). Without a ticker (old callers, tests) every headline counts."""
    best = None
    trap = None
    for it in items:
        head = it.get("headline", "") or ""
        if not names_company(head, ticker):
            continue
        text = head.lower()
        if re.search(TRAP, text):
            trap = trap or head
        for rank, (name, pat) in enumerate(CLASSES):
            if re.search(pat, text) and (best is None or rank < best[0]):
                best = (rank, name, head)
    if trap:
        return {"catalyst": False, "type": "None", "trap": True, "headline": trap}
    if best:
        return {"catalyst": True, "type": best[1], "trap": False, "headline": best[2]}
    if items:
        return {"catalyst": False, "type": "Other news", "trap": False, "headline": items[0].get("headline", "")}
    return {"catalyst": False, "type": "None", "trap": False, "headline": ""}
