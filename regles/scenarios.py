"""
Scenarios de test. Chaque scenario decrit un vol v1, son aerodrome de depart,
les espaces traverses et le pilote p1. "attendu" est la decision fixee a la main,
avant de lancer le moteur, a partir de la reglementation.
"""

import copy

BASE = {
    "espaces": [("eSud", "G")],      # espaces traverses : (identifiant, classe)
    "aerodrome": "aSud", "en_ctr": False, "plafond_ft": 3000, "visi_sol_m": 10000,
    "visibilite_m": 10000, "dist_h_m": 3000, "dist_v_ft": 1500,
    "hors_nuages": True, "sol_en_vue": True,
    "clairances": [], "radio": True, "vfr_special": False,
    "nuit": False,
    "licence": True, "medical": True, "qualif_nuit": False, "atterrissages_90j": 5,
    "passagers": 0, "carburant_min": 120, "duree_min": 60,
}


def faits(s):
    """Transforme un scenario en faits Datalog."""
    v, a, p = "v1", s["aerodrome"], "p1"
    f = {("Vol", v), ("PartDe", v, a), ("PilotePar", v, p),
         ("EnCTR" if s["en_ctr"] else "HorsCTR", a),
         ("Plafond", a, s["plafond_ft"]), ("VisiSol", a, s["visi_sol_m"]),
         ("Visibilite", v, s["visibilite_m"]), ("DistH", v, s["dist_h_m"]), ("DistV", v, s["dist_v_ft"]),
         ("DeNuit" if s["nuit"] else "DeJour", v),
         ("Passagers", v, s["passagers"]), ("Carburant", v, s["carburant_min"]), ("Duree", v, s["duree_min"]),
         ("Atterrissages90j", p, s["atterrissages_90j"])}
    for e, classe in s["espaces"]:
        # seule la classe est saisie : Controle / NonControle sont deduits (R24 a R27)
        f |= {("Traverse", v, e), ("Classe" + classe, e)}
    for e in s["clairances"]:
        f.add(("ClairanceObtenue", v, e))
    for cle, fait in [("hors_nuages", ("HorsNuages", v)), ("sol_en_vue", ("SolEnVue", v)),
                      ("radio", ("RadioABord", v)), ("vfr_special", ("ClairanceVFRSpecial", v)),
                      ("licence", ("LicenceValide", p)), ("medical", ("MedicalValide", p)),
                      ("qualif_nuit", ("QualifNuit", p))]:
        if s[cle]:
            f.add(fait)
    return f


def variante(nom, attendu, explication=None, **changements):
    s = copy.deepcopy(BASE)
    s.update(changements)
    s["nom"], s["attendu"], s["explication"] = nom, attendu, explication
    return s


CTR = dict(espaces=[("eCTR", "D")], aerodrome="aNord", en_ctr=True, plafond_ft=1000, visi_sol_m=3000,
           visibilite_m=3000, dist_v_ft=300, clairances=["eCTR"])

# explication = (regle citee en dernier, fait manquant) attendus dans l'explication du refus
SCENARIOS = [
    variante("S1 Balade de jour par beau temps en classe G", True),
    variante("S2 Brume : visibilite 3 km", False, ("R7", "3000 >= 5000"), visibilite_m=3000),
    variante("S3 Depart de CTR, plafond 1000 ft, VFR special accorde", True, vfr_special=True, **CTR),
    variante("S4 Meme depart sans clairance VFR special", False, ("R13", "ClairanceVFRSpecial(v1)"), **CTR),
    variante("S5 Vol de nuit sans qualification de nuit", False, ("R18", "QualifNuit(p1)"), nuit=True),
    variante("S6 Vol de nuit avec qualification de nuit", True, nuit=True, qualif_nuit=True),
    variante("S7 Classe G puis classe D, sans clairance", False, ("R15", "ClairanceObtenue(v1, eEst)"),
             espaces=[("eSud", "G"), ("eEst", "D")]),
    variante("S8 Classe G puis classe D, avec clairance", True,
             espaces=[("eSud", "G"), ("eEst", "D")], clairances=["eEst"]),
    variante("S9 Passagers, 1 seul atterrissage en 90 jours", False, ("R20", "1 >= 3"),
             passagers=2, atterrissages_90j=1),
    variante("S10 Passagers, 5 atterrissages en 90 jours", True, passagers=2),
    variante("S11 Reserve de carburant de 20 minutes", False, ("R21", "80 >= 90"), carburant_min=80),
    variante("S12 Classe G puis classe A", False, ("R28", "ClasseA(eA)"),
             espaces=[("eSud", "G"), ("eA", "A")]),
    variante("S13 Classe G, sol pas en vue", False, ("R9", "SolEnVue(v1)"), sol_en_vue=False),
    variante("S14 Classe E, nuages a 500 ft au-dessus", False, ("R8", "500 >= 1000"),
             espaces=[("eE", "E")], dist_v_ft=500),
    variante("S15 Classe E, distance aux nuages respectee", True, espaces=[("eE", "E")]),
]
