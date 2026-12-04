"""Integration tests using only fictional courses and private temporary files."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from docx import Document

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class RevisionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "semester.db"
        for scope, name in (("A", "写作演练"), ("B", "计算演练")):
            self.put(scope, "Course", scope, {"name": name, "start_date": "2026-05-11",
                                              "exam_date": "2026-05-20" if scope == "A" else None})

    def cli(self, script, *args, ok=True):
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), str(self.db), *args],
                              capture_output=True, text=True, encoding="utf-8",
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(proc.returncode == 0, ok, proc.stderr)
        return proc.stdout.strip()

    def put(self, scope, kind, key, data, expect=0, ok=True):
        path = self.root / "input.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return self.cli("ledger.py", "put", scope, kind, key, str(path), "--expect", str(expect), ok=ok)

    def test_cards_week_history_and_backup(self):
        card = {"studied": True, "minutes": 20, "submitted_on": "2026-05-14"}
        self.put("A", "CheckIn", "2026-05-13", card)
        self.assertEqual(self.put("A", "CheckIn", "2026-05-13", card), "1")
        self.put("A", "CheckIn", "2026-05-13", {**card,"minutes": 35, "score": 3, "feedback":"待练"}, 1)
        self.put("A", "CheckIn", "2026-05-13", card, 1, ok=False)
        self.put("A", "CheckIn", "2026-05-14", {"studied":False,"minutes":0,"submitted_on":"2026-05-14"})
        self.put("B", "CheckIn", "2026-05-02", {**card, "minutes":10})
        a, b = json.loads(self.cli("ledger.py","week","2026-05-17"))["courses"]
        self.assertEqual((a["minutes"],a["study_days"],a["recorded_days"],len(a["missing"])),(35,1,2,5))
        self.assertEqual((a["share_pct"], a["backfilled"], a["revisions"]["2026-05-13"]),
                         (100, ["2026-05-13"], 2))
        self.assertEqual((a["days_to_exam"],a["scores"],a["feedback"]), (3,[["2026-05-13",3]],[["2026-05-13","待练"]]))
        self.assertIsNone(b["minutes"])
        self.assertIsNone(b["share_pct"])
        self.assertEqual(len(b["missing"]),7)
        self.assertEqual([x["data"]["minutes"] for x in json.loads(
            self.cli("ledger.py","history","A","CheckIn","2026-05-13"))],[20,35])
        self.put("A","CheckIn","2026-05-15",{**card,"submitted_on":"2026-05-15","score":6},ok=False)
        destination = self.root / "backup.db"
        self.cli("ledger.py","backup",str(destination))
        self.cli("ledger.py","backup",str(destination),ok=False)
        with closing(sqlite3.connect(destination)) as restored:
            self.assertEqual(restored.execute("SELECT COUNT(*) FROM versions").fetchone()[0],6)
        export = self.root / "snapshot.json"
        self.cli("ledger.py","export",str(export))
        self.assertEqual(len(json.loads(export.read_text(encoding="utf-8"))["versions"]),6)

    def test_documents(self):
        self.put("A","CourseOutline","main",{"chapter_ids":["CH1","CH2"]})
        self.put("A","SourceFile","S1",{"filename":"虚构写作讲义"})
        self.put("B","ReadingAudit","S1",{"source_id":"S1"},ok=False)
        self.put("A","ReadingAudit","S1",{"source_id":"S1","items":[{"locator":"第1页","state":"已读"},
                                                                      {"locator":"第2页","state":"已读"}]})
        point = {"id":"P1","keyword":"Unity","definition":"支持句应服务同一个中心思想。",
                 "explanation":"AI 解释：逐句问它如何支持主题句。",
                 "conditions":["先确定主题句的中心主张。"],"cases":["删去与图书馆开放时间无关的天气描写。"],
                 "exam":["This detail does not support the main idea."],
                 "errors":["词汇相似的句子也可能偏题。"], "sources":[{"source_id":"S1","locator":"第1页"}]}
        for number, title in enumerate(["段落统一性","段落修改"],1):
            key = "CH" + str(number)
            self.put("A","PracticeRecord",key,{"chapter_id":key,"passed":True,"answer":"删除偏题句并说明理由"})
            chapter = {"title":title,"assessment_id":key,"completed":True,"points":[dict(point)]}
            if number == 2:
                chapter["points"][0].update(exceptions=["引用反例时要交代它与中心主张的关系。"],
                                            sources=[{"source_id":"S1","locator":"第2页"}])
            self.put("A","Chapter",key,chapter)
            if number == 1:
                self.cli("word.py","A",str(self.root),"--handbook",ok=False)
        chapter_path = Path(self.cli("word.py","A",str(self.root),"--chapter","CH1"))
        handbook_path = Path(self.cli("word.py","A",str(self.root),"--handbook"))
        for path in (chapter_path,handbook_path):
            doc = Document(path)
            self.assertEqual(sum(p.text=="Unity" for p in doc.paragraphs),1)
            body = "\n".join(p.text for p in doc.paragraphs)
            self.assertIn("虚构写作讲义 · 第1页",body)
            self.assertIn("This detail",body)
            self.assertNotIn("计算演练",body)
            self.assertNotIn("\ufffd",body)
            self.assertEqual(len(doc.tables[0].rows), 3 if path==handbook_path else 2)
        self.assertIn("引用反例",body)
        self.assertIn("第2页",body)
        repeated = self.cli("word.py","A",str(self.root),"--handbook")
        self.assertNotEqual(str(handbook_path),repeated)
        if os.environ.get("REVISION_TEST_SAMPLES"):
            import shutil
            target = Path(os.environ["REVISION_TEST_SAMPLES"])
            target.mkdir(parents=True,exist_ok=True)
            for path in (chapter_path,handbook_path):
                shutil.copy2(path,target/path.name)
        chapter["points"][0]["sources"][0]["locator"] = "未读的第3页"
        self.put("A","Chapter","CH2",chapter,1)
        self.cli("word.py","A",str(self.root),"--handbook",ok=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
