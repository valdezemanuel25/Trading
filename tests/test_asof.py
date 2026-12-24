import csv
import gzip
import os

from tjlbt import asof


class Api:
    """B was one company until June 5, then a second one that had traded as GOLD before."""
    d = "x"
    old = {f"2024-06-{d:02d}": 50.0 + d for d in range(3, 6)}
    new = {f"2024-06-{d:02d}": 20.0 + d for d in range(3, 11)}

    def _req(self, how, url, q):
        got = {}
        for s in q["symbols"].split(","):
            if s == "GOLD":
                px = {d: c for d, c in self.new.items() if d <= "2024-06-05"}
            elif q["asof"] == "-":
                px = {**self.new, **self.old}
            else:
                px = self.new if q["asof"] > "2024-06-05" else self.old
            got[s] = [{"t": d + "T04:00:00Z", "o": c, "h": c, "l": c, "c": c, "v": 5} for d, c in sorted(px.items()) if d <= q["end"]]
        return {"bars": got}


def test_a_ticker_with_two_companies_gives_two_listings():
    days = [f"2024-06-{d:02d}" for d in range(3, 11)]
    got = {r["id"]: (r["first"], r["last"]) for r in asof.fetch_listings(Api(), ["B", "GOLD"], days, "2024-06-10")}
    assert got == {"B": ("2024-06-06", "2024-06-10"), "B~2": ("2024-06-03", "2024-06-05"), "GOLD": ("2024-06-03", "2024-06-05")}


def _write(root, lid, close, vol, raw=None, days=25):
    os.makedirs(os.path.join(root, "daily2"), exist_ok=True)
    with gzip.open(os.path.join(root, "daily2", lid + ".csv.gz"), "wt", newline="") as f:
        csv.writer(f).writerows([f"2024-03-{d:02d}", close, close, close, close, vol, raw or close] for d in range(1, days + 1))


def test_ranking_uses_the_prices_and_companies_of_the_time(tmp_path):
    root = str(tmp_path)
    _write(root, "AAA", 10, 9e6)
    _write(root, "AAB", 11, 2e6)                   # the same company's other share class
    _write(root, "SPLT", 1, 40e6, raw=10)          # $10 then, $1 after a later split; 4M shares a day then
    _write(root, "PENY", 100, 2e6, raw=4)          # $4 then: a later reverse split makes it look like $100
    _write(root, "DEAD", 50, 3e6, days=22)
    _write(root, "FND", 50, 9e6)
    lst = [{"id": t, "ticker": t, "first": "2024-03-01", "last": "2024-03-25"} for t in ("AAA", "AAB", "SPLT", "PENY", "DEAD", "FND")]
    info = {r["id"]: {"name": r["id"], "lei": "", "stock": r["id"] != "FND"} for r in lst}
    info["AAA"]["lei"] = info["AAB"]["lei"] = "L" * 20
    rk = asof.rankings(root, lst, info, ["2024-03-22", "2024-03-25"])
    assert [x[0] for x in rk["2024-03-22"]] == ["DEAD", "AAA", "SPLT"]
    assert [x[0] for x in rk["2024-03-25"]] == ["AAA", "SPLT"]


def test_every_added_name_has_one_group():
    from tjlbt import asof_groups
    names = [t for v in asof_groups.GROUPS.values() for t in v]
    assert len(names) == len(set(names))
