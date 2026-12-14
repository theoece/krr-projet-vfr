"""
Construit vfr_regles_swrl.ttl : l'ontologie de la seance 5 plus les regles R1 a R28
ecrites en SWRL, et les 15 scenarios du prototype (seance 4) comme individus.
Lancer : python construire_regles_swrl.py      (il faut rdflib et owlready2)

Le fichier produit s'ouvre dans Protege. Les regles apparaissent dans l'onglet SWRLTab
(ou dans la vue Rules) et sont executees par HermiT (Reasoner > HermiT > Start reasoner).

Trois adaptations par rapport au rendu 3, parce que HermiT ne connait ni les fonctions
predefinies SWRL (swrlb:greaterThanOrEqual, swrlb:add) ni la negation :
1. Chaque seuil (visibilite >= 5000 m, plafond >= 1500 ft...) est une classe definie
   par une restriction sur un nombre, par exemple
   VolVisibiliteAuMoins5000m = Vol et visibiliteM some xsd:integer[>= 5000].
   La regle SWRL utilise cette classe a la place de la comparaison.
2. R21 et R22 comparent le carburant au trajet plus la reserve. HermiT ne sait pas
   additionner : la reserve prevue (carburant - duree) est calculee avant les regles
   et saisie dans reservePrevueMin, comme l'annoncait la fiche de cadrage.
3. R16 contient un "pour tout". En SWRL, on ne peut pas l'ecrire. Le vol est decoupe
   en troncons (un par espace traverse) ; R16a (SWRL) marque un troncon accessible,
   R16b (definition OWL) dit : VolEspaceOK = Vol et aPourTroncon only TronconAccessible.
   OWL raisonne en monde ouvert : chaque vol declare la liste complete de ses troncons
   (aPourTroncon only {t1, t2}), c'est l'equivalent de l'hypothese du monde clos.
   Une regle de lien, T0, deduit traverse(v, e) des troncons : les regles R1, R4, R5 et
   R14 restent ecrites avec traverse, comme dans le rendu 3.
"""

import os
import sys
import tempfile

import rdflib
from rdflib import BNode, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS, XSD

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "regles"))
from scenarios import SCENARIOS  # noqa: E402

VFR = rdflib.Namespace("http://ece.fr/krr/vfr#")
BASE_IRI = "http://ece.fr/krr/vfr"
SORTIE = os.path.join(ICI, "vfr_regles_swrl.ttl")

# ---------------------------------------------------------------------------
# 1. Vocabulaire ajoute pour les regles (Turtle)
# ---------------------------------------------------------------------------
VOCABULAIRE = """
@prefix vfr:  <http://ece.fr/krr/vfr#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .

# ----- Troncons : un vol traverse un espace par un troncon (sert a R16) -----
vfr:Troncon a owl:Class ; rdfs:label "Troncon de vol"@fr ;
    rdfs:comment "Partie d'un vol dans un seul espace aerien."@fr .
vfr:aPourTroncon a owl:ObjectProperty ; rdfs:domain vfr:Vol ; rdfs:range vfr:Troncon ;
    rdfs:label "a pour troncon"@fr .
vfr:dansEspace a owl:ObjectProperty , owl:FunctionalProperty ; rdfs:domain vfr:Troncon ;
    rdfs:range vfr:EspaceAerien ; rdfs:label "dans l'espace"@fr .
# traverse se deduit des troncons par la regle SWRL T0

# ----- Faits observes (saisis, jamais deduits) -----
vfr:AerodromeHorsCTR a owl:Class ; rdfs:subClassOf vfr:Aerodrome ;
    owl:disjointWith vfr:AerodromeControle ; rdfs:label "Aerodrome hors CTR"@fr .
vfr:VolHorsNuages a owl:Class ; rdfs:subClassOf vfr:Vol ; rdfs:label "Vol hors des nuages"@fr .
vfr:VolSolEnVue a owl:Class ; rdfs:subClassOf vfr:Vol ; rdfs:label "Vol avec le sol en vue"@fr .
vfr:VolRadioABord a owl:Class ; rdfs:subClassOf vfr:Vol ; rdfs:label "Vol avec radio a bord"@fr .
vfr:VolVFRSpecialAccorde a owl:Class ; rdfs:subClassOf vfr:Vol ; rdfs:label "Vol avec clairance VFR special"@fr .
vfr:PiloteLicenceValide a owl:Class ; rdfs:subClassOf vfr:Pilote ; rdfs:label "Pilote a licence valide"@fr .
vfr:PiloteMedicalValide a owl:Class ; rdfs:subClassOf vfr:Pilote ; rdfs:label "Pilote a certificat medical valide"@fr .
vfr:aObtenuClairancePour a owl:ObjectProperty ; rdfs:domain vfr:Vol ; rdfs:range vfr:EspaceAerien ;
    rdfs:label "a obtenu une clairance pour"@fr .

vfr:visibiliteM a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Vol ; rdfs:range xsd:integer ;
    rdfs:label "visibilite en vol (m)"@fr .
vfr:distanceHorizontaleNuagesM a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Vol ;
    rdfs:range xsd:integer ; rdfs:label "distance horizontale aux nuages (m)"@fr .
vfr:distanceVerticaleNuagesFt a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Vol ;
    rdfs:range xsd:integer ; rdfs:label "distance verticale aux nuages (ft)"@fr .
vfr:plafondAerodromeFt a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Aerodrome ;
    rdfs:range xsd:integer ; rdfs:label "plafond a l'aerodrome (ft)"@fr .
vfr:visibiliteSolM a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Aerodrome ;
    rdfs:range xsd:integer ; rdfs:label "visibilite au sol a l'aerodrome (m)"@fr .
vfr:reservePrevueMin a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:domain vfr:Vol ;
    rdfs:range xsd:integer ; rdfs:label "reserve prevue = carburant - duree (min)"@fr .

# ----- Conclusions des regles (deduites, jamais saisies) -----
vfr:Conclusion a owl:Class ; rdfs:label "Conclusion d'une regle"@fr ;
    rdfs:comment "Regroupe les classes que seules les regles SWRL remplissent."@fr .
"""

# (classe, sur-classe, etiquette) : les conclusions des regles
CONCLUSIONS = [
    ("VolDistanceNuagesExigee", "Vol", "R4 : distance aux nuages exigee"),
    ("VolHorsNuagesSolEnVueExige", "Vol", "R5 : hors nuages et sol en vue exige"),
    ("VolMinimaDepartExiges", "Vol", "R6 : minima de depart exiges"),
    ("VolVisibiliteSuffisante", "Vol", "R7 : visibilite suffisante"),
    ("VolNuagesOK", "Vol", "R8, R9 : nuages OK"),
    ("VolDepartOK", "Vol", "R10, R11 : depart OK"),
    ("VolMeteoOK", "Vol", "R12, R13 : meteo OK"),
    ("TronconAccessible", "Troncon", "R16a : troncon accessible"),
    ("VolPiloteOK", "Vol", "R17, R18 : pilote OK"),
    ("VolEmportOK", "Vol", "R19, R20 : emport OK"),
    ("VolCarburantOK", "Vol", "R21, R22 : carburant OK"),
    ("VolAutorise", "Vol", "R23 : vol autorise"),
]
# proprietes deduites (vol -> espace)
PROPRIETES_DEDUITES = [
    ("exigeClairancePour", "R1 : clairance exigee pour cet espace"),
    ("aAccesA", "R14, R15 : le vol a acces a cet espace"),
]
# (classe, classe de base, propriete, seuil, etiquette) : un seuil = une classe definie
SEUILS = [
    ("VolVisibiliteAuMoins5000m", "Vol", "visibiliteM", 5000, "visibilite >= 5000 m (R7)"),
    ("VolNuagesAuMoins1500mHorizontal", "Vol", "distanceHorizontaleNuagesM", 1500, "1500 m des nuages (R8)"),
    ("VolNuagesAuMoins1000ftVertical", "Vol", "distanceVerticaleNuagesFt", 1000, "1000 ft des nuages (R8)"),
    ("AerodromePlafondAuMoins1500ft", "Aerodrome", "plafondAerodromeFt", 1500, "plafond >= 1500 ft (R11)"),
    ("AerodromeVisibiliteSolAuMoins5000m", "Aerodrome", "visibiliteSolM", 5000, "visibilite sol >= 5000 m (R11)"),
    ("AerodromePlafondAuMoins600ft", "Aerodrome", "plafondAerodromeFt", 600, "plafond >= 600 ft (R13)"),
    ("AerodromeVisibiliteSolAuMoins1500m", "Aerodrome", "visibiliteSolM", 1500, "visibilite sol >= 1500 m (R13)"),
    ("VolReserveAuMoins30min", "Vol", "reservePrevueMin", 30, "reserve >= 30 min (R21)"),
    ("VolReserveAuMoins45min", "Vol", "reservePrevueMin", 45, "reserve >= 45 min (R22)"),
]

# ---------------------------------------------------------------------------
# 2. Les regles SWRL, numerotees comme dans le rendu 3
# ---------------------------------------------------------------------------
REGLES = [
    # Lien avec les troncons (pas une regle du rendu 3) : un vol traverse l'espace de chacun de ses troncons
    ("T0", "le vol traverse l'espace de chacun de ses troncons",
     "aPourTroncon(?v, ?t), dansEspace(?t, ?e) -> traverse(?v, ?e)"),
    # Etage 1 : classement des espaces
    ("R24", "la classe A est un espace controle", "EspaceClasseA(?e) -> EspaceControle(?e)"),
    ("R25", "la classe D est un espace controle", "EspaceClasseD(?e) -> EspaceControle(?e)"),
    ("R26", "la classe E est un espace controle", "EspaceClasseE(?e) -> EspaceControle(?e)"),
    ("R27", "la classe G n'est pas controlee", "EspaceClasseG(?e) -> EspaceNonControle(?e)"),
    # Etage 1 : ce qui est exige
    ("R1", "en classe D, une clairance est exigee",
     "traverse(?v, ?e), EspaceClasseD(?e) -> exigeClairancePour(?v, ?e)"),
    ("R2", "la classe E est libre d'acces en VFR", "EspaceClasseE(?e) -> EspaceLibreAcces(?e)"),
    ("R3", "la classe G est libre d'acces en VFR", "EspaceClasseG(?e) -> EspaceLibreAcces(?e)"),
    ("R4", "en espace controle, distance aux nuages exigee",
     "traverse(?v, ?e), EspaceControle(?e) -> VolDistanceNuagesExigee(?v)"),
    ("R5", "hors espace controle, rester hors des nuages et voir le sol",
     "traverse(?v, ?e), EspaceNonControle(?e) -> VolHorsNuagesSolEnVueExige(?v)"),
    ("R6", "depart d'une CTR : minima de depart exiges",
     "partDe(?v, ?a), AerodromeControle(?a) -> VolMinimaDepartExiges(?v)"),
    # Etage 2 : l'exigence est-elle respectee ?
    ("R7", "au moins 5 km de visibilite",
     "Vol(?v), VolVisibiliteAuMoins5000m(?v) -> VolVisibiliteSuffisante(?v)"),
    ("R8", "1500 m et 1000 ft des nuages",
     "VolDistanceNuagesExigee(?v), VolNuagesAuMoins1500mHorizontal(?v), "
     "VolNuagesAuMoins1000ftVertical(?v) -> VolNuagesOK(?v)"),
    ("R9", "hors nuages et sol en vue",
     "VolHorsNuagesSolEnVueExige(?v), VolHorsNuages(?v), VolSolEnVue(?v) -> VolNuagesOK(?v)"),
    ("R10", "depart hors CTR", "partDe(?v, ?a), AerodromeHorsCTR(?a) -> VolDepartOK(?v)"),
    ("R11", "plafond de 1500 ft et 5 km au sol pour partir de la CTR",
     "partDe(?v, ?a), VolMinimaDepartExiges(?v), AerodromePlafondAuMoins1500ft(?a), "
     "AerodromeVisibiliteSolAuMoins5000m(?a) -> VolDepartOK(?v)"),
    ("R12", "visibilite, nuages et depart corrects",
     "VolVisibiliteSuffisante(?v), VolNuagesOK(?v), VolDepartOK(?v) -> VolMeteoOK(?v)"),
    ("R13", "VFR special accorde dans la CTR",
     "partDe(?v, ?a), AerodromeControle(?a), AerodromePlafondAuMoins600ft(?a), "
     "AerodromeVisibiliteSolAuMoins1500m(?a), VolVFRSpecialAccorde(?v) -> VolMeteoOK(?v)"),
    ("R14", "espace libre d'acces",
     "traverse(?v, ?e), EspaceLibreAcces(?e) -> aAccesA(?v, ?e)"),
    ("R15", "clairance obtenue et radio a bord",
     "exigeClairancePour(?v, ?e), aObtenuClairancePour(?v, ?e), VolRadioABord(?v) -> aAccesA(?v, ?e)"),
    ("R28", "la classe A est interdite en VFR (meme idee que la classe definie VolVFRInterdit)",
     "traverse(?v, ?e), EspaceClasseA(?e) -> VolVFRInterdit(?v)"),
    ("R16a", "un troncon est accessible si le vol a acces a son espace (R16b est une definition OWL)",
     "aPourTroncon(?v, ?t), dansEspace(?t, ?e), aAccesA(?v, ?e) -> TronconAccessible(?t)"),
    ("R17", "de jour : licence et certificat medical valides",
     "estPilotePar(?v, ?p), VolDeJour(?v), PiloteLicenceValide(?p), PiloteMedicalValide(?p) -> VolPiloteOK(?v)"),
    ("R18", "de nuit : qualification de nuit, licence et medical valides",
     "estPilotePar(?v, ?p), VolDeNuit(?v), PiloteQualifieNuit(?p), PiloteLicenceValide(?p), "
     "PiloteMedicalValide(?p) -> VolPiloteOK(?v)"),
    ("R19", "aucun passager", "VolSansPassager(?v) -> VolEmportOK(?v)"),
    ("R20", "passagers et au moins 3 atterrissages en 90 jours",
     "estPilotePar(?v, ?p), VolAvecPassagers(?v), PiloteAvecExperienceRecente(?p) -> VolEmportOK(?v)"),
    ("R21", "de jour : trajet plus 30 minutes de reserve",
     "VolDeJour(?v), VolReserveAuMoins30min(?v) -> VolCarburantOK(?v)"),
    ("R22", "de nuit : trajet plus 45 minutes de reserve",
     "VolDeNuit(?v), VolReserveAuMoins45min(?v) -> VolCarburantOK(?v)"),
    # Etage 3 : la conclusion finale
    ("R23", "toutes les conditions sont reunies",
     "VolMeteoOK(?v), VolEspaceOK(?v), VolPiloteOK(?v), VolEmportOK(?v), VolCarburantOK(?v) -> VolAutorise(?v)"),
]


def construire_tbox():
    """Ontologie de la seance 5 sans ses individus de test, plus le vocabulaire des regles."""
    base = rdflib.Graph().parse(os.path.join(ICI, "vfr_ontologie.ttl"), format="turtle")
    classes = set(base.subjects(RDF.type, OWL.Class))
    individus = {s for s, o in base.subject_objects(RDF.type) if o in classes}
    g = rdflib.Graph()
    for t in base:
        if t[0] not in individus:
            g.add(t)
    ont = URIRef(BASE_IRI)
    g.remove((ont, RDFS.label, None))
    g.remove((ont, RDFS.comment, None))
    g.add((ont, RDFS.label, Literal("Ontologie et regles SWRL du vol a vue (VFR)", lang="fr")))
    g.add((ont, RDFS.comment, Literal(
        "Projet KRR ECE. Ontologie de la seance 5, regles R1 a R28 du rendu 3 en SWRL, "
        "et les 15 scenarios du prototype (seance 4). Raisonneur : HermiT. "
        "Modele simplifie, ne pas utiliser pour un vrai vol.", lang="fr")))
    g.parse(data=VOCABULAIRE, format="turtle")

    for nom, sup, label in CONCLUSIONS:
        c = VFR[nom]
        g.add((c, RDF.type, OWL.Class))
        g.add((c, RDFS.subClassOf, VFR[sup]))
        g.add((c, RDFS.subClassOf, VFR.Conclusion))
        g.add((c, RDFS.label, Literal(label, lang="fr")))
    for nom, label in PROPRIETES_DEDUITES:
        p = VFR[nom]
        g.add((p, RDF.type, OWL.ObjectProperty))
        g.add((p, RDFS.domain, VFR.Vol))
        g.add((p, RDFS.range, VFR.EspaceAerien))
        g.add((p, RDFS.label, Literal(label, lang="fr")))

    for nom, base_c, prop, seuil, label in SEUILS:
        c = VFR[nom]
        g.add((c, RDF.type, OWL.Class))
        g.add((c, RDFS.label, Literal("Seuil : " + label, lang="fr")))
        facette, dt, restr, inter = BNode(), BNode(), BNode(), BNode()
        g.add((facette, XSD.minInclusive, Literal(seuil)))
        g.add((dt, RDF.type, RDFS.Datatype))
        g.add((dt, OWL.onDatatype, XSD.integer))
        Collection(g, liste := BNode(), [facette])
        g.add((dt, OWL.withRestrictions, liste))
        g.add((restr, RDF.type, OWL.Restriction))
        g.add((restr, OWL.onProperty, VFR[prop]))
        g.add((restr, OWL.someValuesFrom, dt))
        g.add((inter, RDF.type, OWL.Class))
        Collection(g, liste2 := BNode(), [VFR[base_c], restr])
        g.add((inter, OWL.intersectionOf, liste2))
        g.add((c, OWL.equivalentClass, inter))

    # R16b : VolEspaceOK = Vol et aPourTroncon only TronconAccessible
    c, restr, inter = VFR.VolEspaceOK, BNode(), BNode()
    g.add((c, RDF.type, OWL.Class))
    g.add((c, RDFS.subClassOf, VFR.Conclusion))
    g.add((c, RDFS.label, Literal("R16b : espace OK (tous les troncons sont accessibles)", lang="fr")))
    g.add((c, RDFS.comment, Literal(
        "R16b du rendu 3, ecrite en OWL car SWRL ne sait pas dire 'pour tout'. "
        "Chaque vol declare la liste complete de ses troncons.", lang="fr")))
    g.add((restr, RDF.type, OWL.Restriction))
    g.add((restr, OWL.onProperty, VFR.aPourTroncon))
    g.add((restr, OWL.allValuesFrom, VFR.TronconAccessible))
    g.add((inter, RDF.type, OWL.Class))
    Collection(g, liste := BNode(), [VFR.Vol, restr])
    g.add((inter, OWL.intersectionOf, liste))
    g.add((c, OWL.equivalentClass, inter))
    return g


def ajouter_scenario(g, num, s):
    """Les faits du scenario (memes faits que scenarios.faits), prefixes par s<num>_."""
    def ind(nom, *types, label=None):
        u = VFR[f"s{num}_{nom}"]
        g.add((u, RDF.type, OWL.NamedIndividual))
        for t in types:
            g.add((u, RDF.type, VFR[t]))
        if label:
            g.add((u, RDFS.label, Literal(label, lang="fr")))
        return u

    def val(u, prop, x):
        g.add((u, VFR[prop], Literal(x, datatype=XSD.integer)))

    v = ind("v1", "VolVFR", "VolDeNuit" if s["nuit"] else "VolDeJour", label=s["nom"])
    p = ind("p1", "Pilote")
    g.add((v, VFR.estPilotePar, p))

    a = ind(s["aerodrome"], "Aerodrome")
    g.add((v, VFR.partDe, a))
    val(a, "plafondAerodromeFt", s["plafond_ft"])
    val(a, "visibiliteSolM", s["visi_sol_m"])
    if not s["en_ctr"]:
        g.add((a, RDF.type, VFR.AerodromeHorsCTR))

    troncons = []
    for i, (e_nom, classe) in enumerate(s["espaces"], 1):
        e = ind(e_nom, "EspaceClasse" + classe)
        t = ind(f"t{i}", "Troncon")
        g.add((t, VFR.dansEspace, e))
        g.add((v, VFR.aPourTroncon, t))
        troncons.append(t)
        if s["en_ctr"] and i == 1:          # l'aerodrome de depart est dans la CTR du premier espace
            g.add((e, RDF.type, VFR.ZoneDeControle))
            g.add((a, VFR.situeDans, e))
        if e_nom in s["clairances"]:
            g.add((v, VFR.aObtenuClairancePour, e))
    # liste fermee des troncons : aPourTroncon only {t1, ...}
    restr, enum = BNode(), BNode()
    g.add((restr, RDF.type, OWL.Restriction))
    g.add((restr, OWL.onProperty, VFR.aPourTroncon))
    g.add((enum, RDF.type, OWL.Class))
    Collection(g, liste := BNode(), troncons)
    g.add((enum, OWL.oneOf, liste))
    g.add((restr, OWL.allValuesFrom, enum))
    g.add((v, RDF.type, restr))

    val(v, "visibiliteM", s["visibilite_m"])
    val(v, "distanceHorizontaleNuagesM", s["dist_h_m"])
    val(v, "distanceVerticaleNuagesFt", s["dist_v_ft"])
    val(v, "nombrePassagers", s["passagers"])
    val(v, "carburantMin", s["carburant_min"])
    val(v, "dureeMin", s["duree_min"])
    val(v, "reservePrevueMin", s["carburant_min"] - s["duree_min"])  # calcule avant les regles
    for cle, classe in [("hors_nuages", "VolHorsNuages"), ("sol_en_vue", "VolSolEnVue"),
                        ("radio", "VolRadioABord"), ("vfr_special", "VolVFRSpecialAccorde")]:
        if s[cle]:
            g.add((v, RDF.type, VFR[classe]))

    val(p, "atterrissages90j", s["atterrissages_90j"])
    if s["licence"]:
        g.add((p, RDF.type, VFR.PiloteLicenceValide))
    if s["medical"]:
        g.add((p, RDF.type, VFR.PiloteMedicalValide))
    if s["qualif_nuit"]:
        q = ind("qualif_nuit", "QualificationNuit")
        g.add((p, VFR.aPourQualification, q))


def ajouter_regles(g):
    """Ecrit les regles SWRL avec owlready2 (qui sait lire la syntaxe 'A(?x) -> B(?x)')."""
    from owlready2 import Imp, World
    tmp = os.path.join(tempfile.gettempdir(), "vfr_regles_tmp.owl")
    g.serialize(tmp, format="xml")
    monde = World()
    onto = monde.get_ontology("file://" + tmp).load()
    with onto:
        for nom, texte, swrl in REGLES:
            r = Imp()
            r.set_as_rule(swrl)
            r.label = [nom]
            r.comment = [texte]
    onto.save(tmp, format="rdfxml")
    return rdflib.Graph().parse(tmp, format="xml")


def main():
    g = construire_tbox()
    for i, s in enumerate(SCENARIOS, 1):
        ajouter_scenario(g, i, s)
    g = ajouter_regles(g)
    for pre, ns in [("vfr", VFR), ("owl", OWL), ("rdfs", RDFS), ("xsd", XSD),
                    ("swrl", "http://www.w3.org/2003/11/swrl#"),
                    ("swrlb", "http://www.w3.org/2003/11/swrlb#")]:
        g.bind(pre, ns, replace=True)
    g.serialize(SORTIE, format="turtle")
    print(f"{SORTIE} : {len(REGLES)} regles SWRL, {len(SCENARIOS)} scenarios, {len(g)} triplets")


if __name__ == "__main__":
    main()
