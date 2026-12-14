"""
Verifie les regles SWRL avec HermiT (le raisonneur de Protege).
Lancer : python verifier_regles_swrl.py      (il faut Java, owlready2 et rdflib)

Pour chacun des 15 scenarios, compare la decision de HermiT (VolAutorise deduit ou non)
a la decision attendue fixee dans regles/scenarios.py, la meme que pour le moteur Python
et clingo. Pour un refus, affiche les conditions de R23 qui manquent.

Monde ouvert : HermiT ne conclut jamais "vol refuse". Un refus veut dire que
VolAutorise n'est pas deduit, comme dans le moteur de la seance 4.
"""

import os
import sys
import tempfile

import rdflib
from owlready2 import World, sync_reasoner

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "regles"))
from scenarios import SCENARIOS  # noqa: E402

SOURCE = os.path.join(ICI, "vfr_regles_swrl.ttl")
CONDITIONS = ["VolMeteoOK", "VolEspaceOK", "VolPiloteOK", "VolEmportOK", "VolCarburantOK"]

# owlready2 ne lit pas le Turtle : on passe par une copie en RDF/XML
tmp = os.path.join(tempfile.gettempdir(), "vfr_regles_swrl.owl")
rdflib.Graph().parse(SOURCE, format="turtle").serialize(tmp, format="xml")
monde = World()
onto = monde.get_ontology("file://" + tmp).load()
regles = list(onto.rules())
print(f"Regles SWRL : {len(regles)} ({', '.join(r.label[0] for r in regles)})")

with onto:
    sync_reasoner(monde, infer_property_values=True, debug=0)  # erreur si l'ontologie est incoherente
print("Ontologie coherente : oui\n")

print(f"{'Scenario':48} {'attendu':8} {'HermiT':8} conditions de R23 manquantes")
erreurs = 0
for i, s in enumerate(SCENARIOS, 1):
    vol = onto[f"s{i}_v1"]
    classes = {c.name for c in vol.INDIRECT_is_a if hasattr(c, "name")}
    autorise = "VolAutorise" in classes
    manque = [c[3:] for c in CONDITIONS if c not in classes]
    ok = autorise == s["attendu"]
    erreurs += not ok
    print(f"{s['nom'][:48]:48} {'oui' if s['attendu'] else 'non':8} {'oui' if autorise else 'non':8} "
          f"{', '.join(manque) if manque else '-'}{'' if ok else '   <-- ERREUR'}")

print("\nToutes les decisions sont conformes." if erreurs == 0 else f"\n{erreurs} decision(s) en erreur.")
raise SystemExit(erreurs)
