# Projet KRR : le vol à vue (VFR)

Projet de groupe du cours Knowledge Representation and Reasoning (ECE, MSc 2).

Le système dit si un pilote privé peut faire le vol à vue qu'il a prévu. S'il ne peut pas, il explique pourquoi, règle par règle.

Modèle simplifié, fait pour le cours. Ne pas l'utiliser pour préparer un vrai vol.

## Contenu du dépôt

```
regles/        Séance 4 : prototype de règles (moteur de chaînage avant)
  moteur.py          moteur de la séance 3 étendu : comparaisons, négation stratifiée, trace, explications
  base_regles.py     les règles R1 à R28 (23 règles du rendu 3, R24 à R27 pour Controle / NonControle, R28 pour la classe A) et la traduction Datalog
  scenarios.py       15 scénarios de test avec la réponse attendue
  test_regles.py     tests : moteur Python, fichier Datalog relu, fichier Datalog exécuté par clingo, explications
  demo.py            démonstration : faits déduits, preuve ou explication du refus
  regles.dl          les mêmes règles en Datalog, exécutable avec clingo (généré par test_regles.py)
ontologie/     Séance 5 : ontologie OWL
  vfr_ontologie.ttl  à ouvrir dans Protégé
  verifier_ontologie.py  lance le raisonneur HermiT
  vfr_regles_swrl.ttl    l'ontologie + les regles R1 a R28 en SWRL + les 15 scenarios (a ouvrir dans Protege)
  construire_regles_swrl.py  genere vfr_regles_swrl.ttl a partir de vfr_ontologie.ttl et de regles/scenarios.py
  verifier_regles_swrl.py    lance HermiT sur les regles SWRL et compare les 15 decisions a l'attendu
graphe/        Séance 6 : graphe RDF et SPARQL
  donnees_vfr.ttl    6 vols, 4 pilotes, 3 aérodromes (inventés)
  requetes/          5 requêtes SPARQL, une par question de la fiche
  executer_requetes.py  charge, raisonne (OWL RL) et lance les requêtes
notebook/      Soutenance : notebook Google Colab
  KRR_G1_requetes_VFR.ipynb  3 requêtes SPARQL, chacune sans puis avec inférence
  construire_notebook.py     génère le notebook à partir des fichiers .rq
```

## Installation

Il faut Python 3.10 ou plus. Java est nécessaire seulement pour `verifier_ontologie.py`.

```
pip install clingo rdflib owlrl owlready2
```

## Lancer

```
cd regles
python test_regles.py      # 15 scénarios, tous doivent passer
python -m clingo regles.dl --warn=none   # le fichier Datalog avec clingo (affiche vol_autorise(v1))
python demo.py             # toutes les décisions avec explications
python demo.py S4          # un seul scénario

cd ../ontologie
python verifier_ontologie.py
python construire_regles_swrl.py   # regenere vfr_regles_swrl.ttl
python verifier_regles_swrl.py     # 15 scenarios avec HermiT, tous doivent etre conformes

cd ../graphe
python executer_requetes.py        # les 5 requêtes
python executer_requetes.py q5     # seulement la synthèse
python executer_requetes.py q3 --sans-inference   # la même requête sans raisonnement
```

## Dans Google Colab

Ouvrir `notebook/KRR_G1_requetes_VFR.ipynb` dans Colab (Fichier, Importer un notebook, onglet GitHub ou Importer), puis Exécution, Tout exécuter. Le notebook télécharge lui-même les deux fichiers .ttl depuis ce dépôt ; sans réseau, il demande de les téléverser.

Ce que montre le notebook : sans inférence, la requête sur les clairances dit « accès libre » pour la CTR de Nord, et la synthèse laisse partir le vol V3 alors que le certificat médical du pilote est expiré. Avec inférence, les deux réponses sont justes.

## Dans Protégé

1. Ouvrir `ontologie/vfr_ontologie.ttl`.
2. Menu Reasoner, choisir HermiT, puis Start reasoner.
3. Onglet Individuals : `vol_test_2` apparaît comme `VolVFRInterdit`, `lea` comme `PiloteQualifieNuit`.

## Les regles dans Protégé (SWRL)

1. Ouvrir `ontologie/vfr_regles_swrl.ttl`.
2. Afficher les regles : menu Window, Tabs, SWRLTab (ou Window, Views, Ontology views, Rules). Chaque regle porte son numero du rendu 3 (R1 a R28) et sa phrase en commentaire.
3. Menu Reasoner, choisir HermiT, puis Start reasoner.
4. Onglet Individuals : `s1_v1`, `s3_v1`, `s6_v1`, `s8_v1`, `s10_v1` et `s15_v1` apparaissent dans `VolAutorise`. Pour un vol refuse, ses classes deduites montrent ce qui manque (par exemple `s7_v1` n'est pas dans `VolEspaceOK`).

Trois adaptations, parce que HermiT ne connait ni les fonctions `swrlb:` ni la negation :
- chaque seuil (visibilite >= 5000 m, plafond >= 1500 ft...) est une classe definie, par exemple `VolVisibiliteAuMoins5000m`, que la regle utilise a la place de la comparaison ;
- la reserve de carburant (carburant - duree) est calculee avant les regles et saisie dans `reservePrevueMin` (R21, R22) ;
- R16 est coupee en deux : R16a en SWRL (un troncon est accessible), R16b en OWL (`VolEspaceOK` = `Vol` et `aPourTroncon only TronconAccessible`). Chaque vol declare la liste complete de ses troncons, ce qui remplace l'hypothese du monde clos. La regle T0 deduit `traverse` des troncons.

## Les cinq questions

1. Ce vol peut-il partir ? Sinon, pourquoi ?
2. Quels minima météo s'appliquent, et la météo du jour les respecte-t-elle ?
3. Le pilote a-t-il le droit de faire ce vol, et peut-il emmener des passagers ?
4. Faut-il une clairance ou un VFR spécial pour ce trajet ?
5. Le carburant prévu est-il suffisant ?
