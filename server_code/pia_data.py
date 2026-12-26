"""The privacy impact assessment (Law 25; in French: évaluation des facteurs relatifs à la vie privée, ÉFVP) as data, EN and FR.

Every question is in our own words. The order follows the guide of the Commission d'accès à l'information (CAI), version 3.1, April 2024,
which may not be copied for commercial use: each part names the section and the pages it was built from, and links to it.
Law sections are those of the Act respecting the protection of personal information in the private sector (CQLR, c. P-39.1).
Not legal advice. Texts are pairs (English, French). Checked on CHECKED."""

import typing

CHECKED = "2026-12-26"
GUIDE: dict = {"title": ("CAI, guide to carrying out a privacy impact assessment (in French), version 3.1, April 2024",
                   "CAI, Réaliser une évaluation des facteurs relatifs à la vie privée, guide d'accompagnement, version 3.1, avril 2024"),
         "url": "https://www.cai.gouv.qc.ca/uploads/pdfs/CAI_GU_EFVP.pdf"}
TEMPLATE: dict = {"title": ("CAI, report template (in French), version 1.1, April 2024", "CAI, gabarit de rapport d'évaluation, version 1.1, avril 2024"),
            "url": "https://www.cai.gouv.qc.ca/uploads/pdfs/CAI_GAB_RAP_EFVP.docx"}
LAW: dict = {"title": ("Act respecting the protection of personal information in the private sector, CQLR c. P-39.1",
                 "Loi sur la protection des renseignements personnels dans le secteur privé, RLRQ c. P-39.1"),
       "url": "https://www.legisquebec.gouv.qc.ca/fr/document/lc/P-39.1"}

YES = [("yes", "Yes", "Oui"), ("no", "No", "Non")]
MET = [("met", "In place", "En place"), ("partly", "Partly", "En partie"), ("no", "Not yet", "Pas encore"), ("na", "Doesn't apply", "Ne s'applique pas")]


def f(key, kind, label, help_=("", ""), options=None, must=True, when=None):
    return {"key": key, "kind": kind, "label": label, "help": help_, "options": options or [], "must": must, "when": when}


PARTS: list = [
    {"key": "need", "title": ("Is one needed?", "Est-elle nécessaire?"), "source": ("Section 1, pp. 10 to 13", "Section 1, p. 10 à 13"),
     "why": ("Law 25 asks for an assessment in set situations. Doing one anyway is good practice whenever a project touches personal information.",
             "La Loi 25 exige une évaluation dans des situations précises. En faire une dans les autres cas reste une bonne pratique dès qu'un projet touche des renseignements personnels."),
     "fields": [
         f("personal", "one", ("Does the project involve personal information, meaning anything about a person that lets someone identify them?",
                               "Le projet touche-t-il des renseignements personnels, c'est-à-dire tout ce qui concerne une personne et permet de l'identifier?"), options=YES),
         f("why_not", "long", ("Why is there no personal information?", "Pourquoi n'y a-t-il aucun renseignement personnel?"),
           ("Keep this note: it shows the question was asked.", "Conservez cette note : elle montre que la question a été posée."), when=("personal", ["no"])),
         f("trigger", "many", ("What makes you do this assessment?", "Qu'est-ce qui vous amène à faire cette évaluation?"),
           ("The first three come from the Act (s. 3.3, 17 and 21).", "Les trois premières situations viennent de la Loi (art. 3.3, 17 et 21)."),
           [("system", "We buy, build or rework a system or an online service that handles personal information (s. 3.3)",
             "Nous acquérons, développons ou refondons un système ou un service en ligne qui traite des renseignements personnels (art. 3.3)"),
            ("outside", "Personal information leaves Québec, or someone outside Québec handles it for us (s. 17)",
             "Des renseignements personnels sortent du Québec, ou un tiers hors Québec les traite pour nous (art. 17)"),
            ("research", "We share information for a study, research or statistics without consent (s. 21)",
             "Nous communiquons des renseignements à des fins d'étude, de recherche ou de statistiques sans consentement (art. 21)"),
            ("good", "None of these: we do it as good practice", "Aucune de ces situations : nous le faisons par bonne pratique")]),
     ]},
    {"key": "project", "title": ("The project", "Le projet"), "source": ("Sections 2.1 and 2.2, pp. 14 to 17", "Sections 2.1 et 2.2, p. 14 à 17"),
     "why": ("Say what you want to achieve before you list any data. A goal that is clear and worth it is what the rest is weighed against.",
             "Dites ce que vous voulez accomplir avant de dresser la liste des données. Un objectif clair et important sert de point de comparaison pour tout le reste."),
     "fields": [
         f("what", "long", ("Describe the project in plain words", "Décrivez le projet en mots simples"), ("What it does, for whom, and since when or by when.", "Ce qu'il fait, pour qui, et depuis quand ou pour quand.")),
         f("goal", "long", ("What is the goal, and why does it matter?", "Quel est l'objectif, et pourquoi est-il important?")),
         f("link", "long", ("How does using personal information help reach that goal?", "En quoi l'utilisation de renseignements personnels aide-t-elle à atteindre cet objectif?")),
         f("less", "long", ("Which less intrusive ways did you consider?", "Quelles solutions moins intrusives avez-vous envisagées?"),
           ("Less information, information without names, or none at all.", "Moins de renseignements, des renseignements sans nom, ou aucun renseignement.")),
         f("gain", "long", ("What do people gain, compared with what they give up?", "Que gagnent les personnes, par rapport à ce qu'elles cèdent?")),
         f("scope", "long", ("What is inside this assessment, and what is left out?", "Qu'est-ce que cette évaluation couvre, et qu'est-ce qu'elle ne couvre pas?")),
     ]},
    {"key": "people", "title": ("Who takes part", "Qui participe"), "source": ("Section 2.3, pp. 17 and 18", "Section 2.3, p. 17 et 18"),
     "why": ("The organisation that holds the information answers for it. The person in charge of personal information has to be consulted from the start (s. 3.3).",
             "L'organisation qui détient les renseignements en est responsable. La personne responsable de la protection des renseignements personnels doit être consultée dès le début (art. 3.3)."),
     "fields": [
         f("holder", "text", ("Organisation responsible for the information", "Organisation responsable des renseignements")),
         f("officer", "text", ("Person in charge of personal information: name and title", "Personne responsable de la protection des renseignements personnels : nom et titre")),
         f("asked", "text", ("When was that person consulted?", "Quand cette personne a-t-elle été consultée?")),
         f("advice", "long", ("What did they recommend?", "Qu'a-t-elle recommandé?"), ("They may suggest measures at any stage (s. 3.4).", "Elle peut suggérer des mesures à toute étape (art. 3.4)."), must=False),
         f("team", "long", ("Who else took part?", "Qui d'autre a participé?"), ("Product, security, legal, a user group, a vendor.", "Produit, sécurité, juridique, groupe d'utilisateurs, fournisseur."), must=False),
     ]},
    {"key": "info", "title": ("The information", "Les renseignements"), "source": ("Section 3.1, pp. 19 to 22", "Section 3.1, p. 19 à 22"),
     "why": ("List what you handle and why each kind is needed. If you can't say why, leave it out of the project.",
             "Dressez la liste de ce que vous traitez et de la raison pour chaque type. Si vous ne trouvez pas de raison, retirez-le du projet."),
     "fields": [
         f("who", "many", ("Whose information is it?", "De qui viennent ces renseignements?"), options=[
             ("clients", "Clients or users", "Clients ou utilisateurs"), ("patients", "Patients", "Patients"), ("staff", "Employees or applicants", "Employés ou candidats"),
             ("minors", "Children under 14", "Enfants de moins de 14 ans"), ("carers", "Relatives or caregivers", "Proches ou personnes aidantes"), ("others", "Others", "Autres")]),
         f("kinds", "many", ("What kinds of information?", "Quels types de renseignements?"), options=[
             ("identity", "Name and contact details", "Nom et coordonnées"), ("health", "Health", "Santé"), ("bio", "Biometric, voice or face", "Biométrie, voix ou visage"),
             ("money", "Financial", "Finances"), ("work", "Work or school", "Emploi ou études"), ("court", "Legal or court", "Justice"),
             ("tech", "Device, log or cookie data", "Appareil, journaux ou témoins"), ("place", "Location", "Localisation"), ("profile", "Habits, tastes or a profile", "Habitudes, goûts ou profil"),
             ("record", "Recordings or messages", "Enregistrements ou messages"), ("other", "Something else", "Autre chose")]),
         f("why_each", "long", ("Why is each kind needed?", "Pourquoi chaque type est-il nécessaire?")),
         f("sensitive", "one", ("Is any of it sensitive?", "Certains sont-ils sensibles?"),
           ("Health, biometric or other intimate information is sensitive, and so is anything whose use creates a high expectation of privacy.",
            "Les renseignements de santé, biométriques ou autrement intimes sont sensibles, tout comme ceux dont l'usage crée une attente élevée en matière de vie privée."), YES),
         f("volume", "text", ("About how many people, and how much for each?", "Combien de personnes environ, et quelle quantité pour chacune?")),
     ]},
    {"key": "path", "title": ("Its path, from start to end", "Son parcours, du début à la fin"), "source": ("Sections 3.2 and 3.3, pp. 22 to 28", "Sections 3.2 et 3.3, p. 22 à 28"),
     "why": ("Follow one person's information from the moment you get it until it is destroyed.",
             "Suivez les renseignements d'une personne, du moment où vous les recevez jusqu'à leur destruction."),
     "fields": [
         f("collect", "long", ("Collection: how do you get it, and what are people told?", "Collecte : comment l'obtenez-vous, et que dit-on aux personnes?")),
         f("use", "long", ("Use: what is done with it, and by which systems?", "Utilisation : qu'en fait-on, et avec quels systèmes?"),
           ("Name any automated decision, profiling or AI.", "Nommez toute décision automatisée, tout profilage ou toute IA.")),
         f("access", "long", ("Access: which roles can see it, and why?", "Accès : quels rôles peuvent le consulter, et pourquoi?")),
         f("share", "long", ("Sharing: which companies or people receive it?", "Communication : quelles entreprises ou personnes le reçoivent?")),
         f("where", "long", ("Where is it stored?", "Où est-il conservé?"), ("Company, country or province, and medium.", "Entreprise, pays ou province, et support.")),
         f("keep", "long", ("How long is it kept, and why that long?", "Combien de temps est-il conservé, et pourquoi?")),
         f("end", "long", ("How is it destroyed or anonymised at the end?", "Comment est-il détruit ou anonymisé à la fin?")),
     ]},
    {"key": "duties", "title": ("What the law asks", "Ce que la loi demande"), "source": ("Sections 3.4 and 4.1, pp. 29 to 33", "Sections 3.4 et 4.1, p. 29 à 33"),
     "why": ("Say where you stand on each duty, and how. A gap is fine here if it becomes an action at the end.",
             "Dites où vous en êtes pour chaque obligation, et comment. Une lacune est acceptable ici si elle devient une action à la fin."),
     "fields": [
         f("d_need", "duty", ("Only what is needed is collected, for a serious and legitimate reason (s. 4 and 5)", "Seul le nécessaire est recueilli, pour un motif sérieux et légitime (art. 4 et 5)")),
         f("d_tell", "duty", ("People are told, when it is collected, what it is for and what their rights are (s. 8)", "Les personnes sont informées, à la collecte, des fins visées et de leurs droits (art. 8)")),
         f("d_track", "duty", ("People are told about tracking or profiling, and how to turn it on (s. 8.1)", "Les personnes sont informées du suivi ou du profilage, et de la façon de l'activer (art. 8.1)")),
         f("d_default", "duty", ("The most private settings are on by default (s. 9.1)", "Les réglages les plus protecteurs sont actifs par défaut (art. 9.1)")),
         f("d_consent", "duty", ("Consent is clear, free, informed and asked for each purpose; it is express for sensitive information (s. 12 to 14)",
                                 "Le consentement est clair, libre, éclairé et demandé pour chaque fin; il est exprès pour les renseignements sensibles (art. 12 à 14)")),
         f("d_auto", "duty", ("People learn when a decision is made only by a machine, and can speak to a person (s. 12.1)", "Les personnes savent quand une décision est prise uniquement par une machine, et peuvent parler à quelqu'un (art. 12.1)")),
         f("d_safe", "duty", ("Security measures match how sensitive the information is (s. 10)", "Les mesures de sécurité correspondent au degré de sensibilité (art. 10)")),
         f("d_access", "duty", ("Only staff who need it can see it (s. 20)", "Seul le personnel qui en a besoin y a accès (art. 20)")),
         f("d_vendor", "duty", ("Vendors have a written contract with the required protections (s. 18.3)", "Les fournisseurs ont un contrat écrit avec les protections exigées (art. 18.3)")),
         f("d_rights", "duty", ("People can see and correct their information, and get what they gave you in a common computer format (s. 27, 28 and 3.3)",
                                "Les personnes peuvent consulter et faire corriger leurs renseignements, et recevoir ceux qu'elles ont fournis dans un format informatique courant (art. 27, 28 et 3.3)")),
         f("d_end", "duty", ("It is destroyed or anonymised once the purpose is met (s. 23)", "Les renseignements sont détruits ou anonymisés une fois les fins accomplies (art. 23)")),
         f("d_incident", "duty", ("Incidents are recorded, and serious ones are reported (s. 3.5 to 3.8)", "Les incidents sont inscrits au registre, et les plus graves sont déclarés (art. 3.5 à 3.8)")),
     ]},
    {"key": "outside", "title": ("Outside Québec", "Hors du Québec"), "source": ("Section 7.1, pp. 49 to 51", "Section 7.1, p. 49 à 51"),
     "why": ("Before information leaves Québec, you weigh four things and put the protection in writing (s. 17). Another province counts as outside.",
             "Avant que des renseignements sortent du Québec, vous pesez quatre éléments et mettez la protection par écrit (art. 17). Une autre province compte comme hors Québec."),
     "fields": [
         f("leaves", "one", ("Does any of it leave Québec, or is it reachable from elsewhere?", "Est-ce que des renseignements sortent du Québec, ou sont accessibles d'ailleurs?"), options=YES),
         f("o_where", "long", ("Where does it go, and to whom?", "Où vont-ils, et à qui?"), when=("leaves", ["yes"])),
         f("o_sens", "long", ("How sensitive is it, and what is it used for there?", "Quel est leur degré de sensibilité, et à quoi servent-ils là-bas?"), when=("leaves", ["yes"])),
         f("o_guard", "long", ("Which protections apply, in the contract and in the technology?", "Quelles protections s'appliquent, au contrat et dans la technologie?"), when=("leaves", ["yes"])),
         f("o_law", "long", ("What do the privacy laws of that place offer?", "Qu'offrent les lois sur la vie privée de cet endroit?"), when=("leaves", ["yes"])),
         f("o_deal", "one", ("Is there a written agreement that reflects this assessment?", "Y a-t-il une entente écrite qui tient compte de cette évaluation?"),
           options=[("yes", "Yes, signed", "Oui, signée"), ("soon", "Not signed yet", "Pas encore signée"), ("no", "No", "Non")], when=("leaves", ["yes"])),
         f("o_enough", "one", ("Your conclusion: is it adequately protected there?", "Votre conclusion : y est-il adéquatement protégé?"), options=YES, when=("leaves", ["yes"])),
     ]},
    {"key": "research", "title": ("Study or research", "Étude ou recherche"), "source": ("Section 7.3, from p. 52", "Section 7.3, à partir de la p. 52"), "only": "research",
     "why": ("Sharing without consent for research needs all five conditions of s. 21, and an agreement sent to the CAI. It takes effect 30 days after the CAI receives it.",
             "La communication sans consentement à des fins de recherche exige les cinq conditions de l'art. 21 et une entente transmise à la CAI. L'entente entre en vigueur 30 jours après sa réception."),
     "fields": [
         f("r_form", "long", ("Why must the information identify people?", "Pourquoi les renseignements doivent-ils permettre d'identifier les personnes?")),
         f("r_consent", "long", ("Why is it unreasonable to ask for consent?", "Pourquoi est-il déraisonnable d'exiger le consentement?")),
         f("r_public", "long", ("How does the public interest outweigh the effect on people's privacy?", "En quoi l'intérêt public l'emporte-t-il sur l'effet sur la vie privée?")),
         f("r_secret", "long", ("How is it kept confidential?", "Comment la confidentialité est-elle assurée?")),
         f("r_only", "long", ("How do you make sure only what is needed is shared?", "Comment vous assurez-vous que seul le nécessaire est communiqué?")),
         f("r_deal", "text", ("Agreement: signed on, and sent to the CAI on", "Entente : signée le, et transmise à la CAI le")),
     ]},
    {"key": "risks", "title": ("Risks for people", "Risques pour les personnes"), "source": ("Sections 4.2 and 4.3, pp. 33 to 40", "Sections 4.2 et 4.3, p. 33 à 40"),
     "why": ("Think of the people, not the company: what could happen to them, how bad would it be, how likely is it? Then choose a measure and score it again.",
             "Pensez aux personnes, pas à l'entreprise : que pourrait-il leur arriver, à quel point serait-ce grave, et est-ce probable? Choisissez ensuite une mesure et réévaluez."),
     "fields": []},
    {"key": "end", "title": ("Conclusion and actions", "Conclusion et actions"), "source": ("Sections 4.3, 4.4 and 6, pp. 40 to 42 and 47", "Sections 4.3, 4.4 et 6, p. 40 à 42 et 47"),
     "why": ("Weigh the project again with the measures in place, decide, and give each action a name and a date.",
             "Pesez de nouveau le projet avec les mesures en place, décidez, puis donnez à chaque action un nom et une date."),
     "fields": [
         f("balance", "long", ("With these measures, are the benefits still worth the effect on people?", "Avec ces mesures, les avantages justifient-ils encore l'effet sur les personnes?")),
         f("decision", "one", ("What do you decide?", "Que décidez-vous?"), options=[
             ("go", "Go ahead as planned", "Poursuivre comme prévu"), ("change", "Go ahead with the changes below", "Poursuivre avec les changements ci-dessous"),
             ("stop", "Stop, or wait until a risk is solved", "Arrêter, ou attendre qu'un risque soit réglé")]),
         f("left", "long", ("Who accepts the risks that remain, and why?", "Qui accepte les risques qui restent, et pourquoi?")),
     ]},
]
PART_LIST: typing.List[dict] = PARTS
BY_KEY = {p["key"]: p for p in PART_LIST}
FIELDS = {fd["key"]: (p, fd) for p in PART_LIST for fd in p["fields"]}

PHASES = [("collect", "Collection", "Collecte"), ("use", "Use", "Utilisation"), ("share", "Sharing", "Communication"),
          ("keep", "Keeping and destroying", "Conservation et destruction"), ("other", "Other", "Autre")]
SEVERITY = [(1, "1 Minor", "1 Mineure"), (2, "2 Noticeable", "2 Modérée"), (3, "3 Serious", "3 Importante"), (4, "4 Severe", "4 Très grave")]
LIKELY = [(1, "1 Unlikely", "1 Peu probable"), (2, "2 Possible", "2 Possible"), (3, "3 Likely", "3 Probable"), (4, "4 Almost certain", "4 Presque certain")]
LEVELS = [(2, "low", "Very low", "Très faible"), (4, "medium", "Moderate", "Modéré"), (8, "high", "High", "Élevé"),
          (12, "very", "Very high", "Très élevé"), (16, "stop", "Not acceptable", "Inacceptable")]


def level(severity, likely):
    """(key, English, French, score) for a severity 1..4 and a likelihood 1..4, or None while one is missing."""
    try:
        n = int(severity) * int(likely)
    except (TypeError, ValueError):
        return None
    if n < 1:
        return None
    return next(((k, en, fr, n) for top, k, en, fr in LEVELS if n <= top), None)


# (key, phase, what could happen, effect on the person, a measure). Starting points in our own words, meant to be rewritten.
STARTERS = [
    ("vendor", "use", ("A vendor uses the information for its own purposes, such as training a model", "Un fournisseur utilise les renseignements à ses propres fins, par exemple pour entraîner un modèle"),
     ("People lose control over what they shared in confidence", "Les personnes perdent la maîtrise de ce qu'elles ont confié"),
     ("Contract that forbids it, no retention by the vendor, a yearly check", "Contrat qui l'interdit, aucune conservation par le fournisseur, vérification annuelle")),
    ("breach", "keep", ("Someone outside gets into the database", "Une personne de l'extérieur accède à la base de données"),
     ("Private facts become known; embarrassment, fraud or lost work", "Des faits privés sont connus; gêne, fraude ou perte d'emploi"),
     ("Encryption, sign-in with a second factor, alerts, a tested response plan", "Chiffrement, connexion à deux facteurs, alertes, plan d'intervention testé")),
    ("staff", "use", ("An employee looks up someone they know", "Un membre du personnel consulte le dossier d'une connaissance"),
     ("Gossip, conflict, loss of trust", "Rumeurs, conflits, perte de confiance"),
     ("Access by role, a log of who opened what, regular reviews", "Accès selon le rôle, journal des consultations, révisions régulières")),
    ("wrong", "use", ("An automated answer or score about a person is wrong", "Une réponse ou une note automatisée sur une personne est erronée"),
     ("A bad decision about care, money or work", "Une mauvaise décision sur les soins, l'argent ou l'emploi"),
     ("A person reviews it, a way to contest it, regular tests", "Révision par une personne, moyen de contester, tests réguliers")),
    ("long", "keep", ("Information is kept long after it is useful", "Les renseignements sont conservés bien après leur utilité"),
     ("Old facts resurface and hurt someone", "D'anciens faits refont surface et nuisent à quelqu'un"),
     ("A period for each kind, automatic deletion, a yearly check", "Un délai pour chaque type, suppression automatique, vérification annuelle")),
    ("notice", "collect", ("People don't understand what they agree to", "Les personnes ne comprennent pas ce qu'elles acceptent"),
     ("They share more than they would have chosen to", "Elles donnent plus qu'elles ne l'auraient voulu"),
     ("Plain notice where it happens, a separate choice for each purpose", "Avis simple au bon moment, choix distinct pour chaque fin")),
    ("abroad", "share", ("Another country's authorities ask a vendor for the information", "Les autorités d'un autre pays demandent les renseignements à un fournisseur"),
     ("People are exposed to laws they don't know", "Les personnes sont exposées à des lois qu'elles ne connaissent pas"),
     ("Storage in Canada, keys held by us, a duty to warn us", "Hébergement au Canada, clés détenues par nous, obligation de nous avertir")),
    ("mix", "share", ("Someone is recognised after data sets are combined", "Une personne est reconnue après le croisement de données"),
     ("Someone who thought they were anonymous is named", "Une personne qui se croyait anonyme est identifiée"),
     ("Fewer details, small groups hidden, a re-identification test", "Moins de détails, petits groupes masqués, test de réidentification")),
]

# words of the printed document
DOC = {
    "name": ("Privacy impact assessment", "Évaluation des facteurs relatifs à la vie privée"),
    "draft": ("Draft. Nobody has approved this version.", "Ébauche. Personne n'a approuvé cette version."),
    "review": ("Not legal advice. Have it reviewed by a privacy lawyer or by the person in charge of personal information.",
               "Ceci n'est pas un avis juridique. Faites-le réviser par un juriste ou par la personne responsable de la protection des renseignements personnels."),
    "version": ("Version", "Version"), "approved": ("Approved by", "Approuvée par"), "on": ("on", "le"), "next": ("Next review", "Prochaine révision"),
    "blank": ("Not answered yet", "Pas encore répondu"), "yes": ("Yes", "Oui"), "summary": ("At a glance", "En bref"),
    "risk": ("Risk", "Risque"), "effect": ("Effect on people", "Effet sur les personnes"), "before": ("Before", "Avant"), "measure": ("Measure", "Mesure"),
    "after": ("After", "Après"), "keeper": ("Who", "Qui"), "action": ("Action", "Action"), "by": ("By", "Échéance"), "phase": ("Stage", "Étape"),
    "none_risks": ("No risks written down yet.", "Aucun risque inscrit pour le moment."), "none_actions": ("No actions.", "Aucune action."),
    "source": ("Built from", "D'après"), "sources": ("Sources", "Sources"), "sign": ("Approval", "Approbation"), "history": ("Versions", "Versions"),
    "checked": ("Read on", "Consulté le"), "matrix": ("Severity times likelihood, each from 1 to 4", "Gravité multipliée par probabilité, chacune de 1 à 4"),
    "own": ("Written by the organisation. The questions are Clearstone's own words, in the order of the CAI guide. The CAI has not seen or endorsed this document.",
            "Rédigé par l'organisation. Les questions sont formulées par Clearstone, dans l'ordre du guide de la CAI. La CAI n'a ni vu ni approuvé ce document."),
    "highest": ("Highest risk after the measures", "Risque le plus élevé après les mesures"), "decision": ("Decision", "Décision"),
    "noinfo": ("No personal information is involved.", "Aucun renseignement personnel n'est en cause."), "example": ("Example. Every company and person in it is invented.", "Exemple. Toutes les entreprises et personnes sont inventées."),
}
