"""Policy drafts in English and French, filled with the company's own answers.

One answer fills the same blank in every policy. A blank nobody filled stays a visible blank. Every page says "Draft, for legal review" until a
named person with the approve right approves that policy in that language; any later change to the text brings the mark back, and the approved
version stays in doc_versions. Free."""
import datetime as dt
import hashlib
import re
from html import escape as e

import anvil
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Docs as D
from . import Workspace as W
from . import policy_data as P

LANGS = ("en", "fr")
TOKEN = re.compile(r"\{(\w+)\}")
MAX_TEXT = 1200


def _i(lang):
    return 1 if lang == "fr" else 0


def _slot(key, lang):
    return "" if P.FACT[key][1] else lang


def facts(org):
    """{(key, '' or language): row}"""
    return {(r["key"], r["lang"] or ""): r for r in app_tables.policy_facts.search(org=org)}


def fact(org, key, lang):
    r = app_tables.policy_facts.get(org=org, key=key, lang=_slot(key, lang))
    return (r["value"] or "").strip() if r is not None else ""


def _values(org, lang, rows=None):
    rows = facts(org) if rows is None else rows
    out = {k[0]: (rows[(k[0], _slot(k[0], lang))]["value"] or "").strip() if (k[0], _slot(k[0], lang)) in rows else "" for k in P.FACTS}
    out["company"] = out["company"] or org["name"]
    return out


def used_facts(pol):
    seen = []
    for _, paras in pol["sections"]:
        for pair in paras:
            for k in TOKEN.findall(pair[0]):
                if k not in seen:
                    seen.append(k)
    return seen


def _sections(pol, lang, values, extra):
    """[(heading, [[("text"|"value"|"blank", str), ...] paragraph])]: what the page, the document and the fingerprint are made of."""
    i, out = _i(lang), []
    for head, paras in pol["sections"]:
        ps = []
        for pair in paras:
            bits, at = [], 0
            for m in TOKEN.finditer(pair[i]):
                bits.append(("text", pair[i][at:m.start()]))
                v = values.get(m.group(1), "")
                bits.append(("value", v) if v else ("blank", P.DOC["blank"][i] % P.FACT[m.group(1)][2][i].lower()))
                at = m.end()
            bits.append(("text", pair[i][at:]))
            ps.append([b for b in bits if b[1]])
        out.append((head[i], ps))
    if extra:
        out.append((P.DOC["extra"][i], [[("value", extra)]]))
    return out


def _print_of(sections):
    return hashlib.sha256(repr(sections).encode("utf-8")).hexdigest()


def _row(org, key, lang):
    return app_tables.policies.get(org=org, key=key, lang=lang)


def _state(org, pol, lang, values, r):
    sections = _sections(pol, lang, values, (r["extra"] or "").strip() if r is not None else "")
    blanks = sorted({b[1] for _, ps in sections for para in ps for b in para if b[0] == "blank"})
    approved = r is not None and bool(r["approved_hash"])
    same = approved and r["approved_hash"] == _print_of(sections)
    late = bool(same and r["next_review"] and r["next_review"] < dt.date.today())
    return sections, {"blanks": len(blanks), "version": int(r["version"] or 0) if r is not None else 0, "late": late,
                      "status": "approved" if same else "changed" if approved else "draft", "approved_name": (r["approved_name"] or "") if approved else "",
                      "approved_title": (r["approved_title"] or "") if approved else "", "approved_at": C.iso(r["approved_at"]) if approved else None,
                      "next_review": C.iso(r["next_review"]) if approved else None}


@anvil.server.callable(require_user=True)
def get_policies():
    me, org, m, p = W.ctx()
    rows = {(r["key"], r["lang"]): r for r in app_tables.policies.search(org=org)}
    fr = facts(org)
    vals = {lang: _values(org, lang, fr) for lang in LANGS}
    out = []
    for pol in P.POLICIES:
        d = {"key": pol["key"], "title": pol["title"][0], "for": pol["for"][0], "basis": pol["basis"][0]}
        for lang in LANGS:
            d[lang] = _state(org, pol, lang, vals[lang], rows.get((pol["key"], lang)))[1]
        out.append(d)
    return {"ws": W.ws_dict(me), "policies": out}


@anvil.server.callable(require_user=True)
def get_policy(key, lang="en"):
    me, org, m, p = W.ctx()
    pol = P.BY_KEY.get(key)
    if pol is None:
        return C.fail("That policy doesn't exist.")
    lang = "fr" if lang == "fr" else "en"
    i, rows = _i(lang), facts(org)
    values = _values(org, lang, rows)
    r = _row(org, key, lang)
    sections, st = _state(org, pol, lang, values, r)
    approved = {a["code"]: a["approved_text"] for a in app_tables.answers.search(org=org) if a["approved_text"]}
    fields = []
    for k in used_facts(pol):
        _, shared, label, help_, q = P.FACT[k]
        row = rows.get((k, _slot(k, lang)))
        saved = (row["value"] or "") if row is not None else ""
        other = "" if shared else ((rows[(k, "en" if lang == "fr" else "fr")]["value"] or "") if (k, "en" if lang == "fr" else "fr") in rows else "")
        fields.append({"key": k, "label": label[i], "help": help_[i] + ((" Vide : %s." if i else " Empty means %s.") % org["name"] if k == "company" and not saved else ""), "value": saved, "shared": shared, "filled": bool(values[k]), "by": (row["updated_by_name"] or "") if row is not None else "",
                       "other": other if not saved else "", "from_answer": approved.get(q, "") if q and not saved else "", "answer_code": q if q in approved else "", "can_edit": p["can_edit"]})
    return {"ws": W.ws_dict(me), "key": key, "lang": lang, "title": pol["title"][i], "for": pol["for"][0], "basis": pol["basis"][0], "items": list(pol["items"]), "state": st,
            "fields": fields, "extra": (r["extra"] or "") if r is not None else "", "sections": [{"head": h, "paras": [[list(b) for b in para] for para in ps]} for h, ps in sections],
            "print": _print_of(sections), "versions": D.versions(org, "policy", key + "|" + lang), "draft_mark": P.DOC["draft"][i], "can_edit": p["can_edit"], "can_approve": p["can_approve"],
            "me": me["display_name"] or ""}


@tables.in_transaction
def _write_fact(org, me, key, slot, value, old):
    r = app_tables.policy_facts.get(org=org, key=key, lang=slot)
    now_ = (r["value"] or "") if r is not None else ""
    if now_ == value:
        return "same", now_
    if now_ != old:
        return "conflict", now_
    if r is None:
        r = app_tables.policy_facts.add_row(org=org, key=key, lang=slot, is_demo=False)
    r.update(value=value, updated=C.now(), updated_by_name=C.name_of(me))
    return "saved", value


@anvil.server.callable(require_user=True)
def set_policy_fact(key, lang, value, old=""):
    me, org, m, p = W.ctx("edit")
    if key not in P.FACT:
        return C.fail("Unknown blank.")
    value = C.text(value, MAX_TEXT, multiline=True)
    how, now_ = _write_fact(org, me, key, _slot(key, "fr" if lang == "fr" else "en"), value, C.text(old, MAX_TEXT, multiline=True))
    if how == "conflict":
        return dict(C.fail("Someone else filled this in while you were writing. Check their text, then add yours."), conflict=True, value=now_)
    if how == "saved":
        W.log(org, me, "Filled in a policy answer", P.FACT[key][2][0], value[:200])
    return C.ok(value=now_)


@tables.in_transaction
def _policy_row(org, key, lang, **vals):
    r = _row(org, key, lang)
    if r is None:
        r = app_tables.policies.add_row(org=org, key=key, lang=lang, extra="", version=0, approved_hash="", is_demo=False)
    if vals:
        r.update(**vals)
    return r


@anvil.server.callable(require_user=True)
def set_policy_extra(key, lang, value, old=""):
    """The company's own paragraph at the end of one policy, in one language."""
    me, org, m, p = W.ctx("edit")
    if key not in P.BY_KEY or lang not in LANGS:
        return C.fail("That policy doesn't exist.")
    value = C.text(value, 3000, multiline=True)
    r = _row(org, key, lang)
    now_ = (r["extra"] or "") if r is not None else ""
    if now_ == value:
        return C.ok(value=now_)
    if now_ != C.text(old, 3000, multiline=True):
        return dict(C.fail("Someone else changed this while you were writing. Check their text, then add yours."), conflict=True, value=now_)
    _policy_row(org, key, lang, extra=value, updated=C.now(), updated_by_name=C.name_of(me))
    W.log(org, me, "Changed a policy", "%s (%s)" % (P.BY_KEY[key]["title"][0], lang.upper()), value[:200])
    return C.ok(value=value)


@anvil.server.callable(require_user=True)
def approve_policy(key, lang, name, job, next_review="", print_seen=""):
    """The named approval of one policy in one language. It covers exactly the text that was on the screen."""
    me, org, m, p = W.ctx("approve")
    if key not in P.BY_KEY or lang not in LANGS:
        return C.fail("That policy doesn't exist.")
    name, job, err = D.signer(name, job)
    if err:
        return C.fail(err)
    when, err = D.years_from(next_review)
    if err:
        return C.fail(err)
    pol = P.BY_KEY[key]
    sections, st = _state(org, pol, lang, _values(org, lang), _row(org, key, lang))
    if print_seen != _print_of(sections):
        return C.fail("The text changed since you opened it. Read it again, then approve.")
    if st["blanks"]:
        return C.fail("%d %s still empty. Fill %s in first." % (st["blanks"], "blank is" if st["blanks"] == 1 else "blanks are", "it" if st["blanks"] == 1 else "them"))
    if st["status"] == "approved":
        return C.fail("This text is approved already.")
    n = st["version"] + 1
    _policy_row(org, key, lang, version=n, approved_hash=_print_of(sections), approved_name=name, approved_title=job, approved_at=C.now(), next_review=when)
    D.keep_version(org, "policy", key + "|" + lang, n, pol["title"][_i(lang)], lang, {"sections": [[h, [[list(b) for b in para] for para in ps]] for h, ps in sections], "org": org["name"],
                                                                                    "next": when.isoformat()}, name, job, "", me)
    W.log(org, me, "Approved a policy", "%s (%s)" % (pol["title"][0], lang.upper()), "Version %d, by %s, %s. Next review %s." % (n, name, job, when))
    return C.ok(version=n)


@anvil.server.callable(require_user=True)
def policy_document(key, lang="en", version=0):
    """The policy to print or save as PDF. version 0 = as it reads now."""
    me, org, m, p = W.ctx()
    pol = P.BY_KEY.get(key)
    if pol is None:
        return C.fail("That policy doesn't exist.")
    lang = "fr" if lang == "fr" else "en"
    i = _i(lang)
    sections, st = _state(org, pol, lang, _values(org, lang), _row(org, key, lang))
    number, line, name = int(version or 0) or (st["version"] if st["status"] == "approved" else 0), "", org["name"]
    if number:
        v = app_tables.doc_versions.get(org=org, kind="policy", doc_key=key + "|" + lang, version=number)
        if v is None:
            return C.fail("That version doesn't exist.")
        sections, name = [(h, ps) for h, ps in v["body"]["sections"]], v["body"].get("org") or name
        line = P.DOC["approved"][i] % (number, v["name"], v["job"], D.day(v["at"], lang), D.day(v["body"].get("next"), lang))
    out = [D.strip(me, org), "<p class='m'>%s</p><h1>%s</h1>" % (e(name), e(pol["title"][i]))]
    if bool(org["is_sample"]):
        out.append("<p class='blank'>%s</p>" % e(P.DOC["example"][i]))
    if line:
        out.append("<div class='sign'>%s</div>" % e(line))
    for head, paras in sections:
        out.append("<h2>%s</h2>" % e(head))
        for para in paras:
            out.append("<p class='a'>%s</p>" % "".join("<span class='blank'>[%s]</span>" % e(b[1]) if b[0] == "blank" else e(b[1]) for b in para))
    out.append("<p class='m' style='margin-top:34px'>%s<br>%s</p>" % (e(P.DOC["basis"][i] % pol["basis"][i]), e(P.DOC["foot"][i])))
    W.log(org, me, "Downloaded a policy", "%s (%s)" % (pol["title"][0], lang.upper()), "Version %d." % number if number else "Draft.")
    return anvil.BlobMedia("text/html", D.page(lang, "%s, %s" % (pol["title"][i], name), "" if number else P.DOC["draft"][i], "".join(out)).encode("utf-8"),
                           name="%s-%s-%s.html" % (D.slug(pol["title"][i], key), lang, "v%d" % number if number else "draft"))
