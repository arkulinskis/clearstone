"""Page addresses: #name/arg1/arg2 -> a page Form (open_form), with sign-in rules.

Links in templates are plain <a href="#home">; code calls router.go("item", id).

    PAGES[name] = (who may open it, browser-tab title)   who: None = anyone, "guest" = signed out only, "user", "admin"
    NAV = the main menu (header + phone tab bar, signed-in people): (page, label, icon). At most 4.
New page: add it to PAGES, to _form() and (if it belongs in the menu) to NAV.
"""
import anvil
import anvil.js
from anvil.js import window

from . import state

PAGES = {
    "landing": (None, "Compliance and QA checklists for apps"),
    "auth": ("guest", "Sign in"),
    "home": ("user", "Overview"),
    "start": ("user", "Workspaces"),
    "plan": ("user", "Plan"),
    "list": ("user", "Checklist"),
    "clients": ("user", "Clients"),
    "client": ("user", "Client"),
    "questions": ("user", "Buyer questions"),
    "scope": ("user", "Compliance profile"),
    "frameworks": ("user", "Frameworks"),
    "framework": ("user", "Framework"),
    "evidence": ("user", "Evidence shelf"),
    "rooms": ("user", "Answer rooms"),
    "desk": ("user", "Answer room"),
    "room": (None, "Answer room"),
    "report": ("user", "Readiness report"),
    "privacy": ("user", "Privacy assessments"),
    "pia": ("user", "Privacy assessment"),
    "policies": ("user", "Policy drafts"),
    "policy": ("user", "Policy"),
    "trustdesk": ("user", "Trust page"),
    "trust": (None, "Trust page"),
    "ask": (None, "Your request"),
    "deadline": ("user", "A buyer's date"),
    "controls": ("user", "One job, three rule books"),
    "changes": ("user", "Rule changes"),
    "team": ("user", "Team and access"),
    "audit": ("user", "Audit log"),
    "profile": ("user", "Your profile"),
    "admin": ("admin", "Admin"),
}
NAV = [("home", "Overview", "home"), ("frameworks", "Frameworks", "shield"), ("plan", "Plan", "list"),
       ("questions", "Questions", "chat")]
NAV_WIDE = NAV + [("rooms", "Answer rooms", "link"), ("evidence", "Evidence", "file")]  # the header has room for more
WS_PAGES = {"evidence", "rooms", "desk", "home", "plan", "list", "clients", "client", "questions", "report", "team", "audit", "scope", "frameworks",
            "framework", "privacy", "pia", "policies", "policy", "trustdesk", "deadline", "controls", "changes"}  # need a workspace
APP_NAME = "Clearstone"
_r: dict = {"after": "", "listening": False, "turn": 0}


def _form(name):
    """The page's Form class (imported when first needed, so start-up stays quick)."""
    if name == "landing":
        from .Pages.Landing import Landing
        return Landing
    if name == "auth":
        from .Pages.Auth import Auth
        return Auth
    if name == "home":
        from .Pages.Home import Home
        return Home
    if name == "profile":
        from .Pages.Profile import Profile
        return Profile
    if name == "start":
        from .Pages.Start import Start
        return Start
    if name == "plan":
        from .Pages.Plan import Plan
        return Plan
    if name == "list":
        from .Pages.Checklist import Checklist
        return Checklist
    if name == "clients":
        from .Pages.Clients import Clients
        return Clients
    if name == "client":
        from .Pages.Client import Client
        return Client
    if name == "questions":
        from .Pages.Questions import Questions
        return Questions
    if name == "scope":
        from .Pages.Scope import Scope
        return Scope
    if name == "frameworks":
        from .Pages.Frameworks import Frameworks
        return Frameworks
    if name == "framework":
        from .Pages.Framework import Framework
        return Framework
    if name == "evidence":
        from .Pages.Evidence import Evidence
        return Evidence
    if name == "rooms":
        from .Pages.Rooms import Rooms
        return Rooms
    if name == "desk":
        from .Pages.Desk import Desk
        return Desk
    if name == "room":
        from .Pages.Room import Room
        return Room
    if name == "report":
        from .Pages.Report import Report
        return Report
    if name == "team":
        from .Pages.Team import Team
        return Team
    if name == "audit":
        from .Pages.Audit import Audit
        return Audit
    if name == "privacy":
        from .Pages.Privacy import Privacy
        return Privacy
    if name == "pia":
        from .Pages.Pia import Pia
        return Pia
    if name == "policies":
        from .Pages.Policies import Policies
        return Policies
    if name == "policy":
        from .Pages.Policy import Policy
        return Policy
    if name == "trustdesk":
        from .Pages.TrustDesk import TrustDesk
        return TrustDesk
    if name == "trust":
        from .Pages.Trust import Trust
        return Trust
    if name == "ask":
        from .Pages.Ask import Ask
        return Ask
    if name == "deadline":
        from .Pages.Deadline import Deadline
        return Deadline
    if name == "controls":
        from .Pages.Controls import Controls
        return Controls
    if name == "changes":
        from .Pages.Changes import Changes
        return Changes
    from .Pages.Admin import Admin
    return Admin


def parse(hash_text):
    h = (hash_text or "").lstrip("#").lstrip("!").lstrip("/").split("?")[0]
    parts = [window.decodeURIComponent(p) for p in h.split("/") if p]
    return (parts[0] if parts else ""), parts[1:]


def href(name, *args):
    """'#name/arg1/arg2' with every part URL-encoded (row ids contain brackets and commas)."""
    return "#" + "/".join([name] + [window.encodeURIComponent(str(a)) for a in args if a not in (None, "")])


def home_page():
    return "home" if state.me() else "landing"


def show():
    """Open the page for the current address."""
    name, args = parse(window.location.hash)
    if name not in PAGES:
        name, args = home_page(), []
    who = PAGES[name][0]
    if who == "guest" and state.me():
        name, args = "home", []
    elif who in ("user", "admin") and not state.me():
        _r["after"] = window.location.hash
        name, args = "auth", []
    elif name in WS_PAGES and not state.ws():
        name, args = "start", []
    elif who == "admin" and not state.is_admin():
        state.toast("That page is for admins only.", "error")
        name, args = "home", []
    window.document.title = PAGES[name][1] + " · " + APP_NAME
    window.UI_READY = False
    _r["turn"] += 1
    turn = _r["turn"]
    page = _form(name)(args=args)
    if turn != _r["turn"]:
        return   # someone clicked on while this page was still loading: the newer one is the one to show
    anvil.open_form(page)
    shell = getattr(page, "layout", None)
    if shell is not None and hasattr(shell, "refresh"):
        shell.refresh(name)  # Anvil reuses the layout between pages: tell it who is signed in and which page is open
    window.scrollTo(0, 0)
    window.UI_READY = True  # tests and screenshots wait for this


def go(name, *args):
    """Go to a page. Same address again = reload the page."""
    target = href(name, *args)
    if window.location.hash == target:
        show()
    else:
        window.location.hash = target


def replace(name, *args):
    """Change the address without opening anything (a page that switches its own view)."""
    window.history.replaceState(None, "", href(name, *args))


def after_sign_in():
    """Where to go once someone signs in: the page they were heading for, or home."""
    target = _r["after"]
    _r["after"] = ""
    if target and target != window.location.hash:
        window.location.hash = target
    else:
        go("home")


def remember_after(target):
    _r["after"] = target


def _on_hash(event):
    show()


def start():
    if not _r["listening"]:
        window.addEventListener("hashchange", anvil.js.report_exceptions(_on_hash))
        _r["listening"] = True
    show()
