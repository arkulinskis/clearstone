"""Build server_code/library_data.py from the research JSON parts (content/part_*.json).

    python -I tools/build_library.py            check + write
    python -I tools/build_library.py --check    check only

Each part: {"checklists": [...], "questions": [...], "stacks": [...], "sources": [...]} (see content/SPEC.md).
The library is server-only data: workspaces store only their state (item_state / list_state rows keyed by code),
so improving the library text reaches every workspace without a migration. Never renumber an item code: state
rows point at it. New items get new codes; retired items can stay in state rows harmlessly.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "server_code" / "library_data.py"

MILESTONES = [
    {"key": "M1", "title": "Foundations", "goal": "Know what you run, where the data lives and who owns each duty.",
     "answers": "Who is responsible for security and privacy? What data do you hold and where?"},
    {"key": "M2", "title": "Secure and recoverable", "goal": "Protect the data and prove you can come back from a crash.",
     "answers": "Is our data secure? What happens if you go down or lose data?"},
    {"key": "M3", "title": "Quality system", "goal": "Build quality in (QA) and check it independently (QC) before every release.",
     "answers": "How do you test? Who signs off a release? How are defects fixed for good?"},
    {"key": "M4", "title": "Privacy, health and pharma rules", "goal": "Meet privacy and health information laws, settle medical device status and keep pharma content compliant.",
     "answers": "Where is patient data stored? Do you comply with Law 25, PHIPA and HIPAA? Is this a medical device? Is this promotion?"},
    {"key": "M5", "title": "AI agent safety", "goal": "Keep AI answers in scope, escalate to humans and catch adverse events.",
     "answers": "What stops the AI from giving medical advice? What if a patient reports a side effect?"},
    {"key": "M6", "title": "Audit and enterprise ready", "goal": "Get independent proof: SOC 2, a penetration test and a ready answer pack.",
     "answers": "Do you have a SOC 2 report? A recent pen test? Can you fill in our questionnaire this week?"},
    {"key": "PC", "title": "Per client", "goal": "What each client needs: their questionnaire, contracts, go-live plan and ongoing operations.",
     "answers": "Copied for every client you add."},
]
MKEYS = {m["key"] for m in MILESTONES}
KINDS = {"do", "qa", "qc", "policy"}
EFFORTS = {"S", "M", "L"}
DASHES = re.compile("[–—]")


def load():
    parts = sorted(CONTENT.glob("part_*.json"))
    lib = {"checklists": [], "questions": [], "stacks": [], "sources": []}
    for p in parts:
        d = json.loads(p.read_text(encoding="utf-8"))
        for k in lib:
            lib[k] += d.get(k, [])
    return parts, lib


def norm_milestone(c):
    m = str(c.get("milestone") or "")
    if m.lower().startswith("per"):
        return "PC"
    return m


def check(lib):
    errs = []
    codes = set()
    item_codes = set()
    for c in lib["checklists"]:
        c["milestone"] = norm_milestone(c)
        if c["milestone"] not in MKEYS:
            errs.append("%s: milestone %r" % (c.get("code"), c["milestone"]))
        if c["code"] in codes:
            errs.append("duplicate checklist " + c["code"])
        codes.add(c["code"])
        if not (6 <= len(c["items"]) <= 16):
            errs.append("%s: %d items" % (c["code"], len(c["items"])))
        for it in c["items"]:
            if not it["code"].startswith(c["code"] + "."):
                errs.append("item %s not under %s" % (it["code"], c["code"]))
            if it["code"] in item_codes:
                errs.append("duplicate item " + it["code"])
            item_codes.add(it["code"])
            if it.get("kind") not in KINDS:
                errs.append("%s kind %r" % (it["code"], it.get("kind")))
            if it.get("effort") not in EFFORTS:
                errs.append("%s effort %r" % (it["code"], it.get("effort")))
            for f in ("title", "detail", "done_when", "evidence"):
                if not str(it.get(f) or "").strip():
                    errs.append("%s missing %s" % (it["code"], f))
            it["refs"] = [str(r) for r in (it.get("refs") or [])]
    for q in lib["questions"]:
        for cc in q.get("covered_by", []):
            if cc not in codes:
                errs.append("%s covered_by unknown %s" % (q["code"], cc))
    for s in lib["stacks"]:
        for g in s.get("gaps", []):
            for cc in g.get("checklists", []):
                if cc not in codes:
                    errs.append("stack gap %r unknown %s" % (g["title"], cc))
    blob = json.dumps(lib, ensure_ascii=False)
    if DASHES.search(blob):
        errs.append("em/en dashes found: %d" % len(DASHES.findall(blob)))
    return errs, codes


def main():
    parts, lib = load()
    print("parts:", ", ".join(p.name for p in parts))
    for c in lib["checklists"]:
        c["milestone"] = norm_milestone(c)
    lib["checklists"].sort(key=lambda c: ([m["key"] for m in MILESTONES].index(c["milestone"])
                                          if c["milestone"] in MKEYS else 99, c["code"]))
    # replace dashes with commas before checking (house style: no dashes)
    def clean(v):
        if isinstance(v, str):
            return DASHES.sub(",", v)
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        return v
    lib = clean(lib)
    errs, codes = check(lib)
    n_items = sum(len(c["items"]) for c in lib["checklists"])
    print("%d checklists, %d items, %d questions, %d stacks, %d sources" % (
        len(lib["checklists"]), n_items, len(lib["questions"]), len(lib["stacks"]), len(lib["sources"])))
    for e in errs:
        print("  !", e)
    if errs:
        sys.exit(1)
    if "--check" in sys.argv:
        return
    seen = set()
    sources = []
    for s in lib["sources"]:
        if s.get("url") in seen:
            continue
        seen.add(s.get("url"))
        sources.append(s)
    lines = ['"""GENERATED by tools/build_library.py from content/part_*.json. Do not edit by hand."""', ""]
    lines.append("MILESTONES: list = " + repr(MILESTONES))
    lines.append("CHECKLISTS: list = [")
    for c in lib["checklists"]:
        lines.append("    " + repr(c) + ",")
    lines.append("]")
    lines.append("QUESTIONS: list = [")
    for q in lib["questions"]:
        lines.append("    " + repr(q) + ",")
    lines.append("]")
    lines.append("STACKS: list = " + repr(lib["stacks"]))
    lines.append("SOURCES: list = " + repr(sources))
    OUT.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print("wrote", OUT.relative_to(ROOT), "(%d KB)" % (OUT.stat().st_size // 1024))


if __name__ == "__main__":
    main()
