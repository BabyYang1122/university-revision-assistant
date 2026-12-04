"""Private, versioned semester ledger. Use one database per student/semester."""
import argparse
import json
import os
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

GLOBAL = {"StudentProfile", "PlatformCapability", "WeeklyReport", "TeachingPlan"}
LOCAL = {"Course", "SourceFile", "ReadingAudit", "CourseOutline", "Chapter",
         "TeachingPlan", "LearningSession", "SessionSummary", "PracticeRecord",
         "ErrorRecord", "CheckIn", "Deliverable"}
SCHEMA = """CREATE TABLE IF NOT EXISTS versions (
    scope TEXT NOT NULL, kind TEXT NOT NULL, id TEXT NOT NULL,
    rev INTEGER NOT NULL, changed TEXT NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY (scope, kind, id, rev));
CREATE VIEW IF NOT EXISTS current_records AS
    SELECT v.* FROM versions v JOIN
    (SELECT scope, kind, id, MAX(rev) rev FROM versions GROUP BY scope, kind, id)
    USING (scope, kind, id, rev);"""


def day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def connect(path, writable=False):
    if not writable and not Path(path).is_file():
        raise ValueError("missing private database")
    uri = Path(path).resolve().as_uri() + ("?mode=rwc" if writable else "?mode=ro")
    db = sqlite3.connect(uri, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    if writable:
        db.executescript(SCHEMA)
    return db


def record(db, scope, kind, key):
    row = db.execute("SELECT * FROM current_records WHERE scope=? AND kind=? AND id=?",
                     (scope, kind, key)).fetchone()
    if row is None:
        raise ValueError(f"missing {scope}/{kind}/{key}")
    return json.loads(row["body"])


def checked(db, scope, kind, key, data, previous):
    if not scope or not key or kind not in (GLOBAL if scope == "@" else LOCAL):
        raise ValueError("invalid scope, kind or id")
    if not isinstance(data, dict):
        raise ValueError("payload must be an object")
    if kind == "Course":
        if key != scope or not data.get("name"):
            raise ValueError("course id must match scope; name required")
        start = day(data["start_date"])
        if data.get("exam_date"):
            day(data["exam_date"])
        if data.get("archived_on") and day(data["archived_on"]) < start:
            raise ValueError("archive precedes start")
    elif scope != "@":
        record(db, scope, "Course", scope)
    if kind == "ReadingAudit":
        record(db, scope, "SourceFile", data["source_id"])
        if key != data["source_id"]:
            raise ValueError("use source id as audit id")
    if kind == "SessionSummary":
        record(db, scope, "LearningSession", data["session_id"])
    if kind == "CheckIn":
        studied, minutes = data["studied"], data["minutes"]
        if type(studied) is not bool or type(minutes) is not int or not 0 <= minutes <= 1440:
            raise ValueError("studied must be boolean; minutes must be 0..1440")
        if studied != (minutes > 0):
            raise ValueError("studied and minutes disagree")
        if day(data["submitted_on"]) < day(key):
            raise ValueError("submission precedes study date")
        if previous and data["submitted_on"] != previous["submitted_on"]:
            raise ValueError("preserve first local submission date")
        score = data.setdefault("score", None)
        if score is not None and (type(score) is not int or not 1 <= score <= 5):
            raise ValueError("score must be null or 1..5")
        if data.setdefault("feedback", None) is not None and not isinstance(data["feedback"], str):
            raise ValueError("feedback must be text or null")


def put(db, scope, kind, key, data, expect):
    with db:
        db.execute("BEGIN IMMEDIATE")
        args = (scope, kind, key)
        old = db.execute("SELECT rev,body FROM versions WHERE scope=? AND kind=? AND id=? "
                         "ORDER BY rev DESC LIMIT 1", args).fetchone()
        rev = old["rev"] if old else 0
        previous = json.loads(old["body"]) if old else None
        checked(db, *args, data, previous)
        if previous == data and 0 <= expect <= rev:
            return rev
        if rev != expect:
            raise ValueError(f"revision conflict: current revision is {rev}")
        db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)",
                   (*args, rev + 1, datetime.now(timezone.utc).isoformat(),
                    json.dumps(data, ensure_ascii=False, allow_nan=False)))
    return rev + 1


def rows(db, sql, args=()):
    return [dict(scope=r["scope"], kind=r["kind"], id=r["id"], rev=r["rev"],
                 changed=r["changed"], data=json.loads(r["body"])) for r in db.execute(sql, args)]


def week(db, until):
    end = day(until)
    start = end - timedelta(days=end.weekday())
    courses = rows(db, "SELECT * FROM current_records WHERE kind='Course' ORDER BY scope")
    result = []
    for course in courses:
        scope, info = course["scope"], course["data"]
        cards = rows(db, "SELECT * FROM current_records WHERE scope=? AND kind='CheckIn' "
                         "AND id BETWEEN ? AND ? ORDER BY id", (scope, start.isoformat(), until))
        active = max(start, day(info["start_date"]))
        stop = min(end, day(info["archived_on"]) - timedelta(days=1)) if info.get("archived_on") else end
        expected = {(active + timedelta(days=i)).isoformat() for i in range((stop-active).days+1)}
        dates = {r["id"] for r in cards}
        observed = sum(r["data"]["minutes"] for r in cards)
        result.append(dict(course_id=scope, name=info["name"], exam_date=info.get("exam_date"),
                           days_to_exam=(day(info["exam_date"])-end).days if info.get("exam_date") else None,
                           study_days=sum(r["data"]["studied"] for r in cards),
                           recorded_days=len(cards), minutes=observed if cards else None,
                           missing=sorted(expected-dates),
                           backfilled=[r["id"] for r in cards if r["data"]["submitted_on"] > r["id"]],
                           scores=[[r["id"], r["data"]["score"]] for r in cards if r["data"]["score"] is not None],
                           feedback=[[r["id"], r["data"]["feedback"]] for r in cards if r["data"]["feedback"]],
                           revisions={r["id"]: r["rev"] for r in cards}))
    total = sum(r["minutes"] or 0 for r in result)
    for r in result:
        r["share_pct"] = round(100*r["minutes"]/total, 2) if total and r["minutes"] is not None else None
    return dict(week_start=start.isoformat(), as_of=until, courses=result)


def snapshot(db, target, backup):
    with open(target, "xb"):
        pass
    try:
        if backup:
            with closing(sqlite3.connect(target)) as copy:
                db.backup(copy)
                if copy.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("backup integrity check failed")
        else:
            data = rows(db, "SELECT * FROM versions ORDER BY scope,kind,id,rev")
            Path(target).write_text(json.dumps({"schema": 1, "versions": data}, ensure_ascii=False,
                                               indent=2), encoding="utf-8")
    except BaseException:
        os.unlink(target)
        raise
    return str(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db")
    cmds = parser.add_subparsers(dest="op", required=True)
    for name, fields in {"put": ["scope", "kind", "id", "payload"], "history": ["scope","kind","id"],
                         "list": ["scope"], "week": ["as_of"], "backup": ["target"], "export": ["target"]}.items():
        sub = cmds.add_parser(name)
        for field in fields:
            sub.add_argument(field)
        if name == "put":
            sub.add_argument("--expect", required=True, type=int)
    a = parser.parse_args()
    with closing(connect(a.db, a.op == "put")) as db:
        if a.op == "put":
            result = put(db, a.scope, a.kind, a.id, json.loads(Path(a.payload).read_text(encoding="utf-8-sig")), a.expect)
        elif a.op == "list":
            result = rows(db, "SELECT * FROM current_records WHERE scope=? ORDER BY kind,id", (a.scope,))
        elif a.op == "history":
            result = rows(db, "SELECT * FROM versions WHERE scope=? AND kind=? AND id=? ORDER BY rev", (a.scope,a.kind,a.id))
        elif a.op == "week":
            db.execute("BEGIN")
            result = week(db, a.as_of)
        else:
            result = snapshot(db, a.target, a.op == "backup")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        raise SystemExit(str(exc))
