# Soutenance : 10 minutes + 5 minutes de questions

Règle d'or : 10 minutes, c'est 10 minutes. On répète au moins une fois en conditions réelles, chrono en main.

Avant de passer : terminal ouvert dans `regles/`, Protégé déjà lancé avec l'ontologie chargée, un second terminal dans `graphe/`. On ne tape rien de compliqué en direct.

## Plan minute par minute

| Temps | Qui | Ce qu'on montre | Ce qu'on dit |
| --- | --- | --- | --- |
| 0:00 à 1:00 | Membre 1 | Le problème | Avant chaque vol, un pilote vérifie météo, espace, papiers, avion, carburant. Les règles sont écrites mais s'enchaînent. Notre système décide et explique. |
| 1:00 à 2:30 | Membre 1 | 3 règles | On lit R17, R20 et R25 en français puis en logique. On montre qu'elles s'enchaînent. |
| 2:30 à 5:00 | Membre 2 | `python demo.py S1` puis `python demo.py S4` | S1 : la preuve sur 4 niveaux, personne n'a écrit "météo OK". S4 : le refus expliqué, il manque la clairance VFR spécial. |
| 5:00 à 7:00 | Membre 3 | Protégé, Start reasoner | `vol_test_2` passe en `VolVFRInterdit`, `aerodrome_nord` en `AerodromeControle`. Rien de cela n'est écrit dans le fichier. |
| 7:00 à 9:00 | Membre 4 | `python executer_requetes.py q5` | La synthèse des 6 vols. Un seul est autorisé, les 5 autres avec leur motif. |
| 9:00 à 10:00 | Membre 4 | Les limites | Nombres hors des règles, monde clos, VFR spécial mal borné. Et ce qu'on a appris : sans raisonnement, notre graphe se trompait sur 2 vols sur 6. |

## Questions probables et réponses courtes

**Pourquoi ne pas avoir utilisé du machine learning ?**
Les règles existent déjà et une décision doit être justifiée. Un modèle appris ne donnerait ni l'un ni l'autre.

**Que se passe-t-il si une donnée manque ?**
Le système refuse le vol. C'est l'hypothèse du monde clos : un fait absent est traité comme faux. C'est une limite qu'on assume, et OWL raisonne en monde ouvert, donc les deux parties ne suivent pas la même logique.

**Pourquoi les seuils sont dans le code et pas dans les règles ?**
La logique propositionnelle ne compare pas des nombres. Un Datalog avec comparaisons réglerait ça.

**Votre moteur termine-t-il toujours ?**
Oui. Chaque tour ajoute au moins un fait, et le nombre de faits possibles est fini. Sans négation, l'ordre des règles ne change pas le résultat.

**Qu'est-ce qui a été le plus dur ?**
Le VFR spécial. Notre première version refusait tous ces vols, parce qu'elle exigeait quand même les minima VMC.

## Si la démo plante

Avoir des captures d'écran des sorties de `demo.py S1`, `demo.py S4`, de Protégé après raisonnement et de `executer_requetes.py q5`. On les montre et on continue.
