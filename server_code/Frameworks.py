"""Compliance profile -> suggested frameworks -> the plan. Plus framework requirements a workspace ticks.

The profile is a short intake about the business (customers, what the product does, data, AI, regions, GxP
records, stage). suggest(profile) turns it into frameworks with a tier and the reasons, citing the answers.
apply_scope saves the profile and the chosen frameworks, then switches plan checklists in or out of scope:
a checklist the profile switched off carries na_reason starting with PROFILE_NA, so the profile only ever
switches back what it switched off itself (a person's own "not applicable" stays).

Requirement state lives in req_state (org, code, status open|met|na). Marking a requirement met or not
applicable needs the approve right; it is independent of the checklists behind it (they show the evidence).
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Plan
from . import Workspace as W
from .frameworks_data import FRAMEWORKS

BY_KEY = {f["key"]: f for f in FRAMEWORKS}
REQS = {r["code"]: (f, r) for f in FRAMEWORKS for r in f["reqs"]}
PROFILE_NA = "Profile:"
OLD_HIPAA_NA = "No United States patients or US covered-entity clients."

TIERS = [("law", "Required by law"), ("buyer", "Your buyers will ask"), ("rec", "Recommended"), ("later", "Not needed now")]
TIER_LABEL = dict(TIERS)
TIER_ORDER = {k: i for i, (k, _) in enumerate(TIERS)}

# The intake. kind: multi (tick any) or one (pick one). Option keys are stored in orgs.profile.
QUESTIONS = [
    {"key": "customers", "kind": "multi", "title": "Who pays you or signs the contract?",
     "hint": "Pick every kind of client you sell to now or in the next year.",
     "options": [("pharma", "Pharmaceutical or biotech companies"), ("providers", "Hospitals, clinics or health authorities"),
                 ("payers", "Insurers or benefit plans"), ("charities", "Patient groups or health charities"),
                 ("patients", "Patients or the public, directly")]},
    {"key": "users", "kind": "multi", "title": "Who uses the product?",
     "hint": "The people who talk to it or read its answers.",
     "options": [("patients", "Patients and caregivers"), ("hcp", "Doctors, nurses or pharmacists"), ("staff", "Our clients' office staff")]},
    {"key": "does", "kind": "multi", "title": "What does the product do?",
     "hint": "Be honest about the edge cases: these answers decide medical device and advertising rules.",
     "options": [("educate", "Answers general questions about a condition"),
                 ("support", "Supports patients on a prescribed therapy (onboarding, adherence, side effects, reimbursement)"),
                 ("promo", "Talks about a brand-name drug on the maker's behalf, to the public"),
                 ("triage", "Assesses symptoms or tells people what to do next"),
                 ("treat", "Recommends a treatment, dose or diagnosis for a specific person"),
                 ("cds", "Gives clinicians recommendations about a patient"),
                 ("monitor", "Collects readings from devices or wearables"),
                 ("research", "Collects data for clinical trials or real-world evidence")]},
    {"key": "data", "kind": "multi", "title": "What data does it handle?",
     "hint": "Count what users might say, not only what you ask for.",
     "options": [("phi", "Health information about identifiable people"), ("voice", "Voice recordings or video of users"),
                 ("minors", "Data about children or teens"), ("payment", "Payment card details")]},
    {"key": "ai", "kind": "multi", "title": "How do you use AI?",
     "hint": "Leave all unticked if there is no AI in the product.",
     "options": [("genai", "A large language model writes answers"), ("avatar", "A voice or video avatar talks to users"),
                 ("trained", "We train or fine-tune models on user or patient data"),
                 ("auto", "The AI makes decisions about people without a human check")]},
    {"key": "regions", "kind": "multi", "title": "Where are your users and their data?",
     "hint": "Regions decide which privacy and health laws apply.",
     "options": [(r, r) for r in W.REGIONS]},
    {"key": "gxp", "kind": "one", "title": "Will a pharma client use your records in regulated work?",
     "hint": "For example: adverse event reports, clinical trial data or quality records.",
     "options": [("no", "No"), ("unsure", "Not sure yet"), ("yes", "Yes")]},
    {"key": "stage", "kind": "one", "title": "Where are you now?",
     "hint": "Used to order the work, not to skip laws.",
     "options": [("prototype", "Prototype or MVP"), ("pilot", "First pilot with a client"), ("selling", "Selling to enterprise buyers"),
                 ("scale", "Many clients, scaling up")]},
]
Q_BY_KEY = {q["key"]: q for q in QUESTIONS}
LABEL = {(q["key"], k): v for q in QUESTIONS for k, v in q["options"]}

DEVICE_DOES = ("triage", "treat", "cds", "monitor")
HEALTH_DOES = ("educate", "support", "promo", "triage", "treat", "cds", "monitor", "research")


def clean_profile(p):
    """Only known keys and options survive."""
    p = p if isinstance(p, dict) else {}
    out = {}
    for q in QUESTIONS:
        keys = {k for k, _ in q["options"]}
        v = p.get(q["key"])
        if q["kind"] == "multi":
            out[q["key"]] = [k for k in (v if isinstance(v, (list, tuple)) else []) if k in keys]
        else:
            out[q["key"]] = v if v in keys else q["options"][0][0]
    return out


def default_profile(regions):
    """What a workspace starts with before anyone answers the intake (regions from the create form)."""
    p = clean_profile({"regions": regions or []})
    p["answered"] = False
    return p


def _said(key, *opts):
    return ", ".join('"%s"' % LABEL[(key, o)] for o in opts if (key, o) in LABEL)


def suggest(p):
    """[{key, tier, reasons[]}] for every framework, best tier first. Pure: depends on the profile only."""
    p = clean_profile(p)
    cu, us, does, data, ai, reg = (set(p["customers"]), set(p["users"]), set(p["does"]), set(p["data"]),
                                   set(p["ai"]), set(p["regions"]))
    canada = bool(reg & {"Canada", "Quebec", "Ontario"})
    phi = "phi" in data
    health = bool(does & set(HEALTH_DOES)) or phi
    patients = "patients" in us or "patients" in cu
    device = sorted(does & set(DEVICE_DOES))
    out = {}

    def put(key, tier, *reasons):
        out[key] = {"key": key, "tier": tier, "reasons": [r for r in reasons if r]}

    # privacy and health laws
    if canada:
        prov = sorted(reg & {"Quebec", "Ontario"})
        put("pipeda", "law", "You handle personal information in commercial activity in Canada%s." % (
            " (including %s)" % " and ".join(prov) if prov else ""))
    else:
        put("pipeda", "later", "Only if you have users or clients in Canada.")
    if "Quebec" in reg:
        put("law25", "law", "You have users or data in Québec. Health data is sensitive information under Law 25.")
        put("french", "law", "Products and contracts offered in Québec must be available in French.")
    else:
        put("law25", "later", "Only if you have users or data in Québec.")
        put("french", "later", "Only if you sell in Québec.")
    if "Ontario" in reg and phi and cu & {"providers"}:
        put("phipa", "law", "Ontario hospitals or clinics are clients and you handle their patients' health information: you act as their agent or service provider.")
    elif "Ontario" in reg and phi:
        put("phipa", "rec", "You handle health information in Ontario. PHIPA applies as soon as a hospital or clinic becomes a client.")
    else:
        put("phipa", "later", "Only for health information from Ontario health information custodians.")
    if "United States" in reg and phi and cu & {"providers", "payers"}:
        put("hipaa", "law", "You serve US users and sell to providers or health plans: for any US hospital, clinic or plan you are a business associate handling their patients' health information.")
    elif "United States" in reg and phi:
        put("hipaa", "buyer", "You handle US health information. Pharma hub programs often receive it from US pharmacies and providers, and a BAA will be asked for.")
    else:
        put("hipaa", "later", "Only for health information of US patients handled for US providers or health plans.")
    if "Europe" in reg:
        put("gdpr", "law", "You have users or clients in Europe%s." % (" and handle health data, a special category" if phi else ""))
        if ai:
            put("euaiact", "law", "You offer an AI system in Europe (%s)." % _said("ai", *sorted(ai)))
        else:
            put("euaiact", "later", "Only if the product uses AI.")
    else:
        put("gdpr", "later", "Only if you have users or clients in Europe.")
        put("euaiact", "later", "Only if you offer AI to people in Europe.")

    # medical device
    if device:
        put("device", "law", "You answered %s. That can make the software a medical device: get the status in writing before launch." % _said("does", *device))
        put("iso13485", "law", "A Class II or higher device needs an ISO 13485 quality system certified under MDSAP.")
        put("iec62304", "law", "The recognised lifecycle standard for medical device software.")
    elif health and (cu & {"pharma", "providers"}):
        put("device", "rec", "Your answers point to a non-device product, but pharma regulatory teams will ask. A short status memo settles it.")
        put("iso13485", "later", "Only if the product becomes a medical device.")
        put("iec62304", "later", "Only if the product becomes a medical device.")
    else:
        put("device", "later", "Only if the product diagnoses, triages, monitors or recommends treatment.")
        put("iso13485", "later", "Only if the product becomes a medical device.")
        put("iec62304", "later", "Only if the product becomes a medical device.")

    # pharma
    pharma = "pharma" in cu
    if p["gxp"] == "yes" or "research" in does:
        put("gxp", "buyer", "Your records feed regulated pharma work, so the client's QA will audit you as a GxP supplier.")
    elif p["gxp"] == "unsure" and pharma:
        put("gxp", "rec", "Ask each pharma client: if transcripts or adverse event forms feed pharmacovigilance or trials, Part 11 controls apply.")
    else:
        put("gxp", "later", "Only if a pharma client uses your records in regulated work.")
    if pharma and patients:
        put("pv", "buyer", "A pharma-funded channel that talks to patients must catch and forward adverse events; your contract will require it.")
    elif patients and health:
        put("pv", "rec", "Patients may mention side effects. Catching them is good practice and becomes a duty with the first pharma client.")
    else:
        put("pv", "later", "Only when patients talk to the product about medicines.")
    if "promo" in does:
        put("promo", "law", "Advertising a prescription drug to the public in Canada is limited to name, price and quantity.")
    elif pharma and does & {"support", "educate"}:
        put("promo", "buyer", "You speak for a pharma brand to patients. Its medical, legal and regulatory reviewers will check that this is support, not advertising.")
    else:
        put("promo", "later", "Only if you create content for pharma brands.")

    # security and AI
    enterprise = bool(cu & {"pharma", "providers", "payers"})
    if enterprise or p["stage"] in ("selling", "scale"):
        put("soc2", "buyer", "Vendor security teams at %s ask for a SOC 2 Type II report first." % (
            _said("customers", *sorted(cu & {"pharma", "providers", "payers"})) or "enterprise buyers"))
    else:
        put("soc2", "rec", "The most requested security report in North America once you sell to companies.")
    if "Europe" in reg:
        put("iso27001", "buyer", "European buyers and pharma headquarters usually ask for ISO 27001 rather than SOC 2.")
    elif pharma:
        put("iso27001", "rec", "Global pharma companies accept either SOC 2 or ISO 27001. Start with SOC 2 in North America and reuse the evidence later.")
    else:
        put("iso27001", "later", "Worth it when you sell to European or global companies.")
    if ai:
        put("aimgmt", "buyer" if enterprise else "rec", "You use AI (%s). Health buyers want to see who owns it and how it is tested." % _said("ai", *sorted(ai)))
    else:
        put("aimgmt", "later", "Only if the product uses AI.")
    if ai & {"genai", "avatar"}:
        put("owaspllm", "buyer" if enterprise else "rec", "A language model talks to users: pen testers and security reviewers test against this list.")
    else:
        put("owaspllm", "later", "Only if a language model talks to users.")
    if patients and enterprise:
        put("wcag", "buyer", "Patients use it and hospitals or pharma procurement require WCAG 2.1 or 2.2 AA.")
    elif patients:
        put("wcag", "rec", "Patients use it: accessibility keeps the product usable for everyone and is asked for by most institutions.")
    else:
        put("wcag", "later", "Mainly for products used by patients or the public.")
    res = [out[f["key"]] for f in FRAMEWORKS if f["key"] in out]
    res.sort(key=lambda s: TIER_ORDER[s["tier"]])
    return res


def default_selection(sugs):
    return [s["key"] for s in sugs if s["tier"] in ("law", "buyer", "rec")]


def flags(p):
    """Headline warnings shown with the suggestions."""
    p = clean_profile(p)
    out = []
    dev = [o for o in p["does"] if o in DEVICE_DOES]
    if dev:
        out.append({"tone": "warn", "title": "This may be a medical device",
                    "text": "You said it %s. Software that does this for a specific person is often Software as a Medical "
                            "Device in Canada, the US and the EU. Settle the status in writing before a pharma client asks."
                            % " and ".join(LABEL[("does", o)].lower() for o in dev)})
    if "promo" in p["does"]:
        out.append({"tone": "warn", "title": "Prescription drug advertising is restricted",
                    "text": "In Canada, public-facing content may only give a prescription drug's name, price and quantity. "
                            "Keep brand content for enrolled patients."})
    if "auto" in p["ai"]:
        out.append({"tone": "warn", "title": "Automated decisions need a human path",
                    "text": "Law 25 and the GDPR require telling people about decisions made only by automated processing, "
                            "and letting them ask for a human review."})
    if "minors" in p["data"]:
        out.append({"tone": "note", "title": "Children's data",
                    "text": "Consent from a parent is required for children under 14 in Québec (13 under US COPPA). Check "
                            "the age rules in each region."})
    return out


# ------------------------------------------------------------------ checklists in scope
def needed(code, p, sel):
    """True/False for checklists the profile decides; None for the core every product needs.
    Before the intake is answered only region-driven and specialist checklists are decided: AI and content
    checklists stay in scope until someone says there is no AI or no health content."""
    answered = bool((p or {}).get("answered"))
    if not answered and code in ("AI-01", "AI-02", "AI-03", "AI-04", "QC-03"):
        return None
    p = clean_profile(p)
    ai = bool(p["ai"])
    health = bool(set(p["does"]) & set(HEALTH_DOES)) or "phi" in p["data"]
    rules = {
        "HIPAA-01": "hipaa" in sel, "HIPAA-02": "hipaa" in sel,
        "PRIV-01": bool({"pipeda", "law25"} & set(sel)), "PRIV-02": "phipa" in sel,
        "QA-04": bool({"wcag", "french"} & set(sel)), "QC-03": health,
        "AI-01": ai, "AI-02": ai, "AI-04": ai, "AI-03": "pv" in sel,
        "SOC2-01": "soc2" in sel, "SOC2-02": "soc2" in sel, "ISMS-01": "iso27001" in sel,
        "GXP-01": "gxp" in sel, "REG-01": bool({"device", "iso13485", "iec62304"} & set(sel)),
        "GDPR-01": bool({"gdpr", "euaiact"} & set(sel)), "PROMO-01": "promo" in sel,
    }
    return rules.get(code)


WHY_OFF = {
    "HIPAA-01": "HIPAA isn't in your frameworks.", "HIPAA-02": "HIPAA isn't in your frameworks.",
    "PRIV-01": "No Canadian privacy law in your frameworks.", "PRIV-02": "PHIPA isn't in your frameworks.",
    "QA-04": "Neither accessibility nor French is in your frameworks.", "QC-03": "The product gives no health content.",
    "AI-01": "No AI in the product.", "AI-02": "No AI in the product.", "AI-04": "No AI in the product.",
    "AI-03": "Pharmacovigilance isn't in your frameworks.", "SOC2-01": "SOC 2 isn't in your frameworks.",
    "SOC2-02": "SOC 2 isn't in your frameworks.", "ISMS-01": "ISO 27001 isn't in your frameworks.",
    "GXP-01": "GxP isn't in your frameworks.", "REG-01": "Medical device rules aren't in your frameworks.",
    "GDPR-01": "No European users.", "PROMO-01": "No pharma brand content.",
}


def _profile_owned(r):
    reason = (r["na_reason"] or "") if r is not None else ""
    return reason.startswith(PROFILE_NA) or reason == OLD_HIPAA_NA


def apply_to_plan(org, user, p, sel, log=True):
    """Switch global checklists in or out of scope. Returns {"on": [codes], "off": [codes]}."""
    on, off = [], []
    for c in LB.GLOBAL:
        want = needed(c["code"], p, sel)
        if want is None:
            continue
        r = app_tables.list_state.get(org=org, client=None, code=c["code"])
        out_now = r is not None and r["applicable"] is False
        if not want and not out_now:
            row = r if r is not None else Plan.list_row(org, None, c["code"])
            row.update(applicable=False, na_reason="%s %s" % (PROFILE_NA, WHY_OFF.get(c["code"], "Not needed for your profile.")))
            off.append(c["code"])
        elif want and r is not None and out_now and _profile_owned(r):
            r.update(applicable=True, na_reason="")
            on.append(c["code"])
    if log and (on or off):
        W.log(org, user, "Plan scoped by the compliance profile", "%d in, %d out" % (len(on), len(off)),
              ("In scope: %s. " % ", ".join(on) if on else "") + ("Not applicable: %s." % ", ".join(off) if off else ""))
    return {"on": on, "off": off}


def profile_of(org):
    p = org["profile"] if org["profile"] else default_profile(org["regions"])
    p = dict(p)
    answered = bool(p.get("answered"))
    p = clean_profile(p)
    p["answered"] = answered
    return p


def selected_of(org, p=None):
    sel = org["frameworks"]
    if sel is None:
        return default_selection(suggest(p or profile_of(org)))
    return [k for k in sel if k in BY_KEY]


def setup_new(org, user, regions):
    """create_org: a default profile from the regions, its suggested frameworks, and the plan scoped to them."""
    p = default_profile(regions)
    sel = default_selection(suggest(p))
    org.update(profile=p, frameworks=sel)
    apply_to_plan(org, user, p, sel, log=False)


def regions_changed(org, user, regions):
    """Team page changed the regions: keep the profile in step and rescope."""
    p = profile_of(org)
    p["regions"] = [r for r in regions if r in W.REGIONS]
    sel = selected_of(org, p)
    org.update(profile=p)
    apply_to_plan(org, user, p, sel)


# ------------------------------------------------------------------ readiness
def _list_pct(code, sums, client_sums):
    """(pct, in_scope, per_client) for one checklist: global from the plan, per client averaged over clients."""
    if code in sums:
        s = sums[code]
        return s["pct"], s["in_scope"], False
    vals = client_sums.get(code) or []
    return (int(round(sum(vals) / len(vals))) if vals else 0), True, True


def _sums(org):
    scopes = Plan.all_states(org)
    items, lists = scopes.get("", ({}, {}))
    sums = {c["code"]: Plan.summarize(c, items, lists) for c in LB.GLOBAL}
    client_sums: dict = {}
    for cl in app_tables.clients.search(org=org, archived=False):
        ci, cls = scopes.get(cl.get_id(), ({}, {}))
        for c in LB.CLIENT:
            client_sums.setdefault(c["code"], []).append(Plan.summarize(c, ci, cls)["pct"])
    return sums, client_sums


def _req_states(org):
    return {r["code"]: r for r in app_tables.req_state.search(org=org)}


def _req_dict(f, rq, st, sums, client_sums, can_approve):
    r = st.get(rq["code"])
    status = (r["status"] if r is not None else "open") or "open"
    lists = []
    for code in rq["lists"]:
        c = LB.BY_CODE.get(code)
        if c is None:
            continue
        pct, in_scope, per_client = _list_pct(code, sums, client_sums)
        lists.append({"code": code, "title": c["title"], "pct": pct, "in_scope": in_scope, "per_client": per_client})
    live = [x for x in lists if x["in_scope"]]
    evidence = int(round(sum(x["pct"] for x in live) / len(live))) if live else 0
    return {"code": rq["code"], "title": rq["title"], "ask": rq["ask"], "framework": f["key"], "status": status,
            "met": status == "met", "na": status == "na", "by": (r["by_name"] or "") if r is not None else "",
            "at": C.iso(r["at"]) if r is not None else None, "note": (r["note"] or "") if r is not None else "",
            "lists": lists, "evidence": evidence, "can_approve": can_approve}


def _fw_roll(reqs):
    app = [r for r in reqs if not r["na"]]
    met = len([r for r in app if r["met"]])
    ev = int(round(sum(r["evidence"] for r in app) / len(app))) if app else 0
    return {"total": len(reqs), "applicable": len(app), "met": met, "na": len(reqs) - len(app),
            "pct": int(round(100.0 * met / len(app))) if app else 0, "evidence": ev}


def _fw_card(f, sug, sel, st, sums, client_sums, can_approve):
    reqs = [_req_dict(f, rq, st, sums, client_sums, can_approve) for rq in f["reqs"]]
    s = sug.get(f["key"]) or {"tier": "later", "reasons": []}
    tier = str(s["tier"])
    return {"key": f["key"], "name": f["name"], "short": f["short"], "kind": f["kind"], "tier": tier,
            "tier_label": TIER_LABEL[tier], "reasons": list(s["reasons"]), "selected": f["key"] in sel,
            "roll": _fw_roll(reqs), "reqs": reqs}


def framework_rows(org, me=None, p=None):
    """Every framework as a card dict (selected first, by tier). Used by the frameworks page, home and the report."""
    p = p or profile_of(org)
    sel = selected_of(org, p)
    sug = {s["key"]: s for s in suggest(p)}
    sums, client_sums = _sums(org)
    st = _req_states(org)
    m = W.member_row(org, me) if me is not None else None
    can_approve = bool(W.perms(m)["can_approve"]) if m is not None else False
    cards = [_fw_card(f, sug, sel, st, sums, client_sums, can_approve) for f in FRAMEWORKS]
    cards.sort(key=lambda c: (not c["selected"], TIER_ORDER[c["tier"]]))
    return cards


def summary_for(org, me):
    """Selected frameworks without their requirement lists (home, report)."""
    out = []
    for c in framework_rows(org, me):
        if c["selected"]:
            d = dict(c)
            d.pop("reqs")
            out.append(d)
    return out


# ------------------------------------------------------------------ callables
def _intake(p):
    return [{"key": q["key"], "kind": q["kind"], "title": q["title"], "hint": q["hint"],
             "options": [{"key": k, "label": v, "on": (k in p.get(q["key"], [])) if q["kind"] == "multi" else p.get(q["key"]) == k}
                         for k, v in q["options"]]} for q in QUESTIONS]


def _suggest_payload(p, sel):
    sugs = suggest(p)
    rows = []
    for s in sugs:
        f = BY_KEY[s["key"]]
        rows.append({"key": f["key"], "name": f["name"], "short": f["short"], "kind": f["kind"], "tier": s["tier"],
                     "tier_label": TIER_LABEL[s["tier"]], "reasons": s["reasons"], "on": f["key"] in sel,
                     "n_reqs": len(f["reqs"])})
    return {"suggestions": rows, "flags": flags(p), "tiers": [{"key": k, "label": v} for k, v in TIERS]}


def _plan_preview(p, sel):
    on = [c["code"] for c in LB.GLOBAL if needed(c["code"], p, sel) is not False]
    return {"in_scope": len(on), "total": len(LB.GLOBAL),
            "out": [{"code": c["code"], "title": c["title"]} for c in LB.GLOBAL if needed(c["code"], p, sel) is False]}


@anvil.server.callable(require_user=True)
def get_scope():
    me, org, m, perms = W.ctx()
    p = profile_of(org)
    sel = selected_of(org, p)
    d = {"ws": W.ws_dict(me), "intake": _intake(p), "answered": bool(p.get("answered")), "selected": sel,
         "preview": _plan_preview(p, sel)}
    d.update(_suggest_payload(p, sel))
    return d


@anvil.server.callable(require_user=True)
def preview_scope(profile):
    """Suggestions for answers that aren't saved yet (the intake's live preview)."""
    W.ctx()
    p = clean_profile(profile)
    p["answered"] = True
    sel = default_selection(suggest(p))
    d = _suggest_payload(p, sel)
    d["selected"] = sel
    d["preview"] = _plan_preview(p, sel)
    return d


@anvil.server.callable(require_user=True)
def apply_scope(profile, selected):
    me, org, m, perms = W.ctx("manage")
    p = clean_profile(profile)
    if not p["regions"]:
        return C.fail("Tick at least one region, so the plan knows which laws apply.")
    p["answered"] = True
    sel = [k for k in (selected or []) if k in BY_KEY]
    org.update(profile=p, frameworks=sel, regions=p["regions"])
    W.log(org, me, "Saved the compliance profile", org["name"],
          "Frameworks: %s." % (", ".join(BY_KEY[k]["short"] for k in sel) or "none"))
    changed = apply_to_plan(org, me, p, sel)
    return C.ok(ws=W.ws_dict(me), changed=changed, preview=_plan_preview(p, sel))


@anvil.server.callable(require_user=True)
def get_frameworks():
    me, org, m, perms = W.ctx()
    p = profile_of(org)
    cards = framework_rows(org, me, p)
    for c in cards:
        c.pop("reqs")
    return {"ws": W.ws_dict(me), "answered": bool(p.get("answered")), "frameworks": cards, "flags": flags(p)}


@anvil.server.callable(require_user=True)
def get_framework(key):
    me, org, m, perms = W.ctx()
    f = BY_KEY.get(key)
    if f is None:
        return C.fail("That framework doesn't exist.")
    p = profile_of(org)
    card = next(c for c in framework_rows(org, me, p) if c["key"] == key)
    card.update({"body": f["body"], "what": f["what"], "asks": f["asks"], "proof": f["proof"], "time": f["time"]})
    return {"ws": W.ws_dict(me), "framework": card, "can_manage": perms["can_manage"]}


@anvil.server.callable(require_user=True)
def set_framework(key, on):
    """Add a framework to the plan or take it out (owners and admins). Rescopes the checklists."""
    me, org, m, perms = W.ctx("manage")
    if key not in BY_KEY:
        return C.fail("That framework doesn't exist.")
    p = profile_of(org)
    sel = [k for k in selected_of(org, p) if k != key] + ([key] if on else [])
    org.update(frameworks=sel)
    W.log(org, me, "Added a framework" if on else "Removed a framework", BY_KEY[key]["short"])
    changed = apply_to_plan(org, me, p, sel)
    return C.ok(changed=changed)


@anvil.server.callable(require_user=True)
def set_requirement(code, action, note=""):
    """action: met | na | open. Met and not applicable need the approve right (a not-applicable needs a reason)."""
    me, org, m, perms = W.ctx("edit")
    if code not in REQS:
        return C.fail("That requirement doesn't exist.")
    if action not in ("met", "na", "open"):
        return C.fail("Unknown action.")
    if not perms["can_approve"]:
        raise anvil.server.PermissionDenied("You don't have the right to approve.")
    note = C.text(note, 500)
    if action == "na" and len(note) < 3:
        return C.fail("Say why this requirement doesn't apply.")
    r = app_tables.req_state.get(org=org, code=code)
    if r is None:
        r = app_tables.req_state.add_row(org=org, code=code, status="open", is_demo=False)
    if action == "open":
        r.update(status="open", by=None, by_name="", at=None, note=note)
    else:
        r.update(status=action, by=me, by_name=C.name_of(me), at=C.now(), note=note)
    f, rq = REQS[code]
    W.log(org, me, {"met": "Marked a requirement met", "na": "Marked a requirement not applicable",
                    "open": "Reopened a requirement"}[action], code, (rq["title"] + (". " + note if note else ""))[:500])
    return C.ok()
