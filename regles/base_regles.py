"""
Base de regles du vol a vue (VFR), prototype de la seance 4.

Les regles sont celles du rendu de la seance 3 (logique du premier ordre),
avec les memes numeros R1 a R23 et les trois etages :
  etage 1 (R24 a R27, puis R1 a R6) : classement des espaces, puis ce qui est exige ;
  etage 2 (R7 a R22)  : l'exigence est-elle respectee ? ;
  etage 3 (R23)       : la conclusion finale, VolAutorise.

La regle R16 contient un "pour tout" dans ses conditions (tous les espaces
traverses sont accessibles). En Datalog, elle s'ecrit en deux regles avec une
negation stratifiee : R16a (un vol est bloque s'il traverse un espace sans acces)
et R16b (l'espace est OK si le vol n'est pas bloque).

Les regles R24 a R27 ont ete ajoutees apres la correction du rendu 4 : Controle
et NonControle ne sont plus saisis a la main, ils sont deduits de la classe de
l'espace. On ne peut donc plus ecrire a la fois ClasseG(e) et Controle(e).

La regle R28 a ete ajoutee apres la correction du rendu 5 : un vol qui traverse
la classe A est bloque parce que le VFR y est interdit. Avant, le refus etait
explique seulement par l'absence de regle d'acces (R2, R3), ce qui n'etait pas
parlant. R28 correspond a la classe VolVFRInterdit de l'ontologie. Elle est
placee avant R16a : c'est elle qui est citee quand le vol traverse la classe A.

Unites : visibilites en metres, plafonds et distances verticales en pieds,
distances horizontales en metres, durees en minutes. Tout est en nombres entiers,
ce qui permet d'executer regles.dl avec clingo.

Sources : reglement (UE) 923/2012 (SERA.5001, 5005, 5010), reglement (UE)
1178/2011 (FCL.060, FCL.810), reglement (UE) 965/2012 (NCO.OP.125).
Regles simplifiees : exercice de cours, pas un outil de preparation de vol.
"""

import re

# (nom, conclusion, conditions, texte, etage). Majuscule = variable.
REGLES = [
    # ---------- Etage 1 : classement des espaces (ajout apres correction) ----------
    ("R24", ("Controle", "E"), [("ClasseA", "E")], "la classe A est un espace controle", 1),
    ("R25", ("Controle", "E"), [("ClasseD", "E")], "la classe D est un espace controle", 1),
    ("R26", ("Controle", "E"), [("ClasseE", "E")], "la classe E est un espace controle", 1),
    ("R27", ("NonControle", "E"), [("ClasseG", "E")], "la classe G n'est pas controlee", 1),

    # ---------- Etage 1 : ce qui est exige ----------
    ("R1", ("ClairanceExigee", "V", "E"), [("Traverse", "V", "E"), ("ClasseD", "E")],
     "en classe D, une clairance est exigee", 1),
    ("R2", ("AccesLibre", "E"), [("ClasseE", "E")], "la classe E est libre d'acces en VFR", 1),
    ("R3", ("AccesLibre", "E"), [("ClasseG", "E")], "la classe G est libre d'acces en VFR", 1),
    ("R4", ("DistanceNuagesExigee", "V"), [("Traverse", "V", "E"), ("Controle", "E")],
     "en espace controle, distance aux nuages exigee", 1),
    ("R5", ("HorsNuagesSolEnVueExige", "V"), [("Traverse", "V", "E"), ("NonControle", "E")],
     "hors espace controle, rester hors des nuages et voir le sol", 1),
    ("R6", ("MinimaDepartExiges", "V"), [("PartDe", "V", "A"), ("EnCTR", "A")],
     "depart d'une CTR : minima de depart exiges", 1),

    # ---------- Etage 2 : l'exigence est-elle respectee ? ----------
    ("R7", ("VisibiliteSuffisante", "V"), [("Vol", "V"), ("Visibilite", "V", "X"), (">=", "X", 5000)],
     "au moins 5 km (5000 m) de visibilite", 2),
    ("R8", ("NuagesOK", "V"), [("DistanceNuagesExigee", "V"), ("DistH", "V", "H"), (">=", "H", 1500),
                               ("DistV", "V", "Z"), (">=", "Z", 1000)],
     "1500 m et 1000 ft des nuages", 2),
    ("R9", ("NuagesOK", "V"), [("HorsNuagesSolEnVueExige", "V"), ("HorsNuages", "V"), ("SolEnVue", "V")],
     "hors nuages et sol en vue", 2),
    ("R10", ("DepartOK", "V"), [("PartDe", "V", "A"), ("HorsCTR", "A")],
     "depart hors CTR", 2),
    ("R11", ("DepartOK", "V"), [("PartDe", "V", "A"), ("MinimaDepartExiges", "V"), ("Plafond", "A", "P"),
                                (">=", "P", 1500), ("VisiSol", "A", "S"), (">=", "S", 5000)],
     "plafond de 1500 ft et 5 km au sol pour partir de la CTR", 2),
    ("R12", ("MeteoOK", "V"), [("VisibiliteSuffisante", "V"), ("NuagesOK", "V"), ("DepartOK", "V")],
     "visibilite, nuages et depart corrects", 2),
    ("R13", ("MeteoOK", "V"), [("PartDe", "V", "A"), ("EnCTR", "A"), ("Plafond", "A", "P"), (">=", "P", 600),
                               ("VisiSol", "A", "S"), (">=", "S", 1500), ("ClairanceVFRSpecial", "V")],
     "VFR special accorde dans la CTR", 2),
    ("R14", ("AccesOK", "V", "E"), [("Traverse", "V", "E"), ("AccesLibre", "E")],
     "espace libre d'acces", 2),
    ("R15", ("AccesOK", "V", "E"), [("ClairanceExigee", "V", "E"), ("ClairanceObtenue", "V", "E"),
                                    ("RadioABord", "V")],
     "clairance obtenue et radio a bord", 2),
    ("R28", ("Bloque", "V"), [("Traverse", "V", "E"), ("ClasseA", "E")],
     "la classe A est interdite en VFR", 2),
    ("R16a", ("Bloque", "V"), [("Traverse", "V", "E"), ("non", "AccesOK", "V", "E")],
     "le vol traverse un espace sans acces", 2),
    ("R16b", ("EspaceOK", "V"), [("Vol", "V"), ("non", "Bloque", "V")],
     "tous les espaces traverses sont accessibles", 2),
    ("R17", ("PiloteOK", "V"), [("PilotePar", "V", "P"), ("DeJour", "V"), ("LicenceValide", "P"),
                                ("MedicalValide", "P")],
     "de jour : licence et certificat medical valides", 2),
    ("R18", ("PiloteOK", "V"), [("PilotePar", "V", "P"), ("DeNuit", "V"), ("QualifNuit", "P"),
                                ("LicenceValide", "P"), ("MedicalValide", "P")],
     "de nuit : qualification de nuit, licence et medical valides", 2),
    ("R19", ("EmportOK", "V"), [("Passagers", "V", "N"), ("=", "N", 0)], "aucun passager", 2),
    ("R20", ("EmportOK", "V"), [("PilotePar", "V", "P"), ("Passagers", "V", "N"), (">=", "N", 1),
                                ("Atterrissages90j", "P", "K"), (">=", "K", 3)],
     "passagers et au moins 3 atterrissages en 90 jours", 2),
    ("R21", ("CarburantOK", "V"), [("DeJour", "V"), ("Carburant", "V", "C"), ("Duree", "V", "D"),
                                   (">=", "C", ("+", "D", 30))],
     "de jour : trajet plus 30 minutes de reserve", 2),
    ("R22", ("CarburantOK", "V"), [("DeNuit", "V"), ("Carburant", "V", "C"), ("Duree", "V", "D"),
                                   (">=", "C", ("+", "D", 45))],
     "de nuit : trajet plus 45 minutes de reserve", 2),

    # ---------- Etage 3 : la conclusion finale ----------
    ("R23", ("VolAutorise", "V"), [("MeteoOK", "V"), ("EspaceOK", "V"), ("PiloteOK", "V"),
                                   ("EmportOK", "V"), ("CarburantOK", "V")],
     "toutes les conditions sont reunies", 3),
]


# ---------- traduction Datalog ----------
def _snake(nom):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", nom).lower()


def _terme(t):
    if isinstance(t, tuple):
        return f"{_terme(t[1])} {t[0]} {_terme(t[2])}"
    return str(t)


def _atome(c):
    if c[0] in (">=", "<=", ">", "<", "=", "!="):
        return f"{_terme(c[1])} {c[0]} {_terme(c[2])}"
    if c[0] == "non":
        return "not " + _atome(c[1:])
    return f"{_snake(c[0])}({', '.join(_terme(x) for x in c[1:])})"


def exporter_datalog(chemin, faits=None):
    titres = {1: "Etage 1 : ce qui est exige", 2: "Etage 2 : l'exigence est-elle respectee ?",
              3: "Etage 3 : la conclusion finale"}
    lignes = ["% Regles du vol a vue en Datalog (seance 4).",
              "% Majuscule = variable. 'not' = negation stratifiee.",
              "% Execution : clingo regles.dl --warn=none   (ou : pip install clingo, puis python -m clingo regles.dl --warn=none)",
              "% Unites : visibilites en metres, plafonds en pieds, durees en minutes.", ""]
    etage = None
    for nom, concl, conds, texte, e in REGLES:
        if e != etage:
            etage = e
            lignes += ["", f"% ---------- {titres[e]} ----------"]
        lignes.append(f"% {nom} : {texte}")
        lignes.append(f"{_atome(concl)} :- {', '.join(_atome(c) for c in conds)}.")
    if faits:
        lignes += ["", "% ---------- Faits du scenario S1 ----------"]
        lignes += [f"{_atome(f)}." for f in sorted(faits, key=str)]
    lignes += ["", "% Ce que clingo doit afficher :", "#show vol_autorise/1."]
    with open(chemin, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lignes) + "\n")


def lire_datalog(chemin):
    """Relit le fichier .dl et le retraduit en regles pour le moteur (verifie que le .dl est juste)."""
    inverse = {_snake(p): p for r in REGLES for p in [r[1][0]] + [c[1] if c[0] == "non" else c[0]
                                                                   for c in r[2]]}

    def terme(s):
        s = s.strip()
        m = re.fullmatch(r"(\w+)\s*([+-])\s*(\w+)", s)
        if m:
            return (m.group(2), terme(m.group(1)), terme(m.group(3)))
        try:
            return int(s)
        except ValueError:
            try:
                return float(s)
            except ValueError:
                return s

    def atome(s):
        s = s.strip()
        m = re.fullmatch(r"(not\s+)?(\w+)\((.*)\)", s)
        if m:
            a = (inverse[m.group(2)],) + tuple(terme(x) for x in m.group(3).split(","))
            return ("non",) + a if m.group(1) else a
        m = re.fullmatch(r"(.+?)\s*(>=|<=|!=|>|<|=)\s*(.+)", s)
        return (m.group(2), terme(m.group(1)), terme(m.group(3)))

    regles = []
    for ligne in open(chemin, encoding="utf-8"):
        ligne = ligne.split("%")[0].strip()
        if ":-" not in ligne:
            continue
        tete, corps = ligne.rstrip(".").split(":-")
        conds = re.findall(r"(?:not\s+)?\w+\([^)]*\)|[^,()]+?(?:>=|<=|!=|>|<|=)[^,()]+", corps)
        regles.append((f"dl{len(regles) + 1}", atome(tete), [atome(c) for c in conds], "lu en Datalog", 0))
    return regles
