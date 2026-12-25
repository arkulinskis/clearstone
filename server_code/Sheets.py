"""Reading a client's questionnaire (pasted text, .csv, .xlsx) and writing an .xlsx, with the standard library only.

An .xlsx is a zip of XML files. Reading is defensive (it is a file from outside): size limits before and after unpacking, no
DTDs or entities, plain cell text only. Formulas are never evaluated or written."""
import csv
import io
import re
import zipfile
from xml.etree import ElementTree
from xml.sax.saxutils import escape

MAX_BYTES, MAX_UNPACKED, MAX_CELLS = 3 * 1024 * 1024, 30 * 1024 * 1024, 60000
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
HEADERS = {"question", "questions", "control", "requirement", "description", "query", "item", "vendor question", "control question"}
NUMBER = re.compile(r"^\s*(?:[#(\[]?\s*(?:[A-Z]{1,5}[-. ]?)?\d+(?:[.\-]\d+)*[a-z]?\s*[.):\]]\s*|[-*\u2022\u2013]\s+)", re.I)


class BadFile(Exception):
    """Something the person can fix; the message is shown to them."""


def _clean(cell):
    return re.sub(r"\s+", " ", str(cell or "")).strip()


def _is_section(text):
    words = text.split()
    return len(words) <= 7 and "?" not in text and (text.endswith(":") or text.isupper() or text.istitle() or len(words) <= 3)


def _pick(cells):
    """The question in a row of a spreadsheet: a cell with a question mark, else the longest text."""
    cells = [c for c in cells if c and not re.fullmatch(r"[\d.\-/ ()]+", c)]
    asked = [c for c in cells if c.endswith("?")]
    return max(asked or cells, key=len) if cells else ""


def questions_from_rows(rows):
    """[(section, question)] from rows of cells."""
    rows = [[_clean(c) for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    col = head = None
    for i, r in enumerate(rows[:15]):   # a header row names the question column
        hit = [j for j, c in enumerate(r) if c.lower().rstrip(":") in HEADERS]
        if hit and len([c for c in r if c]) > 1:
            col, head = next((j for j in hit if "question" in r[j].lower()), hit[0]), i
            break
    out, section = [], ""
    for i, r in enumerate(rows):
        if head is not None and i <= head:
            continue
        filled = [c for c in r if c]
        text = (r[col] if col is not None and col < len(r) else "") or (_pick(r) if col is None or len(filled) == 1 else "")
        text = NUMBER.sub("", text).strip()
        if len(text) < 4:
            continue
        if len(filled) == 1 and _is_section(text):
            section = text.rstrip(":").strip()[:80]
            if section.isupper():
                section = section.capitalize()
            continue
        out.append((section, text[:1000]))
    return out


def questions_from_text(text):
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    if "\t" in text:
        return questions_from_rows(csv.reader(io.StringIO(text), delimiter="\t"))
    return questions_from_rows([[line] for line in text.split("\n")])


def questions_from_file(media):
    name = (getattr(media, "name", "") or "").lower()
    if media is None or not name.endswith((".csv", ".xlsx", ".txt")):
        raise BadFile("Use an .xlsx or .csv file. From Word or PDF, copy the questions and paste them.")
    data = media.get_bytes()
    if len(data) > MAX_BYTES:
        raise BadFile("That file is over 3 MB. Copy the questions and paste them instead.")
    if name.endswith(".xlsx"):
        return questions_from_rows(read_xlsx(data))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", "replace")
    if name.endswith(".txt"):
        return questions_from_text(text)
    first = text[:4000]
    delim = max(",;\t", key=first.count)
    try:
        return questions_from_rows(list(csv.reader(io.StringIO(text), delimiter=delim)))
    except csv.Error:
        raise BadFile("That CSV file couldn't be read. Copy the questions and paste them instead.")


def _xml(z, name):
    raw = z.read(name)
    if b"<!DOCTYPE" in raw[:2000] or b"<!ENTITY" in raw:
        raise BadFile("That Excel file has unusual content. Copy the questions and paste them instead.")
    return ElementTree.fromstring(raw)


def _column(ref):
    n = 0
    for ch in re.match(r"[A-Z]*", ref or "").group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_xlsx(data):
    """Rows of text from every visible sheet, one after the other."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise BadFile("That Excel file is too big. Copy the questions and paste them instead.")
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in _xml(z, "xl/sharedStrings.xml").iter(NS + "si")]
        rows, cells = [], 0
        sheets = sorted((n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)), key=lambda n: int(re.search(r"(\d+)\.xml$", n).group(1)))
        for name in sheets:
            for row in _xml(z, name).iter(NS + "row"):
                out: list = []
                for c in row.iter(NS + "c"):
                    cells += 1
                    if cells > MAX_CELLS:
                        raise BadFile("That Excel file has too many cells. Copy the questions and paste them instead.")
                    kind, v = c.get("t"), c.find(NS + "v")
                    if kind == "inlineStr":
                        text = "".join(t.text or "" for t in c.iter(NS + "t"))
                    elif kind == "s" and v is not None and v.text and int(v.text) < len(shared):
                        text = shared[int(v.text)]
                    else:
                        text = (v.text or "") if v is not None else ""
                    at = min(max(_column(c.get("r")), len(out)), 200)
                    out += [""] * (at - len(out)) + [text]
                rows.append(out)
        return rows
    except BadFile:
        raise
    except (zipfile.BadZipFile, ElementTree.ParseError, KeyError, ValueError, RuntimeError) as e:
        print("xlsx not read: %r" % (e,))
        raise BadFile("That Excel file couldn't be read (is it password protected?). Copy the questions and paste them instead.")


def write_xlsx(title, head, rows, widths):
    """A tidy one-sheet workbook: bold frozen header, wrapped text, set column widths."""
    def letter(i):
        return chr(65 + i)

    def cell(i, n, text, style):
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text or ""))[:32000]
        return '<c r="%s%d" t="inlineStr" s="%d"><is><t xml:space="preserve">%s</t></is></c>' % (letter(i), n, style, escape(text))

    body = ['<row r="1">%s</row>' % "".join(cell(i, 1, h, 1) for i, h in enumerate(head))]
    for n, r in enumerate(rows, 2):
        body.append('<row r="%d">%s</row>' % (n, "".join(cell(i, n, v, 2) for i, v in enumerate(r))))
    main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    top = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    cols = "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i + 1, i + 1, w) for i, w in enumerate(widths))
    sheet = (top + '<worksheet %s><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
             '</sheetView></sheetViews><cols>%s</cols><sheetData>%s</sheetData><autoFilter ref="A1:%s%d"/></worksheet>'
             % (main, cols, "".join(body), letter(len(head) - 1), len(rows) + 1))
    styles = (top + '<styleSheet %s><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/>'
              '<name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
              '<fill><patternFill patternType="solid"><fgColor rgb="FF1D4ED8"/></patternFill></fill></fills><borders count="1"><border/></borders>'
              '<cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf/><xf fontId="1" fillId="2" applyFont="1" applyFill="1" applyAlignment="1">'
              '<alignment vertical="center"/></xf><xf applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs></styleSheet>' % main)
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg = 'xmlns="http://schemas.openxmlformats.org/package/2006/'
    name = re.sub(r"[\\/*?:\[\]]", " ", title)[:31].strip().strip("'") or "Answers"
    ct = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    files = {
        "[Content_Types].xml": top + '<Types %scontent-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="%ssheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="%sworksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="%sstyles+xml"/></Types>' % (pkg, ct, ct, ct),
        "_rels/.rels": top + '<Relationships %srelationships"><Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % (pkg, rel),
        "xl/workbook.xml": top + '<workbook %s xmlns:r="%s"><sheets><sheet name="%s" sheetId="1" r:id="rId1"/></sheets></workbook>' % (main, rel, escape(name, {'"': "&quot;"})),
        "xl/_rels/workbook.xml.rels": top + '<Relationships %srelationships"><Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="%s/styles" Target="styles.xml"/></Relationships>' % (pkg, rel, rel),
        "xl/styles.xml": styles, "xl/worksheets/sheet1.xml": sheet}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)
    return buf.getvalue()
