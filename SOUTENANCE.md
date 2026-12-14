# Soutenance du lundi 14 décembre 2026 : 8 minutes + 4 minutes de questions

Règle d'or : 8 minutes, c'est 8 minutes. On passe dès que le groupe précédent a fini.

## À préparer juste avant de passer

1. Protégé ouvert avec `ontologie/vfr_ontologie.ttl` (File, Open), raisonneur HermiT choisi mais **pas encore lancé**.
2. Colab ouvert avec `notebook/KRR_G1_requetes_VFR.ipynb`, **déjà exécuté une fois** (Exécution, Tout exécuter). Les fichiers .ttl téléversés sont effacés à la fermeture de Colab : relancer la cellule de chargement juste avant de passer (elle les retélécharge depuis GitHub, ou demande de les téléverser).
3. Les diapositives en PDF, en plein écran.
4. Plan B, dans un terminal ouvert dans `graphe/` : `python executer_requetes.py q3 --sans-inference` puis `python executer_requetes.py q3`.

## Plan minute par minute

| Temps | Qui | Diapo / écran | Ce qu'on dit |
| --- | --- | --- | --- |
| 0:00 à 1:00 | Membre 1 | Diapos 1 et 2 | Avant chaque vol, un pilote vérifie météo, espace, papiers, carburant. Les règles sont écrites mais s'enchaînent. Notre système décide et explique. Les 5 questions. |
| 1:00 à 2:00 | Membre 1 | Diapos 3 et 4 | L'architecture. Les règles R1 à R28 sur trois étages : une règle lue en français puis en logique (R28, la classe A). |
| 2:00 à 3:30 | Membre 2 | Protégé (diapo 5 si la démo plante) | On montre la hiérarchie et une classe définie (`EspaceAvecClairance`). Start reasoner : `vol_test_2` passe en `VolVFRInterdit`, `aerodrome_nord` en `AerodromeControle`, `lea` en `PiloteQualifieNuit`. Rien de cela n'est écrit dans le fichier. |
| 3:30 à 6:00 | Membre 3 | Colab (diapos 6 et 7 en secours) | **Le point le plus important.** Requête « espaces contrôlés » : 0 sans inférence, 3 avec. Requête 1 (clairances) sans puis avec : la CTR de Nord passe de « accès libre » à « clairance obligatoire ». Requête 3 (synthèse) : sans inférence, V3 part avec un certificat médical expiré. |
| 6:00 à 7:00 | Membre 4 | Diapo 8 | Résultats : 15 scénarios conformes dans les trois moteurs (Python, clingo, HermiT), 6 vols du graphe corrects. |
| 7:00 à 8:00 | Membre 4 | Diapos 9 et 10 | Ce qu'on a appris, ce qu'on améliorerait. |

## Questions probables et réponses courtes

**Pourquoi la requête change-t-elle avec l'inférence ?**
Les données ne déclarent que la classe la plus précise (la CTR est `EspaceClasseD`). La requête demande une classe définie ou une classe mère. Seul le raisonneur relie les deux.

**Pourquoi OWL RL dans Colab et HermiT dans Protégé ?**
OWL RL s'écrit en règles, donc il tourne en Python pur, sans Java. HermiT est complet pour OWL 2 DL mais demande Java. Sur notre graphe, les classements utiles à nos requêtes sont les mêmes.

**Que se passe-t-il si une donnée manque ?**
Le moteur de règles refuse le vol : c'est l'hypothèse du monde clos (négation stratifiée, R16). OWL raisonne en monde ouvert : HermiT ne conclut jamais « refusé », il ne déduit simplement pas `VolAutorise`.

**Pourquoi ne pas avoir utilisé du machine learning ?**
Les règles existent déjà et une décision doit être justifiée. Un modèle appris ne donnerait ni l'un ni l'autre.

**Votre moteur termine-t-il toujours ?**
Oui. Chaque tour ajoute au moins un fait, le nombre de faits possibles est fini, et la négation est stratifiée : le résultat ne dépend pas de l'ordre des règles.

**Qu'est-ce qui a été le plus dur ?**
Le VFR spécial (notre première version refusait tous ces vols), et la règle R16, qui contient un « pour tout » que ni Datalog ni SWRL n'écrivent directement.

## Si la démo plante

Les diapositives 5, 6 et 7 contiennent l'ontologie après raisonnement et les résultats sans / avec inférence. On les montre et on continue.
