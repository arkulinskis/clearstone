"""Word matching between a client's question and the texts we already have (buyer questions, earlier answers, items).

No AI and nothing leaves the app: both texts become small sets of word stems, common compliance synonyms are folded
together ("2FA", "multi-factor" and "MFA" are one word here), rare words weigh more. A score is a hint for a person,
never an answer on its own: every match still has to be chosen and approved by someone."""
import math
import re

CLOSE, POSSIBLE = 0.52, 0.30

FOLD = [(r"multi[- ]?factor( authentication)?|two[- ]?factor( authentication)?|\b2fa\b", " mfa "),
        (r"penetration[- ]test\w*|pen[- ]?test\w*", " pentest "),
        (r"single[- ]sign[- ]on|\bsaml\b", " sso "),
        (r"soc[- ]?(2|ii)\b", " soctwo "), (r"iso[/ ]?(iec)? ?27001", " isotwentyseven "),
        (r"personal (information|data)|personally identifiable information|\bpii\b|\bphi\b|protected health information|patient data|health (information|data)", " privdata "),
        (r"disaster recovery|business continuity|\bbcp\b|\bdrp?\b|crash\w*|outage\w*", " recovery "),
        (r"recovery (time|point) objectives?|\brto\b|\brpo\b", " recovery rtorpo "),
        (r"back[- ]?ups?|backed up", " backup "),
        (r"sub[- ]?processors?|third[- ]part(y|ies)|suppliers?|vendors?", " vendor "),
        (r"security breach\w*|data breach\w*|breach\w*|security incidents?|incidents?", " incident "),
        (r"artificial intelligence|machine learning|language models?|\bllms?\b", " ai "),
        (r"business associate agreement|\bbaa\b", " baa "),
        (r"data processing (agreement|addendum)|\bdpa\b", " dpa "),
        (r"(where|which countr\w+|what region).{0,40}(stored|hosted|located|kept|reside)|data (residency|location)|hosting location", " residency "),
        (r"retention|retain\w*|delet\w*|eras\w*|destroy\w*|destruction|dispos\w*", " retention "),
        (r"uptime|availability|service level\w*|\bsla\b", " uptime "),
        (r"vulnerabilit\w+ scan\w*|vulnerabilit\w+|patch\w*", " vuln "),
        (r"at rest", " atrest "), (r"in transit|in motion|\btls\b|\bssl\b", " transit "),
        (r"administrators?|admins\b|privileged (users?|accounts?)", " admin "),
        (r"employees?|personnel|workforce|team members?", " staff "),
        (r"leavers?|offboard\w*|joiners?|terminated (staff|employees?)", " leaver staff "),
        (r"adverse events?|pharmacovigilance", " adverse "),
        (r"audit (logs?|trails?)|logging|\blogs?\b", " auditlog ")]
STOP = set("""a an and any are as at be been by can could did do does for from had has have how i if in into is it its may me more
most must no not of on or our please provide describe list explain detail details so such than that the their them then there
these they this those to was we were what when where which who whom why will with would you your yours company organization
organisation vendor's including include used use using ensure place currently yes state following each other all enforce share support
enforced require required requires every perform performed conduct""".split())
LIGHT = {"data": 0.3, "staff": 0.35, "customer": 0.3, "client": 0.3, "user": 0.4, "admin": 0.5, "system": 0.4, "access": 0.7, "product": 0.4,
         "document": 0.4, "privdata": 0.6}   # words nearly every question has
_fold = [(re.compile(p), r) for p, r in FOLD]


def _stem(w):
    for end in ("ations", "ation", "ingly", "ments", "ment", "ings", "ing", "ies", "ers", "ed", "es", "er", "ly", "s"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[:-len(end)]
    return w


def words(text):
    t = (text or "").lower()
    for rx, rep in _fold:
        t = rx.sub(rep, t)
    return {_stem(w) for w in re.findall(r"[a-z0-9]+", t) if w not in STOP and len(w) > 1}


class Index(object):
    """entries: [(key, main text, supporting text)]. rank(question) -> [(score 0..1, key)], best first."""

    def __init__(self, entries):
        self.rows = [(k, words(main), words(main) | words(extra)) for k, main, extra in entries]
        n = max(1, len(self.rows))
        seen: dict = {}
        for _, _, full in self.rows:
            for w in full:
                seen[w] = seen.get(w, 0) + 1
        self.idf = {w: math.log(1 + n / float(c)) for w, c in seen.items()}
        self.top = 0.6 * math.log(1 + n)   # a word nobody wrote before says little about which text fits

    def _weight(self, ws):
        return sum(self.idf.get(w, self.top) * LIGHT.get(w, 1.0) for w in ws)

    def rank(self, question, limit=4, floor=POSSIBLE):
        q = words(question)
        if not q:
            return []
        total = self._weight(q)
        out = []
        for key, main, full in self.rows:
            hit_main, hit_full = self._weight(q & main), self._weight(q & full)
            if not hit_full:
                continue
            back = hit_main / self._weight(main) if main else 0.0   # how much of the known question the new one covers
            score = 0.45 * hit_main / total + 0.30 * hit_full / total + 0.25 * back
            if score >= floor:
                out.append((round(min(1.0, score), 3), key))
        out.sort(key=lambda x: (-x[0], str(x[1])))
        return out[:limit]


def label(score):
    return "Close match" if score >= CLOSE else "Possible match"
