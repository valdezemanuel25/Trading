"""Telegram push alerts: the 9:15 plan, breakouts not taken, entries, partials, stop moves, carries, closes, stop-outs,
problems, the end-of-day summary and check-mode results.

Setup (docs/tjl-bot.md, "Telegram alerts"): GitHub Actions secrets TELEGRAM_BOT_TOKEN (from @BotFather) and
TELEGRAM_CHAT_ID. Without them nothing is sent. An alert never stops or slows trading: a failed send is logged (with
the token masked) and dropped, and the same text is sent at most once per 10 minutes, so a repeating error can't flood
the phone.
"""
import os
import time
import urllib.parse
import urllib.request

API = "https://api.telegram.org"
PROBLEMS = {"error", "order error", "stop missing", "stop adopted", "stop restored", "entry failed", "unplanned carry",
            "partial skipped", "no entries", "closed outside", "stop resized"}


class Telegram:
    def __init__(self, token=None, chat_id=None, send=None, clock=time.monotonic, dedupe_sec=600, log=print):
        self.token = token if token is not None else os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.chat = chat_id if chat_id is not None else os.environ.get("TELEGRAM_CHAT_ID", "")
        self._send = send or self._post
        self.clock, self.dedupe, self.log = clock, dedupe_sec, log
        self.recent = {}

    @property
    def enabled(self):
        return bool(self.token and self.chat)

    def __call__(self, text):
        if not self.enabled or not text:
            return False
        now = self.clock()
        if text in self.recent and now - self.recent[text] < self.dedupe:
            return False
        self.recent[text] = now
        try:
            self._send(text)
            return True
        except Exception as e:   # noqa: BLE001  an alert must never stop trading
            self.log(f"telegram alert failed: {e!r}".replace(self.token, "***")[:300])
            return False

    def _post(self, text):
        data = urllib.parse.urlencode({"chat_id": self.chat, "text": text[:4000],
                                       "disable_web_page_preview": "true"}).encode()
        with urllib.request.urlopen(urllib.request.Request(f"{API}/bot{self.token}/sendMessage", data=data),
                                    timeout=10) as r:
            r.read()


def _ticker(rec):
    if rec.get("ticker"):
        return rec["ticker"]
    parts = str(rec.get("trade", "")).split("-")
    return parts[-2] if len(parts) >= 2 else "?"


def message(kind, rec):
    """The phone text for one engine event, or None for events that only belong in the log."""
    tk = _ticker(rec)
    if kind == "plan":
        names = rec.get("final") or []
        if not names:
            return f"📋 TJL 9:15 plan: SPY {rec.get('spy')}. No names yet; re-checking every 5 min until 12:00 ET."
        return f"📋 TJL 9:15 plan: SPY {rec.get('spy')}. Watching for breakouts: {', '.join(names)}."
    if kind == "recheck":
        return f"📋 TJL re-check: now watching {', '.join(rec.get('added') or [])} (passed the morning rules after the open)."
    if kind == "setup not taken":
        return f"👀 {tk} broke out but was not taken: {rec.get('why')}"
    if kind == "entry":
        tag = ", outside SPY rule" if rec.get("outside_spy_rule") else ""
        return (f"🟢 BUY {tk} ({rec.get('grade')}{tag}): {rec.get('qty')} @ {rec.get('fill')}, stop {rec.get('stop')}, "
                f"risk ${rec.get('risk')}")
    if kind == "partial":
        return f"💰 PARTIAL {tk}: sold {rec.get('qty')} @ {rec.get('fill')} (target {rec.get('target')})"
    if kind == "move stop":
        return f"🔒 STOP {tk}: {rec.get('frm')} → {rec.get('to')} ({rec.get('why')})"
    if kind == "carry":
        return f"🌙 CARRY {tk} overnight: {rec.get('qty')} sh, stop {rec.get('stop')}"
    if kind == "close":
        return f"🔴 CLOSE {tk}: {rec.get('reason')} ({rec.get('why')})"
    if kind == "closed":
        if rec.get("by") != "broker":
            return None   # the bot's own close was already announced by "close"
        return f"🛑 STOPPED OUT {tk} at Alpaca ({rec.get('reason')})"
    if kind == "kill":
        return f"⛔ KILL: {rec.get('why')}"
    if kind in PROBLEMS:
        detail = rec.get("error") or rec.get("why") or rec.get("status") or ""
        where = f" {tk}" if rec.get("trade") or rec.get("ticker") else (f" ({rec['where']})" if rec.get("where") else "")
        return f"⚠️ {kind}{where}: {str(detail)[:300]}"
    return None
