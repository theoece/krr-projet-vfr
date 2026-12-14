"""
Charge l'ontologie et les donnees, applique le raisonnement OWL RL,
puis execute les requetes SPARQL du dossier requetes/.

Lancer : python executer_requetes.py          (toutes les requetes)
         python executer_requetes.py q5       (une seule requete)
         python executer_requetes.py q3 --sans-inference   (la meme requete, sans raisonnement)
Il faut : pip install rdflib owlrl
"""

import glob
import os
import sys

import owlrl
import rdflib

ici = os.path.dirname(os.path.abspath(__file__))


def charger_graphe(raisonner=True):
    g = rdflib.Graph()
    onto = rdflib.Graph().parse(os.path.join(ici, "..", "ontologie", "vfr_ontologie.ttl"), format="turtle")
    # On ne garde que le vocabulaire de l'ontologie : ses individus de test (seance 5)
    # ne doivent pas se meler aux vols du graphe.
    VFR = "http://ece.fr/krr/vfr#"
    individus = {s for s, o in onto.subject_objects(rdflib.RDF.type) if str(o).startswith(VFR)}
    for tr in onto:
        if tr[0] not in individus:
            g.add(tr)
    g.parse(os.path.join(ici, "donnees_vfr.ttl"), format="turtle")
    avant = len(g)
    if raisonner:
        # Le raisonnement ajoute les faits deduits : AerodromeControle, PiloteQualifieNuit, etc.
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g, avant, len(g)


def afficher(resultats):
    noms = [str(v) for v in resultats.vars]
    lignes = []
    for row in resultats:
        valeurs = []
        for v in row:
            if v is None:
                valeurs.append("")
            else:
                valeurs.append(str(v.toPython() if hasattr(v, "toPython") else v))
        lignes.append(valeurs)
    larg = [max([len(n)] + [len(l[i]) for l in lignes]) for i, n in enumerate(noms)]
    print("  " + " | ".join(n.ljust(larg[i]) for i, n in enumerate(noms)))
    print("  " + "-+-".join("-" * x for x in larg))
    for l in lignes:
        print("  " + " | ".join(l[i].ljust(larg[i]) for i in range(len(noms))))
    return lignes


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    raisonner = "--sans-inference" not in sys.argv
    filtre = args[0] if args else ""
    g, avant, apres = charger_graphe(raisonner)
    if raisonner:
        print(f"Triplets charges : {avant}, apres raisonnement OWL RL : {apres}\n")
    else:
        print(f"Triplets charges : {avant}, SANS inference\n")
    for chemin in sorted(glob.glob(os.path.join(ici, "requetes", "*.rq"))):
        nom = os.path.basename(chemin)
        if not nom.startswith(filtre):
            continue
        texte = open(chemin, encoding="utf-8").read()
        print("=" * 70)
        print(nom, ":", texte.splitlines()[0].lstrip("# "))
        lignes = afficher(g.query(texte))
        if nom.startswith("q5"):
            print("\n  Decision :")
            for vol, pb in lignes:
                print(f"  {vol:45} {'AUTORISE' if not pb else 'REFUSE'}")
        print()
