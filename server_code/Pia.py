"""Privacy impact assessments (Law 25): guided parts, risks scored before and after a measure, actions, a named sign-off, frozen versions.

Rules
- The document never says "compliant". It carries "draft" until a named person with the approve right approves it, and always "not legal advice".
- An answer changes only if the person saw the current one: every save sends the value that was on the screen (two people can work at once).
- Editing after an approval starts the next version; the approved one stays in doc_versions as it was.
- Approving ticks nothing in the plan. Clearstone points to the item (PRIV-01.03), a person ticks it.
One full assessment per workspace is free, with its document and every version. More of them: Buyer Room pack."""
import datetime as dt
import secrets as pysecrets
from html import escape as e

import anvil
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Docs as D
from . import Pack
from . import Plan
from . import Workspace as W
from . import pia_data as P

FREE_ASSESSMENTS, MAX_ASSESSMENTS, MAX_ROWS = 1, 100, 40
ITEM = "PRIV-01.03"
GONE = "Someone else changed this while you were writing. Their text is on the page now: check it, then add yours."


def _i(lang):
    return 1 if lang == "fr" else 0


def _row(org, assessment_id):
    r = C.row_by_id(app_tables.assessments, assessment_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That assessment isn't in this workspace.")
    return r


# ------------------------------------------------------------------ what is asked, and what is still missing
def _has(v):
    if isinstance(v, dict):
        return bool(v.get("v"))
    return bool(v.strip() if isinstance(v, str) else v)


def parts_for(answers):
    """The parts that matter for these answers: no personal information means only the first; research only when chosen."""
    if answers.get("personal") == "no":
        return [P.PARTS[0]]
    return [p for p in P.PARTS if p.get("only") is None or p["only"] in (answers.get("trigger") or [])]


def fields_for(part, answers):
    out = []
    for fd in part["fields"]:
        if fd["when"] and answers.get(fd["when"][0]) not in fd["when"][1]:
            continue
        if fd["key"] == "trigger" and answers.get("personal") == "no":
            continue
        out.append(fd)
    return out


def missing(answers, risks):
    """{part key: how many required answers are missing}"""
    out = {}
    for part in parts_for(answers):
        n = len([1 for fd in fields_for(part, answers) if fd["must"] and not _has(answers.get(fd["key"]))])
        if part["key"] == "risks":
            n = 1 if not risks else len([r for r in risks if not (P.level(r.get("sev"), r.get("lik")) and P.level(r.get("sev2"), r.get("lik2")) and r.get("what"))])
        out[part["key"]] = n
    return out


def _worst(risks, after=True):
    lv = [P.level(r.get("sev2"), r.get("lik2")) if after else P.level(r.get("sev"), r.get("lik")) for r in risks]
    return max([x for x in lv if x], key=lambda x: x[3], default=None)


def _progress(r):
    miss = missing(r["answers"] or {}, r["risks"] or [])
    total = sum(len([fd for fd in fields_for(p, r["answers"] or {}) if fd["must"]]) or 1 for p in parts_for(r["answers"] or {}))
    left = sum(miss.values())
    return {"missing": miss, "left": left, "pct": max(0, int(round(100.0 * (total - min(left, total)) / total))) if total else 0}


def _dict(r):
    d = {"id": r.get_id(), "title": r["title"] or "", "lang": r["lang"] or "en", "status": r["status"] or "draft", "version": int(r["version"] or 0),
         "client_id": r["client"].get_id() if r["client"] is not None else "", "client": r["client"]["name"] if r["client"] is not None else "",
         "rev": int(r["rev"] or 0), "approved_name": r["approved_name"] or "", "approved_title": r["approved_title"] or "", "approved_at": C.iso(r["approved_at"]),
         "next_review": C.iso(r["next_review"]), "late": bool(r["next_review"] and r["next_review"] < dt.date.today()), "archived": bool(r["archived"]),
         "updated": C.iso(r["updated"]), "updated_by": r["updated_by_name"] or ""}
    d.update(_progress(r))
    w = _worst(r["risks"] or [])
    d["worst"] = {"key": w[0], "label": w[1 + _i(d["lang"])]} if w else None
    return d


# ------------------------------------------------------------------ pages
@anvil.server.callable(require_user=True)
def get_assessments():
    me, org, m, p = W.ctx()
    rows = [_dict(r) for r in app_tables.assessments.search(tables.order_by("created", ascending=False), org=org)]
    st = app_tables.item_state.get(org=org, client=None, code=ITEM)
    return {"ws": W.ws_dict(me), "rows": rows, "clients": [[c["name"], c.get_id()] for c in app_tables.clients.search(tables.order_by("name"), org=org, archived=False)],
            "free": FREE_ASSESSMENTS, "locked": len(rows) >= FREE_ASSESSMENTS and not Pack.unlocked(org, me),
            "item_done": bool(st is not None and st["status"] in ("done", "verified")), "guide": {"title": P.GUIDE["title"][0], "url": P.GUIDE["url"], "checked": P.CHECKED}}


@tables.in_transaction
def _add(org, most, vals):
    """Counted inside the transaction: two people starting one at the same moment don't get one too many."""
    if len(app_tables.assessments.search(org=org)) >= most:
        return None
    return app_tables.assessments.add_row(org=org, **vals)


@anvil.server.callable(require_user=True)
def create_assessment(title, lang="en", client_id=None):
    me, org, m, p = W.ctx("edit")
    title = C.text(title, 120)
    if len(title) < 3:
        return C.fail("Name the project or the system (at least 3 characters).")
    most = MAX_ASSESSMENTS if Pack.unlocked(org, me) else FREE_ASSESSMENTS
    lang = "fr" if lang == "fr" else "en"
    answers = {"holder": org["name"]}
    if org["product"]:
        answers["what"] = org["product"]
    from . import Policies   # what the workspace already wrote for its policies
    who = Policies.fact(org, "officer_name", lang)
    if who:
        answers["officer"] = ", ".join(x for x in (who, Policies.fact(org, "officer_title", lang)) if x)
    r = _add(org, most, dict(client=Plan.get_client(org, client_id), title=title, lang=lang, answers=answers, risks=[], actions=[], status="draft",
                             version=0, rev=0, archived=False, created=C.now(), created_by_name=C.name_of(me), updated=C.now(),
                             updated_by_name=C.name_of(me), is_demo=False))
    if r is None and most == FREE_ASSESSMENTS:
        return dict(C.fail("The first privacy assessment is free, with its document. More of them are in the Buyer Room pack."), locked=True)
    if r is None:
        return C.fail("This workspace has %d assessments already." % MAX_ASSESSMENTS)
    W.log(org, me, "Started a privacy assessment", title, "In %s." % ("French" if lang == "fr" else "English"))
    return C.ok(id=r.get_id())


def _field(fd, answers, i, can_edit):
    v = answers.get(fd["key"])
    if v is None:
        v = [] if fd["kind"] == "many" else {"v": "", "note": ""} if fd["kind"] == "duty" else ""
    return {"key": fd["key"], "kind": fd["kind"], "label": fd["label"][i], "help": fd["help"][i], "must": fd["must"], "value": v, "missing": fd["must"] and not _has(v),
            "options": [[o[0], o[1 + i]] for o in (P.MET if fd["kind"] == "duty" else fd["options"])], "can_edit": can_edit}


@anvil.server.callable(require_user=True)
def get_assessment(assessment_id):
    me, org, m, p = W.ctx()
    r = _row(org, assessment_id)
    d, answers = _dict(r), r["answers"] or {}
    i = _i(d["lang"])
    edit = p["can_edit"] and not d["archived"]
    parts = [{"key": x["key"], "title": x["title"][i], "why": x["why"][i], "source": x["source"][i], "missing": d["missing"][x["key"]],
              "fields": [_field(fd, answers, i, edit) for fd in fields_for(x, answers)]} for x in parts_for(answers)]
    risks = []
    for x in r["risks"] or []:
        a, b = P.level(x.get("sev"), x.get("lik")), P.level(x.get("sev2"), x.get("lik2"))
        risks.append(dict(x, before=[a[0], a[1 + i], a[3]] if a else None, after=[b[0], b[1 + i], b[3]] if b else None,
                          phase_label=next((t[1 + i] for t in P.PHASES if t[0] == x.get("phase")), ""), can_edit=edit))
    used = {x.get("starter") for x in r["risks"] or []}
    return {"ws": W.ws_dict(me), "a": d, "parts": parts, "risks": risks, "actions": [dict(x, can_edit=edit) for x in r["actions"] or []],
            "starters": [{"key": s[0], "text": s[2][i], "effect": s[3][i]} for s in P.STARTERS if s[0] not in used] if edit else [],
            "phases": [[x[1 + i], x[0]] for x in P.PHASES], "severity": [[x[1 + i], x[0]] for x in P.SEVERITY], "likely": [[x[1 + i], x[0]] for x in P.LIKELY],
            "versions": D.versions(org, "pia", r.get_id()), "can_edit": edit, "can_approve": p["can_approve"] and not d["archived"], "can_manage": p["can_manage"],
            "guide": {"title": P.GUIDE["title"][i], "url": P.GUIDE["url"], "checked": P.CHECKED}, "me": me["display_name"] or ""}


# ------------------------------------------------------------------ writing
def _clean(fd, value):
    """A value in the shape the field stores, or None when it doesn't fit."""
    keys = {o[0] for o in (P.MET if fd["kind"] == "duty" else fd["options"])}
    if fd["kind"] == "many":
        return [k for k in [o[0] for o in fd["options"]] if k in (value if isinstance(value, list) else [])]
    if fd["kind"] == "one":
        return value if value in keys or value == "" else None
    if fd["kind"] == "duty":
        v = value if isinstance(value, dict) else {}
        return {"v": v.get("v") if v.get("v") in keys else "", "note": C.text(v.get("note"), 1000, multiline=True)}
    return C.text(value, 200 if fd["kind"] == "text" else 3000, multiline=fd["kind"] == "long")


def _touch(r, me, **vals):
    """Write, and take an approved assessment back to draft: the approved version stays frozen in doc_versions."""
    again = r["status"] == "approved"
    r.update(rev=int(r["rev"] or 0) + 1, updated=C.now(), updated_by_name=C.name_of(me), status="draft", **vals)
    return again


@tables.in_transaction
def _write_answer(r, me, fd, new, old):
    r = C.row_by_id(app_tables.assessments, r.get_id())   # as it is now, not as the caller read it
    answers = dict(r["answers"] or {})
    now_ = _clean(fd, answers.get(fd["key"])) if answers.get(fd["key"]) is not None else _clean(fd, "")
    if now_ == new:
        return "same", now_
    if now_ != old:
        return "conflict", now_
    answers[fd["key"]] = new
    return ("again" if _touch(r, me, answers=answers) else "saved"), new


def _writable(org, assessment_id):
    r = _row(org, assessment_id)
    return r, (C.fail("This assessment is archived. Bring it back first.") if r["archived"] else None)


@anvil.server.callable(require_user=True)
def pia_set(assessment_id, key, value, old):
    """Save one answer. `old` is what the page showed: if someone else saved meanwhile, nothing is overwritten."""
    me, org, m, p = W.ctx("edit")
    r, stop = _writable(org, assessment_id)
    if stop:
        return stop
    if key not in P.FIELDS:
        return C.fail("Unknown question.")
    fd = P.FIELDS[key][1]
    new = _clean(fd, value)
    if new is None:
        return C.fail("Pick one of the choices.")
    how, current = _write_answer(r, me, fd, new, _clean(fd, old))
    if how == "conflict":
        return dict(C.fail(GONE), conflict=True, value=current)
    if how == "again":
        W.log(org, me, "Started a new version of a privacy assessment", r["title"], "Version %d stays as approved." % int(r["version"] or 0))
    return C.ok(value=current, **_progress(C.row_by_id(app_tables.assessments, r.get_id())))


def _num(v):
    return int(v) if str(v) in ("1", "2", "3", "4") else 0


def _clean_row(which, vals):
    v = vals if isinstance(vals, dict) else {}
    if which == "risks":
        out = {"phase": v.get("phase") if v.get("phase") in [x[0] for x in P.PHASES] else "other", "what": C.text(v.get("what"), 400), "effect": C.text(v.get("effect"), 400),
               "measure": C.text(v.get("measure"), 600), "keeper": C.text(v.get("keeper"), 80)}
        out.update({k: _num(v.get(k)) for k in ("sev", "lik", "sev2", "lik2")})
        return out, None if len(out["what"]) > 3 else "Say what could happen."
    day = None
    if v.get("by"):
        try:
            day = dt.date.fromisoformat(str(v["by"])[:10]).isoformat()
        except ValueError:
            return None, "That date doesn't look right."
    out = {"what": C.text(v.get("what"), 400), "who": C.text(v.get("who"), 80), "by": day, "done": bool(v.get("done"))}
    return out, None if len(out["what"]) > 3 else "Say what has to be done."


@tables.in_transaction
def _write_row(r, me, which, row_id, new, stamp):
    r = C.row_by_id(app_tables.assessments, r.get_id())   # as it is now, not as the caller read it
    rows = [dict(x) for x in (r[which] or [])]
    hit = next((x for x in rows if x["id"] == row_id), None) if row_id else None
    if row_id and hit is None:
        return None if new is not None else "same"
    if new is None:
        rows = [x for x in rows if x["id"] != row_id]
    elif hit is not None:
        if int(hit.get("n") or 0) != int(stamp or 0):
            return "conflict"
        hit.update(new, n=int(hit.get("n") or 0) + 1)
    else:
        if len(rows) >= MAX_ROWS:
            return "full"
        rows.append(dict(new, id=pysecrets.token_hex(5), n=1))
    return "again" if _touch(r, me, **{which: rows}) else "saved"


def _row_reply(org, me, r, how):
    if how is None:
        return dict(C.fail("Someone removed this line meanwhile."), conflict=True)
    if how == "conflict":
        return dict(C.fail(GONE), conflict=True)
    if how == "full":
        return C.fail("%d lines is the most. Merge some of them." % MAX_ROWS)
    if how == "again":
        W.log(org, me, "Started a new version of a privacy assessment", r["title"], "Version %d stays as approved." % int(r["version"] or 0))
    return C.ok()


@anvil.server.callable(require_user=True)
def pia_row(assessment_id, which, row_id, vals, stamp=0):
    """Add (row_id empty) or change a risk or an action. vals None removes it."""
    me, org, m, p = W.ctx("edit")
    r, stop = _writable(org, assessment_id)
    if stop:
        return stop
    if which not in ("risks", "actions"):
        return C.fail("Unknown list.")
    new = None
    if vals is not None:
        new, err = _clean_row(which, vals)
        if err:
            return C.fail(err)
    elif not row_id:
        return C.ok()
    return _row_reply(org, me, r, _write_row(r, me, which, row_id, new, stamp))


@anvil.server.callable(require_user=True)
def pia_starter(assessment_id, key):
    """One of the common risks as a starting point, in the assessment's language. The scores stay empty: they are the team's to give."""
    me, org, m, p = W.ctx("edit")
    r, stop = _writable(org, assessment_id)
    if stop:
        return stop
    s = next((x for x in P.STARTERS if x[0] == key), None)
    if s is None:
        return C.fail("That starting point doesn't exist.")
    i = _i(r["lang"])
    new, _ = _clean_row("risks", {"phase": s[1], "what": s[2][i], "effect": s[3][i], "measure": s[4][i]})
    new["starter"] = key
    return _row_reply(org, me, r, _write_row(r, me, "risks", "", new, 0))


@anvil.server.callable(require_user=True)
def pia_update(assessment_id, title, lang, client_id=None):
    me, org, m, p = W.ctx("edit")
    r, stop = _writable(org, assessment_id)
    if stop:
        return stop
    title = C.text(title, 120)
    if len(title) < 3:
        return C.fail("Name the project or the system (at least 3 characters).")
    lang, cl = "fr" if lang == "fr" else "en", Plan.get_client(org, client_id)
    if (title, lang, cl) != (r["title"], r["lang"], r["client"]):
        _touch(r, me, title=title, lang=lang, client=cl)
        W.log(org, me, "Changed a privacy assessment", title, "Language: %s." % ("French" if lang == "fr" else "English"))
    return C.ok()


@anvil.server.callable(require_user=True)
def pia_approve(assessment_id, name, job, next_review="", rev_seen=None):
    """The named sign-off. Needs every required answer, a score for every risk, and no unacceptable risk left on a project that goes ahead."""
    me, org, m, p = W.ctx("approve")
    r, stop = _writable(org, assessment_id)
    if stop:
        return stop
    name, job, err = D.signer(name, job)
    if err:
        return C.fail(err)
    when, err = D.years_from(next_review)
    if err:
        return C.fail(err)
    how = _approve(r, org, me, name, job, when, rev_seen)
    if isinstance(how, str):
        return C.fail(how)
    W.log(org, me, "Approved a privacy assessment", r["title"], "Version %d, by %s, %s. Next review %s." % (how, name, job, when))
    return C.ok(version=how)


@tables.in_transaction
def _approve(r, org, me, name, job, when, rev_seen):
    r = C.row_by_id(app_tables.assessments, r.get_id())   # as it is now, not as the caller read it
    answers, risks = r["answers"] or {}, r["risks"] or []
    if rev_seen is not None and int(rev_seen) != int(r["rev"] or 0):
        return "It changed since you opened it. Read it again, then approve."
    if r["status"] == "approved":
        return "This version is approved already."
    left = sum(missing(answers, risks).values())
    if left:
        return "%d %s still to fill in." % (left, "answer is" if left == 1 else "answers are")
    w = _worst(risks)
    if answers.get("personal") != "no" and answers.get("decision") in ("go", "change") and w and w[0] == "stop":
        return "One risk is still not acceptable after its measure. Choose a stronger measure, or decide to stop or wait."
    n = int(r["version"] or 0) + 1
    r.update(status="approved", version=n, approved_name=name, approved_title=job, approved_at=C.now(), approved_by=me, next_review=when)
    D.keep_version(org, "pia", r.get_id(), n, r["title"], r["lang"], {"answers": answers, "risks": risks, "actions": r["actions"] or [], "org": org["name"],
                                                                     "client": r["client"]["name"] if r["client"] is not None else "", "next": when.isoformat()},
                   name, job, "", me)
    return n


@anvil.server.callable(require_user=True)
def pia_archive(assessment_id, archived):
    me, org, m, p = W.ctx("manage")
    r = _row(org, assessment_id)
    r["archived"] = bool(archived)
    W.log(org, me, "Archived a privacy assessment" if archived else "Brought a privacy assessment back", r["title"])
    return C.ok()


@anvil.server.callable(require_user=True)
def pia_delete(assessment_id):
    me, org, m, p = W.ctx("manage")
    r = _row(org, assessment_id)
    if int(r["version"] or 0):
        return C.fail("It was approved before, so it has to stay on record. Archive it instead.")
    W.log(org, me, "Deleted a privacy assessment draft", r["title"])
    r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def pia_to_shelf(assessment_id):
    """Put the approved assessment on the evidence shelf, good until its next review. Ticks nothing."""
    me, org, m, p = W.ctx("edit")
    r = _row(org, assessment_id)
    if r["status"] != "approved":
        return C.fail("Approve the assessment first.")
    title = C.text("Privacy assessment: %s, version %d" % (r["title"], int(r["version"])), 140)
    if any((x["title"] or "") == title for x in app_tables.evidence.search(org=org)):
        return C.fail("This version is on the shelf already.")
    ev = app_tables.evidence.add_row(org=org, title=title, kind="report", link="", note="Kept in Clearstone, under Privacy assessments. Approved by %s, %s." % (r["approved_name"], r["approved_title"]),
                                     owner=me, issued=r["approved_at"].date(), expires=r["next_review"], share=False, archived=False, created=C.now(),
                                     created_by_name=C.name_of(me), updated=C.now(), is_demo=False)
    W.log(org, me, "Added evidence", title, "Expires %s." % r["next_review"])
    return C.ok(id=ev.get_id())


# ------------------------------------------------------------------ the document
def _say(fd, v, i, t):
    """An answer as HTML, or a visible blank."""
    if not _has(v):
        return "<span class='blank'>%s</span>" % e(t("blank"))
    names = {o[0]: o[1 + i] for o in (P.MET if fd["kind"] == "duty" else fd["options"])}
    if fd["kind"] == "many":
        return "<ul>%s</ul>" % "".join("<li>%s</li>" % e(names[k]) for k in v if k in names)
    if fd["kind"] == "one":
        return e(names.get(v, ""))
    if fd["kind"] == "duty":
        return "<b>%s</b>%s" % (e(names.get(v["v"], "")), "<div class='a'>%s</div>" % e(v["note"]) if v.get("note") else "")
    return "<div class='a'>%s</div>" % e(v)


def _lv(sev, lik, i):
    x = P.level(sev, lik)
    return "<span class='lv'>%s</span> (%d)" % (e(x[1 + i]), x[3]) if x else "<span class='blank'>?</span>"


def build_html(title, lang, body, state, history, user, org):
    """state: None for a draft, else {version, name, job, at, next}."""
    i = _i(lang)
    t = lambda k: P.DOC[k][i]   # noqa: E731
    answers, risks, actions = body["answers"], body["risks"], body["actions"]
    out = [D.strip(user, org), "<p class='m'>%s</p><h1>%s</h1><p>%s%s</p>" % (e(t("name")), e(title), e(body["org"]), " &middot; " + e(body["client"]) if body.get("client") else "")]
    if bool(org["is_sample"]):
        out.append("<p class='blank'>%s</p>" % e(t("example")))
    if state:
        out.append("<div class='sign'><b>%s %d</b><br>%s %s, %s, %s %s<br>%s: %s</div>" % (
            t("version"), state["version"], t("approved"), e(state["name"]), e(state["job"]), t("on"), D.day(state["at"], lang), t("next"), D.day(state["next"], lang)))
    out.append("<p class='m'>%s</p>" % e(t("review")))
    if answers.get("personal") != "no":
        w = _worst(risks)
        dec = P.FIELDS["decision"][1]
        out.append("<h2>%s</h2><p><b>%s:</b> %s</p><p><b>%s:</b> %s</p>" % (t("summary"), t("decision"), _say(dec, answers.get("decision"), i, t), t("highest"),
                                                                           e("%s (%d)" % (w[1 + i], w[3])) if w else "<span class='blank'>%s</span>" % t("blank")))
    else:
        out.append("<h2>%s</h2><p>%s</p>" % (t("summary"), t("noinfo")))
    for n, part in enumerate(parts_for(answers), 1):
        out.append("<h2>%d. %s</h2><p class='m'>%s: %s</p>" % (n, e(part["title"][i]), t("source"), e(P.GUIDE["title"][i].split(",")[0] + ", " + part["source"][i])))
        for fd in fields_for(part, answers):
            out.append("<div class='q'><b>%s</b>%s</div>" % (e(fd["label"][i]), _say(fd, answers.get(fd["key"]), i, t)))
        if part["key"] == "risks":
            if risks:
                out.append("<p class='m'>%s</p><table class='t'><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % (
                    t("matrix"), t("risk"), t("effect"), t("before"), t("measure"), t("after")))
                for x in risks:
                    out.append("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td><td>%s</td></tr>" % (
                        e(x["what"]), e(x["effect"]), _lv(x.get("sev"), x.get("lik"), i), e(x["measure"]), "<br><span class='m'>%s</span>" % e(x["keeper"]) if x.get("keeper") else "",
                        _lv(x.get("sev2"), x.get("lik2"), i)))
                out.append("</table>")
            else:
                out.append("<p class='blank'>%s</p>" % t("none_risks"))
        if part["key"] == "end":
            if actions:
                out.append("<table class='t'><tr><th>%s</th><th>%s</th><th>%s</th></tr>%s</table>" % (t("action"), t("keeper"), t("by"), "".join(
                    "<tr><td>%s%s</td><td>%s</td><td>%s</td></tr>" % ("&#10003; " if x.get("done") else "", e(x["what"]), e(x.get("who") or ""), D.day(x.get("by"), lang)) for x in actions)))
            else:
                out.append("<p class='m'>%s</p>" % t("none_actions"))
    if history:
        out.append("<h2>%s</h2><table class='t'>%s</table>" % (t("history"), "".join(
            "<tr><td>%s %d</td><td>%s, %s</td><td>%s</td></tr>" % (t("version"), v["version"], e(v["name"]), e(v["job"]), D.day(v["at"], lang)) for v in history)))
    out.append("<h2>%s</h2><ul>%s</ul><p class='m'>%s</p>" % (t("sources"), "".join(
        "<li><a href='%s'>%s</a>%s</li>" % (e(s["url"]), e(s["title"][i]), ". %s %s." % (t("checked"), D.day(P.CHECKED, lang)) if s is not P.LAW else "")
        for s in (P.GUIDE, P.TEMPLATE, P.LAW)), e(t("own"))))
    return D.page(lang, title, "" if state else t("draft"), "".join(out))


@anvil.server.callable(require_user=True)
def pia_document(assessment_id, version=0):
    """The document to print or save as PDF. version 0 = as it stands now (marked draft unless approved), else that approved version."""
    me, org, m, p = W.ctx()
    r = _row(org, assessment_id)
    key, history = r.get_id(), D.versions(org, "pia", r.get_id())
    number = int(version or 0) or (int(r["version"] or 0) if r["status"] == "approved" else 0)
    if number:
        v = app_tables.doc_versions.get(org=org, kind="pia", doc_key=key, version=number)
        if v is None:
            return C.fail("That version doesn't exist.")
        title, lang, body = v["title"], v["lang"], v["body"]
        state = {"version": number, "name": v["name"], "job": v["job"], "at": C.iso(v["at"]), "next": body.get("next")}
        history = [h for h in history if h["version"] <= number]
    else:
        title, lang, state = r["title"], r["lang"], None
        body = {"answers": r["answers"] or {}, "risks": r["risks"] or [], "actions": r["actions"] or [], "org": org["name"], "client": r["client"]["name"] if r["client"] is not None else ""}
    html = build_html(title, lang, body, state, history, me, org)
    W.log(org, me, "Downloaded a privacy assessment", title, "Version %d." % number if number else "Draft.")
    return anvil.BlobMedia("text/html", html.encode("utf-8"), name="%s-%s.html" % (D.slug(title, "assessment"), "v%d" % number if number else "draft"))
