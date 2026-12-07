"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "Bob", "a name comes from the email when none is set"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- Clearstone: workspaces, plan, RBAC
LB = M["Library"]
assert len(LB.CHECKLISTS) >= 30 and len(LB.ITEMS) >= 300 and len(LB.QUESTIONS) >= 40
assert call("library_stats")["items"] == len(LB.ITEMS)
as_user(None)
assert denied("get_home") and denied("get_plan") and denied("create_org", "X")
as_user(ana)
assert call("get_home")["ws"] is None, "no workspace yet"
assert denied("get_plan"), "plan needs a workspace"
bad(call("create_org", " "))
ws = ok(call("create_org", "Acme Health AI", "Avatar agents", "cloud", ["Canada", "Quebec"]))["ws"]
assert ws["role"] == "owner" and ws["can_approve"] and ws["can_manage"]
plan = call("get_plan")
assert len(plan["milestones"]) == 6 and plan["overall"]["pct"] == 0
hip = [x for m in plan["milestones"] for x in m["lists"] if x["code"] == "HIPAA-01"][0]
assert not hip["in_scope"], "HIPAA is out of scope without US data"
lst = call("get_list", "BCK-01")
assert lst["list"]["total"] == len(LB.BY_CODE["BCK-01"]["items"]) and not lst["items"][0]["done"]
code0 = lst["items"][0]["code"]
bad(call("get_list", "NOPE-01"))
bad(call("get_list", "CQ-01"), "client checklists need a client")
# tick + maker-checker
ok(call("set_item", code0, None, "done"))
r = bad(call("set_item", code0, None, "verify"))
assert "maker-checker" in r["error"]
ok(call("set_item", code0, None, "evidence", "Restore drill report 2026-11"))
# invite bob as contributor without approve, carl as approver
inv = ok(call("invite", "bob@example.com", "contributor", False))["code"]
carl = person("carl@example.com", "Carl")
inv2 = ok(call("invite", "", "admin", True))["code"]
bad(call("invite", "not-an-email", "viewer"))
as_user(bob)
bad(call("join_org", "CS-WRONG"))
ws_b = ok(call("join_org", inv))["ws"]
assert ws_b["role"] == "contributor" and not ws_b["can_approve"]
bad(call("join_org", inv), "codes are single-use")
assert denied("set_item", code0, None, "verify"), "no approve right"
assert denied("sign_off", "BCK-01", None), "no approve right"
assert denied("invite", "x@example.com", "viewer"), "contributors can't invite"
ok(call("set_item", lst["items"][1]["code"], None, "done"))
as_user(carl)
assert ok(call("join_org", inv2))["ws"]["can_approve"]
ok(call("set_item", code0, None, "verify"))
assert T.item_state.get(code=code0)["verified_by_name"] == "Carl"
# sign-off is independent of item ticks
ok(call("sign_off", "BCK-01", None, "Reviewed in the DR meeting"))
lst2 = call("get_list", "BCK-01")
assert lst2["list"]["signed_off"] and lst2["list"]["done"] == 2, "sign-off does not tick items"
assert lst2["list"]["report_done"] == lst2["list"]["applicable"] and lst2["list"]["pct"] == 100, "reports count it as done"
assert len([i for i in lst2["items"] if not i["done"]]) == lst2["list"]["total"] - 2, "items stay open"
bad(call("sign_off", "BCK-01", None), "already signed off")
# revoking approve keeps past approvals
as_user(ana)
team = call("get_team")
carl_m = [x for x in team["members"] if x["name"] == "Carl"][0]
ok(call("set_member", carl_m["id"], "contributor", False))
lst3 = call("get_list", "BCK-01")
assert lst3["list"]["signed_off"] and lst3["list"]["signed_by"] == "Carl", "past sign-off stays after revoke"
assert T.item_state.get(code=code0)["status"] == "verified", "past verification stays after revoke"
as_user(carl)
assert denied("sign_off", "DR-01", None), "revoked right stops new approvals"
as_user(ana)
me_m = [x for x in team["members"] if x["you"]][0]
bad(call("set_member", me_m["id"], "admin", True), "last owner stays")
bad(call("reopen_list", "BCK-01", None, ""))
ok(call("reopen_list", "BCK-01", None, "New backup vendor"))
assert not call("get_list", "BCK-01")["list"]["signed_off"]
# n/a, custom items, applicability
bad(call("set_item", lst["items"][2]["code"], None, "na", ""))
ok(call("set_item", lst["items"][2]["code"], None, "na", "We keep no backups of transcripts"))
cc = ok(call("add_custom_item", "BCK-01", None, "Back up the avatar voice models", "Weekly", "", "do"))["code"]
assert any(i["code"] == cc and i["custom"] for i in call("get_list", "BCK-01")["items"])
ok(call("delete_custom_item", cc, None))
bad(call("set_applicable", "PEN-01", None, False, ""))
ok(call("set_applicable", "HIPAA-01", None, True))
# clients
bad(call("add_client", " "))
cid = ok(call("add_client", "Test Pharma", "pharma", "security@x", "2027-01-15", ""))["id"]
cp = call("get_client_page", cid)
assert len(cp["client"]["lists"]) == 4 and cp["client"]["days"] is not None
cq = call("get_list", "CQ-01", cid)
ok(call("set_item", cq["items"][0]["code"], cid, "done"))
assert call("get_list", "CQ-01", cid)["list"]["done"] == 1
assert call("get_list", "BCK-01")["list"]["done"] == 2, "client ticks don't touch the global plan"
assert denied("set_item", "BCK-01.01", cid, "done"), "global item can't be ticked in a client scope"
assert denied("set_item", "CQ-01.01", None, "done"), "client item needs a client"
# questions + answers
qs = call("get_questions")
assert qs["counts"]["total"] == len(LB.QUESTIONS) and qs["questions"][0]["code"] == "Q-01"
ok(call("save_answer", "Q-01", "AES-256 at rest, TLS 1.2+ in transit."))
assert call("get_questions")["questions"][0]["answer"].startswith("AES")
bad(call("save_answer", "Q-999", "x"))
pack = call_media = anvil.server.call("export_answer_pack", "html")
html = pack.get_bytes().decode("utf-8")
assert "Acme Health AI" in html and "AES-256 at rest" in html and "Is our data secure" in html and "Not answered yet" in html
assert "<script" not in html.lower()
csvm = anvil.server.call("export_answer_pack", "csv")
assert csvm.get_bytes().decode("utf-8").splitlines()[0].startswith("code,theme,who_asks,question")
# home + report + audit chain
h = call("get_home")
assert h["ws"]["name"] == "Acme Health AI" and len(h["milestones"]) == 6 and h["big"][0]["code"] == "Q-01"
rep = call("get_report")
assert rep["overall"]["applicable"] > 300 and rep["frameworks"] and rep["clients"][0]["name"] == "Test Pharma"
au = call("get_audit")
assert au["total"] >= 15 and au["rows"][0]["seq"] == au["total"]
v = ok(call("verify_audit"))
assert v["intact"] and v["checked"] == au["total"], v
row = T.audit.get(seq=3, org=T.orgs.get(name="Acme Health AI"))
row["detail"] = "tampered"
assert call("verify_audit")["intact"] is False, "the hash chain catches an edited entry"
# with the App Secret audit_key, new entries are HMAC-signed; a forger without the key can't recompute them
anvil.secrets.SECRETS["audit_key"] = "test-audit-key-0123456789"
row["detail"] = row["detail"]
ws_k = ok(call("create_org", "Keyed Co", "", "cloud", ["Canada"]))["ws"]
ok(call("save_answer", "Q-01", "=HYPERLINK(\"http://evil\")"))
vk = ok(call("verify_audit"))
assert vk["intact"] and vk["keyed"] and vk["signed"] == vk["checked"] and vk["head"], vk
korg = T.orgs.get(name="Keyed Co")
krow = T.audit.get(seq=1, org=korg)
import hashlib as _h
krow["detail"] = "forged"
raw = "|".join(["", "1", krow["when"].strftime("%Y-%m-%dT%H:%M:%SZ"), krow["user_name"], krow["action"], krow["target"], "forged"])
krow["hash"] = _h.sha256(raw.encode()).hexdigest()
assert call("verify_audit")["intact"] is False, "re-hashing without the key is caught"
assert "'=HYPERLINK" in anvil.server.call("export_answer_pack", "csv").get_bytes().decode(), "CSV formulas are neutralised"
del anvil.secrets.SECRETS["audit_key"]
ok(call("switch_org", ws["id"]))
# viewers read only
dora = person("dora@example.com", "Dora")
as_user(ana)
ok(call("set_item", code0, None, "unverify"))
inv3 = ok(call("invite", "dora@example.com", "viewer", True))["code"]
as_user(dora)
assert not ok(call("join_org", inv3))["ws"]["can_approve"], "viewers never approve"
assert denied("set_item", code0, None, "done")
assert call("get_plan")["overall"]["applicable"] > 0
# a second workspace with sample progress + switching
as_user(dora)
ws2 = ok(call("create_org", "Dora's sample", "", "anvil", ["Canada", "United States"], True))["ws"]
assert ws2["sample"] and len(ws2["orgs"]) == 2
sp = call("get_home")
assert sp["overall"]["done"] > 50 and len(sp["clients"]) == 2, "sample progress loaded"
assert call("get_report")["stack"]["gaps"], "stack gaps for the chosen stack"
ok(call("switch_org", ws_b["id"]))
assert call("get_ws")["name"] == "Acme Health AI"
as_user(bob)
bad(call("switch_org", ws2["id"]), "not a member")
# compliance profile -> frameworks -> plan scope; framework requirements
FW = M["Frameworks"]
as_user(ana)
ok(call("switch_org", ws["id"]))
sc = call("get_scope")
assert len(sc["intake"]) == 8 and not sc["answered"] and "pipeda" in sc["selected"] and "law25" in sc["selected"]
assert "hipaa" not in sc["selected"], "no US data, no HIPAA"
med = {"customers": ["pharma", "providers"], "users": ["patients"], "does": ["educate", "support", "triage"],
       "data": ["phi", "voice"], "ai": ["genai", "avatar"], "regions": ["Canada", "Quebec", "Ontario", "United States"],
       "gxp": "unsure", "stage": "pilot", "junk": 1}
pv = call("preview_scope", med)
tiers = {x["key"]: x["tier"] for x in pv["suggestions"]}
assert tiers["device"] == "law" and tiers["hipaa"] == "law" and tiers["phipa"] == "law" and tiers["soc2"] == "buyer", tiers
assert tiers["pv"] == "buyer" and tiers["promo"] == "buyer" and tiers["gdpr"] == "later" and tiers["gxp"] == "rec", tiers
assert any("medical device" in f["title"] for f in pv["flags"])
assert FW.clean_profile({"does": ["nope", "treat"], "gxp": "maybe"}) ["does"] == ["treat"]
bad(call("apply_scope", dict(med, regions=[]), ["soc2"]), "regions required")
assert denied("apply_scope", med, ["junk"]) is False
as_user(bob)
assert denied("apply_scope", med, ["soc2"]), "contributors can't change the profile"
assert denied("set_requirement", "SOC2.CC6", "met"), "marking met needs the approve right"
as_user(ana)
sel = pv["selected"] + ["nonsense"]
r = ok(call("apply_scope", med, sel))
plan = {x["code"]: x for m in call("get_plan")["milestones"] for x in m["lists"]}
assert plan["HIPAA-01"]["in_scope"] and plan["REG-01"]["in_scope"] and plan["PROMO-01"]["in_scope"]
assert not plan["GDPR-01"]["in_scope"] and plan["GDPR-01"]["na_reason"].startswith("Profile:")
assert T.orgs.get(name="Acme Health AI")["frameworks"] == pv["selected"], "unknown keys dropped"
# a person's own not-applicable survives the profile; the profile only switches back what it switched off
ok(call("set_applicable", "PEN-01", None, False, "Pen test bought by the client"))
ok(call("apply_scope", dict(med, regions=["Canada"]), pv["selected"]))
assert not {x["code"]: x for m in call("get_plan")["milestones"] for x in m["lists"]}["PEN-01"]["in_scope"]
ok(call("set_applicable", "PEN-01", None, True))
fws = call("get_frameworks")
assert fws["answered"] and fws["frameworks"][0]["selected"] and "reqs" not in fws["frameworks"][0]
bad(call("get_framework", "nope"))
f1 = call("get_framework", "soc2")["framework"]
assert len(f1["reqs"]) == 15 and f1["roll"]["met"] == 0 and f1["reqs"][0]["lists"][0]["code"] == "GOV-01"
bad(call("set_requirement", "NOPE.1", "met"))
bad(call("set_requirement", "SOC2.CC6", "na", ""), "n/a needs a reason")
ok(call("set_requirement", "SOC2.CC6", "met", "Access review Q4"))
ok(call("set_requirement", "SOC2.P", "na", "Privacy category not in the audit scope"))
f2 = call("get_framework", "soc2")["framework"]
assert f2["roll"]["met"] == 1 and f2["roll"]["na"] == 1 and f2["roll"]["applicable"] == 14
cc6 = [q for q in f2["reqs"] if q["code"] == "SOC2.CC6"][0]
assert cc6["by"] == "Ana" and cc6["note"] == "Access review Q4"
ok(call("set_requirement", "SOC2.CC6", "open"))
assert call("get_framework", "soc2")["framework"]["roll"]["met"] == 0
ok(call("set_framework", "gdpr", True))
assert {x["code"]: x for m in call("get_plan")["milestones"] for x in m["lists"]}["GDPR-01"]["in_scope"]
bad(call("set_framework", "nope", True))
assert call("get_home")["frameworks"] and call("get_report")["frameworks"][0]["roll"]["applicable"] > 0
# the Medical Advisor example
as_user(dora)
ex = ok(call("create_example"))["ws"]
assert ex["name"] == "Medical Advisor (example)" and ex["sample"]
eo = T.orgs.get(name="Medical Advisor (example)")
assert eo["profile"]["answered"] and "soc2" in eo["frameworks"] and "iso27001" not in eo["frameworks"]
ep = {x["code"]: x for m in call("get_plan")["milestones"] for x in m["lists"]}
assert ep["REG-01"]["in_scope"] and ep["HIPAA-01"]["in_scope"] and not ep["GDPR-01"]["in_scope"] and not ep["ISMS-01"]["in_scope"]
efw = call("get_frameworks")
assert sum(f["roll"]["met"] for f in efw["frameworks"] if f["selected"]) == len(M["Sample"].EXAMPLE_MET)
assert len(call("get_home")["clients"]) == 2 and call("get_home")["answered"]
print("example frameworks:", len(eo["frameworks"]))
# every requirement points at real checklists and unique codes
codes = [r["code"] for f in FW.FRAMEWORKS for r in f["reqs"]]
assert len(codes) == len(set(codes)), "duplicate requirement code"
for f in FW.FRAMEWORKS:
    for r in f["reqs"]:
        assert r["lists"] and all(c in LB.BY_CODE for c in r["lists"]), r["code"]

# demo people
as_user(admin)
ok(call("demo_remove"))
assert not T.users.search(is_demo=True) and M["DemoData"].state() == "removed"
ok(call("demo_load"))
assert len(T.users.search(is_demo=True)) == len(M["DemoData"].DEMO_USERS)

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- schema check (App Board): names only, never data
r = anvil.server.ENDPOINTS["/schema-check"](tables="users, orgs,no_such_table")
json.dumps(r)
assert "email" in r["tables"]["users"] and "name" in r["tables"]["orgs"] and r["tables"]["no_such_table"] is None, r

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "get_me", "session_ping", "submit_feedback", "library_stats", "library_sources", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm", "subscription_status", "subscription_confirm", "items_status", "items_checkout", "items_confirm"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
