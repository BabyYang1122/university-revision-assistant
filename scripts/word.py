"""Export one assessed chapter or all assessed chapters of one course."""
import argparse
import os
import re
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from ledger import connect, record

LABELS = {"definition": "定义", "explanation": "理解", "relations": "知识关系",
          "conditions": "规则与条件", "exceptions": "例外", "confusions": "辨析",
          "cases": "应用", "exam": "考试表达", "errors": "易错点", "sources": "资料出处"}


def citation(db, scope, source):
    sid, locator = source["source_id"], source["locator"]
    file = record(db, scope, "SourceFile", sid)
    audit = record(db, scope, "ReadingAudit", sid)
    if not locator or not any(x["locator"] == locator and x["state"] == "已读" for x in audit["items"]):
        raise ValueError(f"unverified source: {sid} {locator}")
    return f"{file['filename']} · {locator}"


def collect(db, scope, chapter):
    ids = record(db, scope, "CourseOutline", "main")["chapter_ids"]
    if not ids or len(set(ids)) != len(ids) or (chapter is not None and chapter not in ids):
        raise ValueError("invalid chapter selection or outline")
    overview, topics = [], {}
    for key in ([chapter] if chapter is not None else ids):
        ch = record(db, scope, "Chapter", key)
        assessment = record(db, scope, "PracticeRecord", ch["assessment_id"])
        if (ch.get("completed") is not True or assessment.get("passed") is not True
                or assessment.get("chapter_id") != key or not ch.get("points")):
            raise ValueError(f"incomplete chapter or assessment: {key}")
        names = []
        for point in ch["points"]:
            pid, name = point["id"], point["keyword"]
            dest = topics.setdefault(pid, {"keyword": name})
            if not pid or not name or name != dest["keyword"]:
                raise ValueError("inconsistent knowledge point id or keyword")
            names.append(name)
            for field in LABELS:
                values = point.get(field, [])
                if field in ("definition", "explanation"):
                    values = [point[field]]
                if not isinstance(values, list):
                    raise ValueError(f"{field} must be a list")
                if field == "sources":
                    if not values:
                        raise ValueError(f"missing sources: {pid}")
                    values = [citation(db, scope, source) for source in values]
                group = dest.setdefault(field, [])
                for value in values:
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(f"empty or non-text {field}: {pid}")
                    if value not in group:
                        group.append(value)
        overview.append((ch["title"], "、".join(dict.fromkeys(names))))
    return ids, overview, topics


def compose(title, overview, topics):
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = "University Revision Assistant"
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21)
    section.left_margin, section.right_margin = Cm(2.4), Cm(2.4)
    for style, size in [("Normal", 11), ("Title", 18), ("Heading 1", 15)]:
        obj = doc.styles[style]
        obj.font.name, obj.font.size = "Calibri", Pt(size)
        obj.font.color.rgb = RGBColor.from_string("202020")
        font = obj.element.get_or_add_rPr().rFonts
        for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme"):
            font.attrib.pop(qn(f"w:{attr}"), None)
        font.set(qn("w:eastAsia"), "Microsoft YaHei")
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    normal = doc.styles["Normal"].paragraph_format
    normal.space_after, normal.line_spacing = Pt(5), 1.1
    doc.add_heading(title, 0)
    table = doc.add_table(rows=1, cols=2)
    table.style = "Light Shading Accent 1"
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    table.cell(0, 0).text, table.cell(0, 1).text = "章节", "知识点"
    for entry in overview:
        for cell, value in zip(table.add_row().cells, entry):
            cell.text = value
    for topic in topics.values():
        doc.add_heading(topic["keyword"], 1)
        for field, label in LABELS.items():
            if topic[field]:
                p = doc.add_paragraph()
                p.add_run(label + "　").bold = True
                p.add_run("\n".join(topic[field]))
    return doc


def contents(doc):
    return ([p.text for p in doc.paragraphs],
            [[[c.text for c in row.cells] for row in table.rows] for table in doc.tables])


def build(database, scope, output, chapter=None):
    with closing(connect(database)) as db:
        db.execute("BEGIN")
        name = record(db, scope, "Course", scope)["name"]
        ids, overview, topics = collect(db, scope, chapter)
    if chapter is None:
        suffix, title = "Complete_Revision_Handbook", f"{name} · 全课复习手册"
    else:
        suffix = f"Chapter{ids.index(chapter)+1:02d}_Revision_Notes"
        title = f"{name} · {overview[0][0]}"
    doc = compose(title, overview, topics)
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)[:70].strip(" .") or "Course"
    with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as stream:
        temp = Path(stream.name)
    try:
        doc.save(temp)
        with ZipFile(temp) as archive:
            if archive.testzip() is not None:
                raise ValueError("damaged DOCX")
        if contents(Document(temp)) != contents(doc):
            raise ValueError("Word round-trip mismatch")
        rev = 1
        while True:
            tag = "" if rev == 1 else f"_v{rev}"
            target = folder / f"{safe}_{suffix}{tag}.docx"
            try:
                if os.name == "nt":
                    os.rename(temp, target)
                else:
                    os.link(temp, target)
                return target
            except FileExistsError:
                rev += 1
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("db", "course", "output"):
        parser.add_argument(arg)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--chapter")
    mode.add_argument("--handbook", action="store_true")
    args = parser.parse_args()
    print(build(args.db, args.course, args.output, args.chapter))
