"""
Construit KRR_G1_requetes_VFR.ipynb, le notebook Colab de la soutenance.

Le notebook charge l'ontologie et les donnees, puis lance les 3 requetes SPARQL
de la demo, chacune sans inference puis avec inference (OWL RL).

Lancer : python construire_notebook.py
"""

import os

import nbformat as nbf

ici = os.path.dirname(os.path.abspath(__file__))
REQ = os.path.join(ici, "..", "graphe", "requetes")


def requete(nom):
    texte = open(os.path.join(REQ, nom), encoding="utf-8").read()
    return texte.strip()


md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cellules = [
    md("""# Projet KRR, groupe G1 : le vol à vue (VFR)

Notre système dit si un pilote privé peut faire le vol à vue qu'il a prévu, et sinon pourquoi.

Ce notebook charge notre ontologie (`vfr_ontologie.ttl`) et le graphe d'une journée de vols (`donnees_vfr.ttl` : 6 vols, 4 pilotes, 3 aérodromes, 4 espaces aériens, tous inventés). Il lance ensuite **3 requêtes SPARQL**, chacune **sans inférence**, puis **avec inférence** (raisonnement OWL RL).

Les individus ne sont déclarés que dans des classes filles (par exemple la CTR de Nord est seulement `EspaceClasseD` et `ZoneDeControle`). Les requêtes interrogent des classes mères ou des classes définies (`EspaceAvecClairance`, `AerodromeControle`) et une super-propriété (`possede`). Sans raisonnement, ces faits n'existent pas, et le graphe donne de mauvaises réponses.

Code complet : https://github.com/theoece/krr-projet-vfr

*Modèle simplifié, fait pour le cours. Ne pas l'utiliser pour préparer un vrai vol.*"""),

    md("## 1. Installation et chargement des fichiers"),
    code("""!pip -q install rdflib owlrl"""),
    code("""import os, urllib.request

# Les deux fichiers sont lus dans le dépôt GitHub. Si le réseau ne passe pas,
# on les téléverse à la main (bouton « Choisir des fichiers »).
DEPOT = "https://raw.githubusercontent.com/theoece/krr-projet-vfr/main/"
FICHIERS = {"vfr_ontologie.ttl": DEPOT + "ontologie/vfr_ontologie.ttl",
            "donnees_vfr.ttl":   DEPOT + "graphe/donnees_vfr.ttl"}

manquants = []
for nom, url in FICHIERS.items():
    if os.path.exists(nom):
        print(nom, ": déjà présent")
        continue
    try:
        urllib.request.urlretrieve(url, nom)
        print(nom, ": téléchargé depuis GitHub")
    except Exception as erreur:
        print(nom, ": échec du téléchargement", erreur)
        manquants.append(nom)

if manquants:
    from google.colab import files
    print("Téléversez :", ", ".join(manquants))
    files.upload()"""),

    code("""import rdflib, owlrl
import pandas as pd

VFR = "http://ece.fr/krr/vfr#"

def charger(raisonner):
    \"\"\"Ontologie (sans ses individus de test) + données. Si raisonner : fermeture OWL RL.\"\"\"
    onto = rdflib.Graph().parse("vfr_ontologie.ttl", format="turtle")
    individus = {s for s, o in onto.subject_objects(rdflib.RDF.type) if str(o).startswith(VFR)}
    g = rdflib.Graph()
    for t in onto:
        if t[0] not in individus:
            g.add(t)
    g.parse("donnees_vfr.ttl", format="turtle")
    if raisonner:
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g

g_sans = charger(raisonner=False)
g_avec = charger(raisonner=True)
print(f"Sans inférence : {len(g_sans)} triplets")
print(f"Avec inférence : {len(g_avec)} triplets ({len(g_avec) - len(g_sans)} déduits par le raisonneur)")"""),

    code("""def tableau(g, texte):
    r = g.query(texte)
    lignes = [[("" if v is None else str(v.toPython())) for v in row] for row in r]
    return pd.DataFrame(lignes, columns=[str(v) for v in r.vars])

def comparer(texte, cle):
    \"\"\"Affiche le résultat sans puis avec inférence, puis les lignes qui changent.\"\"\"
    sans, avec = tableau(g_sans, texte), tableau(g_avec, texte)
    print("SANS inférence"); display(sans)
    print("AVEC inférence"); display(avec)
    m = sans.merge(avec, on=cle, how="outer", suffixes=("  (sans)", "  (avec)"))
    autres = [c for c in sans.columns if c not in cle]
    diff = m[(m[[c + "  (sans)" for c in autres]].values != m[[c + "  (avec)" for c in autres]].values).any(axis=1)]
    print(f"CE QUI CHANGE avec l'inférence : {len(diff)} ligne(s)")
    display(diff)"""),

    md("""## 2. Requête de démonstration : interroger une classe mère

Quels espaces aériens sont contrôlés ? Aucun individu n'est déclaré `EspaceControle` : la CTR est `EspaceClasseD`, le secteur est `EspaceClasseE`, la TMA est `EspaceClasseA`. C'est l'ontologie qui dit que ces classes sont des sous-classes de `EspaceControle`."""),
    code('''Q_CLASSE_MERE = """
PREFIX vfr:  <http://ece.fr/krr/vfr#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?espace WHERE { ?e a vfr:EspaceControle ; rdfs:label ?espace . } ORDER BY ?espace
"""
print("Sans inférence :", len(tableau(g_sans, Q_CLASSE_MERE)), "espace(s) contrôlé(s)")
print("Avec inférence :", len(tableau(g_avec, Q_CLASSE_MERE)), "espace(s) contrôlé(s)")
display(tableau(g_avec, Q_CLASSE_MERE))'''),

    md("""## 3. Requête 1 : faut-il une clairance pour ce trajet ? (question 4 de la fiche)

`EspaceAvecClairance` est une classe **définie** : `EspaceClasseB ⊔ EspaceClasseC ⊔ EspaceClasseD`. Aucun espace n'y est rangé à la main. **C'est la requête de la démo sans / avec inférence.**"""),
    code(f'Q1 = """\n{requete("q3_espaces.rq")}\n"""\ncomparer(Q1, cle=["vol", "espace"])'),
    md("""**Lecture.** Sans inférence, la CTR de Nord passe pour « accès libre » : le vol V5 partirait sans clairance. Avec inférence, le raisonneur déduit que la CTR, déclarée en classe D, est un `EspaceAvecClairance` : la clairance devient obligatoire."""),

    md("""## 4. Requête 2 : la météo du jour respecte-t-elle les minima ? (question 2 de la fiche)

Un aérodrome situé dans une CTR est un `AerodromeControle` (classe définie : `Aerodrome ⊓ ∃situeDans.ZoneDeControle`). Les minima n'y sont pas les mêmes, et le VFR spécial y est possible."""),
    code(f'Q2 = """\n{requete("q1_meteo.rq")}\n"""\ncomparer(Q2, cle=["vol", "etape"])'),
    md("""**Lecture.** Sans inférence, l'aérodrome Nord n'est pas reconnu comme contrôlé : le départ de V5 est un « refus » sec. Avec inférence, le système voit qu'il est en CTR et propose la bonne réponse : « VFR spécial seulement »."""),

    md("""## 5. Requête 3 : ce vol peut-il partir ? Sinon, pourquoi ? (question 1 de la fiche)

Synthèse : un bloc `UNION` par problème possible, regroupés par vol avec `GROUP_CONCAT`. Un vol sans problème est autorisé. Le bloc sur les documents cherche `possede`, une **super-propriété** : les données n'écrivent que `aPourLicence` et `aPourCertificatMedical`."""),
    code(f'Q3 = """\n{requete("q5_synthese.rq")}\n"""\ncomparer(Q3, cle=["vol"])'),
    code("""synthese = tableau(g_avec, Q3)
synthese["decision"] = synthese["problemes"].map(lambda p: "AUTORISÉ" if p == "" else "REFUSÉ")
display(synthese[["vol", "decision", "problemes"]])"""),
    md("""**Lecture.** Sans inférence, le vol V3 passe pour autorisé alors que le certificat médical d'Inès est expiré, et le motif de V5 est faux. Avec inférence, un seul vol sur six est autorisé (V1), et chaque refus a son motif. **Sans raisonnement, le graphe se trompe sur 2 vols sur 6.**"""),

    md("""## 6. Annexe : les deux autres questions de la fiche

Ces deux requêtes donnent le même résultat avec et sans inférence. Elles sont dans le dépôt (`graphe/requetes/`)."""),
    code(f'Q_PILOTE = """\n{requete("q2_pilote.rq")}\n"""\ndisplay(tableau(g_avec, Q_PILOTE))'),
    code(f'Q_CARBURANT = """\n{requete("q4_carburant.rq")}\n"""\ndisplay(tableau(g_avec, Q_CARBURANT))'),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cellules
nb["metadata"] = {"colab": {"provenance": []},
                  "kernelspec": {"name": "python3", "display_name": "Python 3"},
                  "language_info": {"name": "python"}}
sortie = os.path.join(ici, "KRR_G1_requetes_VFR.ipynb")
nbf.write(nb, sortie)
print(sortie)
