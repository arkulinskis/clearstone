"""What the printed documents share: the page around them, a consultant's own branding, and the store of approved versions.

An approved version is frozen: doc_versions keeps the whole text as it was, with the name and title the approver typed, so later edits
(or taking away someone's approve right) never change what was approved."""
import re
from html import escape as e

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Lifetime
from . import Pack
from . import Workspace as W

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def day(value, lang="en"):
    """A date or an ISO string, written out in the document's language."""
    iso = (C.iso(value) or "")[:10] if value else ""
    if len(iso) != 10:
        return ""
    y, m, d = (int(x) for x in iso.split("-"))
    if lang == "fr":
        return "%s %s %d" % ("1er" if d == 1 else d, MONTHS_FR[m - 1], y)
    names = "January February March April May June July August September October November December".split()
    return "%d %s %d" % (d, names[m - 1], y)


# ------------------------------------------------------------------ branding (a person's own, on the files they download)
def _luminance(hexa):
    out = []
    for i in (1, 3, 5):
        c = int(hexa[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def readable(hexa):
    """Dark enough to be text on white paper (WCAG AA, 4.5 to 1)."""
    return 1.05 / (_luminance(hexa) + 0.05) >= 4.5


def brand_allowed(user, org):
    return Pack.user_unlocked(user) or Pack.unlocked(org, user)


def brand_of(user, org):
    b = (user["brand"] or {}) if user is not None else {}
    return b if b.get("name") and brand_allowed(user, org) else None


@anvil.server.callable(require_user=True)
def get_brand():
    me = C.require_user()
    b = me["brand"] or {}
    org, m = W.current(me)
    allowed = brand_allowed(me, org) if org is not None else Pack.user_unlocked(me)
    return C.ok(name=b.get("name", ""), color=b.get("color", "#22314f"), line=b.get("line", ""), allowed=allowed)


@anvil.server.callable(require_user=True)
def save_brand(name, color="", line=""):
    """The name, colour and line on top of the documents this person downloads. An empty name takes it off."""
    me = C.require_user()
    org, m = W.current(me)
    if not (Pack.user_unlocked(me) or (org is not None and Pack.unlocked(org, me))):
        return dict(C.fail("Your own name on documents is part of the Buyer Room pack."), locked=True)
    name, color = C.text(name, 80), C.text(color, 7).lower() or "#22314f"
    if not re.match(r"^#[0-9a-f]{6}$", color):
        return C.fail("Write the colour as six digits, such as #22314f.")
    if not readable(color):
        return C.fail("That colour is too light to read on white paper. Pick a darker one.")
    me["brand"] = {"name": name, "color": color, "line": C.text(line, 160)} if name else None
    return C.ok()


def strip(user, org):
    """The branded line on top of a document, or nothing."""
    b = brand_of(user, org)
    if not b:
        return ""
    return "<div style='border-left:6px solid %s;padding:2px 0 2px 12px;margin:0 0 26px'><b style='color:%s;font-size:1.05rem'>%s</b>%s</div>" % (
        b["color"], b["color"], e(b["name"]), "<br><span style='font-size:.85rem'>%s</span>" % e(b["line"]) if b.get("line") else "")


# ------------------------------------------------------------------ the page
CSS = """body{font:15px/1.6 system-ui,'Segoe UI',Arial,sans-serif;color:#1f2937;background:#fff;max-width:820px;margin:36px auto;padding:0 24px}
h1{font-size:2rem;line-height:1.15;letter-spacing:-.02em;margin:0 0 6px}h2{font-size:1.25rem;margin:34px 0 6px;padding-bottom:6px;border-bottom:2px solid #1f2937;break-after:avoid}
h3{font-size:1rem;margin:20px 0 4px;break-after:avoid}p{margin:6px 0}.m{color:#515b6c;font-size:.86rem}.a{white-space:pre-wrap;overflow-wrap:anywhere}
.blank{color:#8a3b00;border-bottom:2px dotted #8a3b00}.mark{color:#8a3b00;font-weight:600;font-size:.86rem;border-bottom:1px solid #e3e8ef;padding:0 0 8px;text-align:left}
table.t{width:100%;border-collapse:collapse;font-size:.88rem;margin:10px 0}table.t th{text-align:left;border-bottom:2px solid #1f2937;padding:6px 8px 6px 0;vertical-align:bottom}
table.t td{border-bottom:1px solid #d9dee7;padding:8px 8px 8px 0;vertical-align:top;overflow-wrap:anywhere}table.t tr{break-inside:avoid}
table.page{width:100%;border-collapse:collapse}table.page>thead td,table.page>tbody>tr>td{padding:0}.lv{font-weight:600;white-space:nowrap}
.q{break-inside:avoid;margin:14px 0}.q b{display:block}.sign{border:1px solid #1f2937;padding:14px 16px;margin:14px 0;break-inside:avoid}a{color:#1d4ed8}
@media(max-width:600px){table.t{display:block;overflow-x:auto}}@media print{body{margin:0;padding:0;max-width:none}a{color:inherit}}"""


def page(lang, title, mark, body):
    """`mark` repeats at the top of every printed page (a table head does that in every browser)."""
    return ("<!doctype html><html lang='%s'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<meta name='color-scheme' content='light'><title>%s</title><style>%s</style></head><body><table class='page' role='presentation'><thead><tr><td>%s</td></tr></thead>"
            "<tbody><tr><td>%s</td></tr></tbody></table></body></html>") % (lang, e(title), CSS, "<div class='mark'>%s</div>" % e(mark) if mark else "", body)


def slug(text, fallback="document"):
    return re.sub(r"-+", "-", "".join(ch if ch.isalnum() and ch.isascii() else "-" for ch in (text or "").lower())).strip("-")[:60] or fallback


# ------------------------------------------------------------------ approved versions
def keep_version(org, kind, key, number, title, lang, body, name, job, note, user):
    app_tables.doc_versions.add_row(org=org, kind=kind, doc_key=key, version=number, title=title, lang=lang, body=body, name=name, job=job,
                                    note=note, at=C.now(), by=user, is_demo=False)


def versions(org, kind, key):
    return [{"version": int(v["version"]), "name": v["name"] or "", "job": v["job"] or "", "at": C.iso(v["at"]), "note": v["note"] or "", "lang": v["lang"] or "en",
             "title": v["title"] or ""} for v in app_tables.doc_versions.search(tables.order_by("version", ascending=False), org=org, kind=kind, doc_key=key)]


def signer(name, job):
    """(name, title, error) for a named sign-off."""
    name, job = C.text(name, 80), C.text(job, 80)
    if len(name) < 3 or "@" in name:
        return "", "", "Write your full name, as it should appear on the document."
    if len(job) < 2:
        return "", "", "Write your title, so a reader knows why your approval counts."
    return name, job, None


def years_from(iso_day, fallback_days=365):
    """(date, error) for a next review date."""
    import datetime as dt
    today = dt.date.today()
    if not iso_day:
        return today + dt.timedelta(days=fallback_days), None
    try:
        d = dt.date.fromisoformat(str(iso_day)[:10])
    except ValueError:
        return None, "That review date doesn't look right."
    if d <= today:
        return None, "Pick a review date in the future."
    if (d - today).days > 1100:
        return None, "Pick a review date within three years."
    return d, None
