"""Offline test for ingestion/reconfirm_setting_rows.py and ci/check_setting_recheck_guard.py.

A row is re-dated only when its page still states the value for its sport; a readable page that no longer states it opens one
lead; an unreadable page is queued and changes nothing; rows that are not yet due, or have no page link, are untouched; and the
guard accepts exactly those changes."""
import os
import sys
import tempfile
sys.path.insert(0, "ingestion")
sys.path.insert(0, "ci")
import reconfirm_setting_rows as m  # noqa: E402
import check_setting_recheck_guard as g  # noqa: E402

page = m.base.page_text

# matching
assert m.page_url('Club home page (http://x.test/a.): "x"') == "http://x.test/a"
assert m.page_url("no link here") == ""
assert m.states("setting", "indoor", "Badminton", page(b"<p>Our indoor gym for badminton</p>"))
assert not m.states("setting", "indoor", "Badminton", page(b"Outdoor badminton courts"))
assert m.states("setting", "both", "Pickleball", page(b"7 indoor and 12 outdoor pickleball courts"))
assert not m.states("setting", "both", "Pickleball", page(b"12 outdoor pickleball courts"))
assert m.states("surface", "clay", "Tennis", page(b"Six clay tennis courts"))
assert not m.states("surface", "clay", "Padel", page(b"Six clay tennis courts"))
assert m.states("courts", "20", "Pickleball", page(b"Barnes: 20 pickleball courts"))
assert m.states("courts", "4", "Pickleball", page(b"Pickleball courts: 4 lit"))
assert not m.states("courts", "12", "Pickleball", page(b"Barnes: 20 pickleball courts"))
assert m.valid("courts", "2") and not m.valid("courts", "x") and not m.valid("setting", "indoors")


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


SETTING = ("venue_id,lat,lon,sport,setting,evidence,verified_on\n"
           'a1,1,1,Badminton,indoor,"Club page (https://x.test/a): ""indoor courts""",2026-10-01\n'
           'a2,1,1,Badminton,indoor,"Club page (https://x.test/b): ""open courts""",2026-10-01\n'
           'a3,1,1,Badminton,indoor,"Club page (https://x.test/a): ""indoor courts""",2026-11-25\n'
           'a4,1,1,Badminton,indoor,"no link here",2026-10-01\n')
SURFACE = ("venue_id,lat,lon,sport,surface,evidence,verified_on\n"
           's1,1,1,Tennis,clay,"Club (https://x.test/s): clay courts",2026-10-01\n')
COURTS = "venue_id,lat,lon,sport,courts,evidence,verified_on\n"
LEADS = "lead_id,name,city,sport,claim,source_type,source_url,status,next_step,noted_on,notes,directories_seen\n"
PAGES = {
    "https://x.test/a": ("ok", page(b"Club: indoor courts for badminton")),
    "https://x.test/b": ("ok", page(b"Club: outdoor badminton only")),
    "https://x.test/s": ("http 403", ""),
}

with tempfile.TemporaryDirectory() as d:
    paths = {k: os.path.join(d, k + ".csv") for k in ("setting", "surface", "courts", "leads", "queue")}
    write(paths["setting"], SETTING)
    write(paths["surface"], SURFACE)
    write(paths["courts"], COURTS)
    write(paths["leads"], LEADS)
    before = {k: read(paths[k]) for k in ("setting", "surface", "courts", "leads")}

    m.SEEDS = {"setting": paths["setting"], "surface": paths["surface"], "courts": paths["courts"]}
    m.LEADS, m.PAUSE = paths["leads"], 0
    m.FETCH = lambda url: PAGES.get(url, ("error x", ""))
    sys.argv = ["x", "--today", "2026-12-01", "--queue", paths["queue"]]
    m.main()

    after_setting = read(paths["setting"]).split("\n")
    old_setting = SETTING.split("\n")
    assert after_setting[0] == old_setting[0]
    assert after_setting[1].endswith('",2026-12-01') and "still states indoor for Badminton" in after_setting[1]  # a1 re-dated
    assert after_setting[2] == old_setting[2]                 # a2: page no longer says indoor -> lead, row untouched
    assert after_setting[3] == old_setting[3] and after_setting[4] == old_setting[4]  # a3 not due, a4 no link
    assert read(paths["surface"]) == SURFACE                  # unreadable page: nothing changes
    leads = read(paths["leads"])
    assert leads.count("recheck-setting-a2") == 1 and ",new," in leads and "recheck-setting-a1" not in leads
    queue = read(paths["queue"])
    assert queue.count("\n") == 2 and "http 403" in queue and "\nsurface,s1," in queue

    # the guard accepts exactly those changes ...
    assert g.row_problems("venue_setting.csv", before["setting"], read(paths["setting"])) == []
    assert g.lead_problems(before["leads"], leads) == []
    # ... and flags a value change, a removed row or a non-recheck lead
    tampered = read(paths["setting"]).replace(",indoor,", ",outdoor,", 1)
    assert g.row_problems("venue_setting.csv", before["setting"], tampered)
    assert g.row_problems("venue_setting.csv", before["setting"], "\n".join(read(paths["setting"]).split("\n")[:3]))
    assert g.lead_problems(leads, leads + "x-lead,n,,Tennis,c,page,,new,,2026-12-01,,\n")

print("reconfirm_setting_rows: OK")
