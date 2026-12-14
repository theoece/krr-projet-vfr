"""
Verifie l'ontologie avec le raisonneur HermiT (le meme que dans Protege).
Lancer : python verifier_ontologie.py
Il faut Java et les librairies owlready2 et rdflib (pip install owlready2 rdflib).

Le script controle :
1. que l'ontologie est coherente et qu'aucune classe n'est insatisfiable ;
2. que chaque individu de test est classe comme attendu (et pas classe a tort).
"""

import os
import tempfile

import rdflib
from owlready2 import Nothing, get_ontology, sync_reasoner

ici = os.path.dirname(os.path.abspath(__file__))
source = os.path.join(ici, "vfr_ontologie.ttl")

# owlready2 ne lit pas le Turtle : on passe par une copie en RDF/XML
g = rdflib.Graph().parse(source, format="turtle")
tmp = os.path.join(tempfile.gettempdir(), "vfr_ontologie.owl")
g.serialize(tmp, format="xml")
onto = get_ontology("file://" + tmp).load()

classes = list(onto.classes())
definies = [c for c in classes if c.equivalent_to]
print(f"Classes : {len(classes)} dont {len(definies)} definies par une equivalence")
print(f"Proprietes d'objet : {len(list(onto.object_properties()))}, "
      f"proprietes de donnees : {len(list(onto.data_properties()))}")

with onto:
    sync_reasoner(infer_property_values=True, debug=0)  # leve une erreur si l'ontologie est incoherente

insat = [c.name for c in onto.classes() if Nothing in c.equivalent_to]
print("\nOntologie coherente : oui")
print("Classes insatisfiables :", ", ".join(insat) if insat else "aucune")

# individu -> (classes attendues, classes qui ne doivent PAS etre deduites)
ATTENDU = {
    "lea": ({"PiloteQualifieNuit", "PiloteAvecExperienceRecente"}, set()),
    "hugo": (set(), {"PiloteQualifieNuit", "PiloteAvecExperienceRecente"}),
    "tom": ({"PiloteAvecExperienceRecente"}, {"PiloteQualifieNuit"}),
    "aerodrome_nord": ({"AerodromeControle"}, set()),
    "aerodrome_sud": (set(), {"AerodromeControle"}),
    "campagne_sud": ({"EspaceLibreAcces"}, {"EspaceAvecClairance"}),
    "espace_d_est": ({"EspaceAvecClairance"}, {"EspaceLibreAcces"}),
    "vol_s1": ({"VolSansPassager", "VolEmportConforme"}, {"VolAvecClairance", "VolVFRInterdit"}),
    "vol_s5": (set(), {"VolDeNuitConforme"}),
    "vol_s6": ({"VolDeNuitConforme"}, set()),
    "vol_s7": ({"VolAvecClairance"}, {"VolVFRInterdit"}),
    "vol_s9": ({"VolAvecPassagers"}, {"VolEmportConforme"}),
    "vol_s10": ({"VolAvecPassagers", "VolEmportConforme"}, set()),
    "vol_s12": ({"VolVFRInterdit"}, set()),
    "vol_test_1": ({"VolAvecClairance", "VolDeNuitConforme", "VolDepartControle"}, set()),
    "vol_test_2": ({"VolVFRInterdit"}, set()),
}

print("\nClassement des individus apres raisonnement :")
erreurs = 0
for nom, (oui, non) in ATTENDU.items():
    ind = onto[nom]
    toutes = {c.name for c in ind.INDIRECT_is_a if hasattr(c, "name")}
    directes = sorted(c.name for c in ind.is_a if hasattr(c, "name"))
    ok = oui <= toutes and not (non & toutes)
    erreurs += not ok
    print(f"  [{'OK' if ok else 'ERREUR'}] {nom:15} -> {', '.join(directes)}")

print("\nHierarchie deduite :")
for c, sup in [("EspaceClasseD", "EspaceAvecClairance"), ("EspaceClasseE", "EspaceLibreAcces"),
               ("EspaceClasseE", "EspaceAvecClairance"), ("EspaceClasseA", "EspaceLibreAcces")]:
    est = sup in {s.name for s in onto[c].ancestors() if hasattr(s, "name")}
    print(f"  {c} sous-classe de {sup} : {'oui' if est else 'non'}")

print("\nTous les classements sont corrects." if erreurs == 0 else f"\n{erreurs} classement(s) en erreur.")
raise SystemExit(erreurs)
