"""Policy drafts in English and French: short, plain, in our own words, with blanks the company fills in once.

{key} in a text is a blank (FACTS). SHARED facts are the same in both languages (names, addresses); the others are written per language.
Sections of law in `basis` point to CQLR c. P-39.1 (Law 25). These are starting drafts for a legal review, not legal advice."""

# key, shared by both languages?, label, what to write, buyer question whose approved answer may fit
FACTS = [
    ("company", True, ("Company name", "Nom de l'entreprise"), ("The legal name.", "Le nom légal."), ""),
    ("product", False, ("Product or service", "Produit ou service"), ("A few words, such as \"the Northwind booking app\".", "Quelques mots, par exemple « l'application de réservation Northwind »."), ""),
    ("officer_name", True, ("Person in charge of personal information", "Personne responsable des renseignements personnels"), ("A real person. By law it is the person with the highest authority unless it is delegated in writing.",
                                                                                                                       "Une vraie personne. Selon la Loi, c'est la personne ayant la plus haute autorité, sauf délégation écrite."), ""),
    ("officer_title", False, ("Their title", "Son titre"), ("Such as privacy officer.", "Par exemple, responsable de la vie privée."), ""),
    ("officer_contact", True, ("How to reach them", "Comment la joindre"), ("An address people outside can use.", "Une adresse accessible au public."), ""),
    ("info_kinds", False, ("Information you collect", "Renseignements que vous recueillez"), ("Such as name, email address and appointment history.", "Par exemple, nom, adresse courriel et historique de rendez-vous."), ""),
    ("purposes", False, ("What you use it for", "À quoi ils servent"), ("One reason for each kind.", "Une raison pour chaque type."), ""),
    ("vendors", False, ("Companies that receive it", "Entreprises qui les reçoivent"), ("Hosting, email, support, payment. Say what each one does.", "Hébergement, courriel, soutien, paiement. Dites ce que chacune fait."), "Q-43"),
    ("where", False, ("Where it is stored", "Où ils sont conservés"), ("Country and province. Say so if it leaves Québec.", "Pays et province. Dites-le s'ils sortent du Québec."), "Q-19"),
    ("protection", False, ("How it is protected", "Comment ils sont protégés"), ("Only what is really in place today.", "Seulement ce qui est vraiment en place aujourd'hui."), "Q-03"),
    ("keep", False, ("How long you keep it", "Combien de temps vous les conservez"), ("A period for each kind.", "Un délai pour chaque type."), ""),
    ("backup", False, ("Backups and restore tests", "Sauvegardes et tests de restauration"), ("How often, and when you last tested one.", "À quelle fréquence, et quand vous en avez testé une."), "Q-15"),
    ("signin", False, ("How staff sign in", "Comment le personnel se connecte"), ("Such as single sign-on with a second factor.", "Par exemple, authentification unique avec un deuxième facteur."), "Q-07"),
    ("access_review", False, ("How often access is reviewed", "Fréquence de révision des accès"), ("Such as every three months.", "Par exemple, tous les trois mois."), ""),
    ("incident_lead", True, ("Who leads an incident", "Qui dirige un incident"), ("A name, and who steps in when they are away.", "Un nom, et qui prend la relève en son absence."), ""),
    ("incident_contact", True, ("Where to report an incident", "Où signaler un incident"), ("A phone number or address that is watched.", "Un numéro ou une adresse surveillés."), ""),
    ("training", False, ("Staff training", "Formation du personnel"), ("What, and how often.", "Quoi, et à quelle fréquence."), ""),
]
FACT = {x[0]: x for x in FACTS}

POLICIES = [
    {"key": "privacy", "title": ("Privacy policy", "Politique de confidentialité"), "for": ("For your website and app: what people outside read.", "Pour votre site et votre application : ce que le public lit."),
     "basis": ("Law 25 s. 3.2, 8 and 8.2", "Loi 25, art. 3.2, 8 et 8.2"), "items": ["PRIV-01.02", "PRIV-01.06"], "sections": [
         (("Who we are", "Qui nous sommes"), [("{company} offers {product}. We answer for the personal information we hold, also when another company handles it for us.",
                                               "{company} offre {product}. Nous sommes responsables des renseignements personnels que nous détenons, même lorsqu'une autre entreprise les traite pour nous.")]),
         (("What we collect and why", "Ce que nous recueillons et pourquoi"), [
             ("We collect: {info_kinds}", "Nous recueillons : {info_kinds}"), ("We use it for: {purposes}", "Nous les utilisons pour : {purposes}"),
             ("We ask only for what we need. If we want to use it for something else, we ask you first, unless the law allows it.",
              "Nous demandons seulement ce qui est nécessaire. Si nous voulons les utiliser à une autre fin, nous vous le demandons d'abord, sauf si la loi le permet.")]),
         (("Who receives it", "Qui les reçoit"), [("These companies work for us and receive what their task needs: {vendors}", "Ces entreprises travaillent pour nous et reçoivent ce que leur tâche exige : {vendors}"),
                                                 ("We do not sell personal information.", "Nous ne vendons pas de renseignements personnels.")]),
         (("Where it is kept, and how", "Où et comment ils sont conservés"), [("It is stored here: {where}", "Ils sont conservés ici : {where}"), ("We protect it this way: {protection}", "Nous les protégeons ainsi : {protection}"),
                                                                            ("We keep it for this long: {keep} After that we destroy it or make it anonymous.", "Nous les conservons pendant : {keep} Ensuite, nous les détruisons ou les rendons anonymes.")]),
         (("Your rights", "Vos droits"), [("You can ask to see your information, have it corrected, get what you gave us in a common computer format, or take back your consent. We answer in writing within 30 days.",
                                           "Vous pouvez demander à consulter vos renseignements, à les faire corriger, à recevoir ceux que vous nous avez fournis dans un format informatique courant, ou retirer votre consentement. Nous répondons par écrit dans les 30 jours."),
                                          ("Write to {officer_name}, {officer_title}: {officer_contact}", "Écrivez à {officer_name}, {officer_title} : {officer_contact}"),
                                          ("If our answer does not satisfy you, you can turn to the Commission d'accès à l'information du Québec.", "Si notre réponse ne vous satisfait pas, vous pouvez vous adresser à la Commission d'accès à l'information du Québec.")]),
         (("Changes", "Modifications"), [("When this policy changes, we post the new version here and tell the people concerned.", "Lorsque cette politique change, nous publions la nouvelle version ici et avisons les personnes concernées.")]),
     ]},
    {"key": "governance", "title": ("Personal information governance policy", "Politique de gouvernance des renseignements personnels"), "for": ("For your team: who decides, and how personal information is handled.", "Pour votre équipe : qui décide, et comment les renseignements personnels sont traités."),
     "basis": ("Law 25 s. 3.1 to 3.4", "Loi 25, art. 3.1 à 3.4"), "items": ["GOV-01.02", "GOV-01.03", "PRIV-01.01"], "sections": [
         (("Who is in charge", "Qui est responsable"), [("{officer_name}, {officer_title}, is in charge of personal information at {company}. Contact: {officer_contact}", "{officer_name}, {officer_title}, est responsable de la protection des renseignements personnels chez {company}. Coordonnées : {officer_contact}"),
                                                       ("This person approves this policy, advises on every new project and keeps the incident register.", "Cette personne approuve la présente politique, conseille chaque nouveau projet et tient le registre des incidents.")]),
         (("Before a new project", "Avant un nouveau projet"), [("Every project that buys, builds or reworks a system with personal information starts with a privacy impact assessment. So does every plan to send personal information outside Québec.",
                                                                "Tout projet d'acquisition, de développement ou de refonte d'un système qui touche des renseignements personnels commence par une évaluation des facteurs relatifs à la vie privée. Il en va de même avant de communiquer des renseignements personnels à l'extérieur du Québec.")]),
         (("From start to end", "Du début à la fin"), [("We collect: {info_kinds}", "Nous recueillons : {info_kinds}"), ("Only people who need it for their work can see it.", "Seules les personnes qui en ont besoin dans leur travail y ont accès."),
                                                      ("We keep it for this long: {keep}", "Nous les conservons pendant : {keep}")]),
         (("Companies that work for us", "Entreprises qui travaillent pour nous"), [("Each one signs a contract that says what it may do, how it protects the information, and that it warns us right away of a breach. Today these are: {vendors}",
                                                                                   "Chacune signe un contrat qui précise ce qu'elle peut faire, comment elle protège les renseignements, et son obligation de nous aviser sans délai d'une atteinte. À ce jour : {vendors}")]),
         (("Training and complaints", "Formation et plaintes"), [("Training: {training}", "Formation : {training}"), ("Anyone can complain to the person in charge. We confirm that we received it, look into it and answer in writing within 30 days.",
                                                                "Toute personne peut porter plainte auprès de la personne responsable. Nous accusons réception, examinons la plainte et répondons par écrit dans les 30 jours.")]),
     ]},
    {"key": "security", "title": ("Information security policy", "Politique de sécurité de l'information"), "for": ("For your team and for buyers who ask for \"the policy\".", "Pour votre équipe et pour les acheteurs qui demandent « la politique »."),
     "basis": ("Law 25 s. 10. Often asked for in SOC 2 and ISO 27001 reviews.", "Loi 25, art. 10. Souvent demandée dans les démarches SOC 2 et ISO 27001."), "items": ["GOV-01.02", "ISMS-01.02"], "sections": [
         (("What this covers", "Portée"), [("This policy covers every system, device and person that touches the information of {company} or of its clients.", "Cette politique vise chaque système, appareil et personne qui touche à l'information de {company} ou de ses clients.")]),
         (("How we protect information", "Comment nous protégeons l'information"), [("In place today: {protection}", "En place aujourd'hui : {protection}"), ("It is stored here: {where}", "Elle est conservée ici : {where}")]),
         (("Sign-in and access", "Connexion et accès"), [("Staff sign in this way: {signin}", "Le personnel se connecte ainsi : {signin}"), ("Nobody shares an account. People get the least access their work needs.", "Personne ne partage un compte. Chacun reçoit le minimum d'accès nécessaire à son travail.")]),
         (("Backups", "Sauvegardes"), [("{backup}", "{backup}")]),
         (("Changes to our software", "Modifications de nos logiciels"), [("A second person reviews every change before it goes live. Tests run first, and we can go back to the version before.", "Une deuxième personne examine chaque modification avant sa mise en service. Les tests passent d'abord, et nous pouvons revenir à la version précédente.")]),
         (("Everyone's part", "Le rôle de chacun"), [("Training: {training}", "Formation : {training}"), ("Report anything odd right away: {incident_contact}", "Signalez sans délai tout ce qui semble anormal : {incident_contact}")]),
     ]},
    {"key": "access", "title": ("Access control policy", "Politique de contrôle des accès"), "for": ("Who gets into what, and what happens when someone leaves.", "Qui accède à quoi, et ce qui se passe lors d'un départ."),
     "basis": ("Law 25 s. 10 and 20", "Loi 25, art. 10 et 20"), "items": ["IAM-01.01", "IAM-01.02"], "sections": [
         (("Getting access", "Obtenir un accès"), [("A manager asks, and the owner of the system approves. Access follows the role, never the person's rank.", "Un gestionnaire en fait la demande, et la personne responsable du système l'approuve. L'accès suit le rôle, jamais le rang.")]),
         (("Signing in", "Se connecter"), [("{signin}", "{signin}"), ("Administrator accounts are separate and used only for administration.", "Les comptes d'administration sont distincts et servent uniquement à l'administration.")]),
         (("Checking access", "Vérifier les accès"), [("We review who has access: {access_review} The review is written down, with the changes made.", "Nous révisons les accès : {access_review} La révision est consignée, avec les modifications apportées.")]),
         (("Leaving or changing roles", "Départ ou changement de rôle"), [("All access ends on the last working day at the latest. When someone changes roles, access they no longer need is removed the same week.", "Tous les accès prennent fin au plus tard le dernier jour de travail. En cas de changement de rôle, les accès devenus inutiles sont retirés la même semaine.")]),
     ]},
    {"key": "incident", "title": ("Incident response policy", "Politique de réponse aux incidents"), "for": ("What you do in the first hour, and who has to be told.", "Ce que vous faites dans la première heure, et qui doit être avisé."),
     "basis": ("Law 25 s. 3.5 to 3.8", "Loi 25, art. 3.5 à 3.8"), "items": ["IR-01.01", "IR-01.03", "IR-01.04", "IR-01.05"], "sections": [
         (("What counts as an incident", "Ce qui est un incident"), [("Any access, use, sharing or loss of personal information that the law does not allow, and anything that stops our service or puts data at risk.", "Tout accès, toute utilisation, toute communication ou toute perte de renseignements personnels non autorisés par la loi, et tout ce qui interrompt notre service ou met des données en danger.")]),
         (("Who does what", "Qui fait quoi"), [("Report it here, at any hour: {incident_contact}", "Signalez-le ici, à toute heure : {incident_contact}"), ("Lead: {incident_lead}. For personal information, {officer_name} joins from the start.", "Direction : {incident_lead}. S'il s'agit de renseignements personnels, {officer_name} participe dès le début.")]),
         (("Our steps", "Nos étapes"), [("1. Stop the damage. 2. Keep the evidence. 3. Find out whose information is affected. 4. Repair and restore. 5. Tell those who have to know. 6. Learn from it within two weeks.",
                                        "1. Limiter les dégâts. 2. Conserver les preuves. 3. Déterminer à qui appartiennent les renseignements touchés. 4. Réparer et rétablir. 5. Aviser les personnes concernées. 6. En tirer des leçons dans les deux semaines.")]),
         (("Telling people", "Aviser"), [("We look at how sensitive the information is, what could be done with it and how likely harm is. If there is a risk of serious injury, we promptly tell the Commission d'accès à l'information and the people affected.",
                                         "Nous évaluons la sensibilité des renseignements, l'usage qui pourrait en être fait et la probabilité d'un préjudice. S'il y a un risque de préjudice sérieux, nous avisons avec diligence la Commission d'accès à l'information et les personnes touchées."),
                                        ("Clients are told within the time their contract sets.", "Les clients sont avisés dans le délai prévu à leur contrat.")]),
         (("The register", "Le registre"), [("Every confidentiality incident goes into the register, also the small ones.", "Chaque incident de confidentialité est inscrit au registre, même mineur.")]),
     ]},
    {"key": "retention", "title": ("Retention and destruction policy", "Politique de conservation et de destruction"), "for": ("How long you keep each kind of information, and how it ends.", "Combien de temps vous conservez chaque type de renseignement, et comment cela se termine."),
     "basis": ("Law 25 s. 23", "Loi 25, art. 23"), "items": ["PRIV-01.11", "ASSET-01.05"], "sections": [
         (("The rule", "La règle"), [("{company} keeps personal information only as long as it serves the purpose it was collected for, or as long as a law requires.", "{company} conserve les renseignements personnels seulement tant qu'ils servent aux fins pour lesquelles ils ont été recueillis, ou aussi longtemps qu'une loi l'exige.")]),
         (("How long", "Combien de temps"), [("{keep}", "{keep}")]),
         (("Backups", "Sauvegardes"), [("Deleted information also leaves the backups when they expire. Our backups: {backup}", "Les renseignements supprimés disparaissent aussi des sauvegardes à leur expiration. Nos sauvegardes : {backup}")]),
         (("How it ends", "Comment cela se termine"), [("Files are deleted so that they can't be brought back. Paper is shredded. Companies that work for us confirm in writing that they did the same.", "Les fichiers sont supprimés de façon irréversible. Le papier est déchiqueté. Les entreprises qui travaillent pour nous confirment par écrit avoir fait de même."),
                                                    ("We call information anonymous only when it meets the Québec regulation on anonymization, and we record how we did it.", "Nous disons qu'un renseignement est anonymisé seulement s'il respecte le règlement québécois sur l'anonymisation, et nous consignons la méthode.")]),
         (("Who checks", "Qui vérifie"), [("{officer_name}, {officer_title}, checks once a year that the periods are kept.", "{officer_name}, {officer_title}, vérifie une fois par an le respect des délais.")]),
     ]},
]
BY_KEY = {p["key"]: p for p in POLICIES}

DOC = {
    "draft": ("Draft, for legal review", "Ébauche, pour révision juridique"), "blank": ("to fill in: %s", "à remplir : %s"),
    "approved": ("Version %d, approved by %s, %s, on %s. Next review: %s.", "Version %d, approuvée par %s, %s, le %s. Prochaine révision : %s."),
    "foot": ("Prepared with Clearstone from the company's own answers. Not legal advice. Have it reviewed before you rely on it.",
             "Préparé avec Clearstone à partir des réponses de l'entreprise. Ceci n'est pas un avis juridique. Faites-le réviser avant de vous y fier."),
    "extra": ("Also", "Aussi"), "basis": ("Written with: %s", "Rédigé d'après : %s"), "example": ("Example. The company and people in it are invented.", "Exemple. L'entreprise et les personnes sont inventées."),
}
