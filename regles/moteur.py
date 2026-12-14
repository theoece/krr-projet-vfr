"""
Moteur de chainage avant pour des regles Datalog, sur le modele du moteur
de la seance 3 (KRR_S3_moteur_chainage_avant.py).

Un fait est un tuple (predicat, arguments...), par exemple ("Traverse", "v1", "eSud").
Une regle est (nom, conclusion, conditions, texte, etage). Majuscule = variable.

Trois ajouts par rapport au moteur de la seance :
- les comparaisons (">=", "<", "=", ...) entre nombres, par exemple (">=", "X", 5)
  ou (">=", "C", ("+", "D", 30)) ;
- la negation stratifiee, ecrite ("non", "AccesOK", "V", "E") : elle est vraie si
  aucun fait ne correspond. Les regles sont rangees en strates, et une strate
  n'est calculee qu'une fois les strates dont elle depend terminees ;
- la trace : chaque fait deduit garde la regle et les faits qui l'ont declenche,
  ce qui sert a afficher la preuve et a expliquer un refus.
"""

import operator

COMPARATEURS = {">=": operator.ge, "<=": operator.le, ">": operator.gt,
                "<": operator.lt, "=": operator.eq, "!=": operator.ne}


def est_variable(t):
    return isinstance(t, str) and t[:1].isupper()


def valeur(t, valeurs):
    """Valeur d'un terme : variable remplacee, constante, ou expression ("+", a, b)."""
    if isinstance(t, tuple) and t[0] in ("+", "-"):
        a, b = valeur(t[1], valeurs), valeur(t[2], valeurs)
        return a + b if t[0] == "+" else a - b
    if est_variable(t):
        if t not in valeurs:
            raise ValueError(f"variable {t} non liee (regle non sure)")
        return valeurs[t]
    return t


def instancier(motif, valeurs):
    return tuple(valeurs.get(t, t) if est_variable(t) else t for t in motif)


def unifier(motif, fait, valeurs):
    if motif[0] != fait[0] or len(motif) != len(fait):
        return None
    valeurs = dict(valeurs)
    for m, f in zip(motif[1:], fait[1:]):
        if est_variable(m):
            if valeurs.setdefault(m, f) != f:
                return None
        elif m != f:
            return None
    return valeurs


def type_condition(c):
    if c[0] in COMPARATEURS:
        return "comparaison"
    if c[0] == "non":
        return "negation"
    return "fait"


def satisfaire(conds, valeurs, faits):
    """Enumere les valeurs des variables qui rendent toutes les conditions vraies."""
    if not conds:
        yield valeurs
        return
    c, reste = conds[0], conds[1:]
    t = type_condition(c)
    if t == "comparaison":
        if COMPARATEURS[c[0]](valeur(c[1], valeurs), valeur(c[2], valeurs)):
            yield from satisfaire(reste, valeurs, faits)
    elif t == "negation":
        cible = instancier(c[1:], valeurs)
        if not any(unifier(cible, f, valeurs) is not None for f in faits):
            yield from satisfaire(reste, valeurs, faits)
    else:
        for fait in list(faits):
            v2 = unifier(c, fait, valeurs)
            if v2 is not None:
                yield from satisfaire(reste, v2, faits)


def strates(regles):
    """Range les predicats en strates : un predicat nie doit etre calcule avant."""
    niveau = {r[1][0]: 0 for r in regles}
    change = True
    while change:
        change = False
        for nom, concl, conds, *_ in regles:
            for c in conds:
                t = type_condition(c)
                if t == "comparaison":
                    continue
                p = c[1] if t == "negation" else c[0]
                besoin = niveau.get(p, 0) + (1 if t == "negation" else 0)
                if niveau[concl[0]] < besoin:
                    niveau[concl[0]] = besoin
                    change = True
                    if besoin > len(niveau):
                        raise ValueError("negation non stratifiable")
    return niveau


def lisible(f):
    return f"{f[0]}({', '.join(str(x) for x in f[1:])})"


class Moteur:
    def __init__(self, regles):
        self.regles = regles
        self.niveau = strates(regles)
        self.faits = set()
        self.origine = {}  # fait deduit -> (nom de la regle, conditions instanciees)

    def ajouter_faits(self, faits):
        self.faits |= set(faits)

    def chainage_avant(self, afficher=False):
        """Calcule le point fixe, strate par strate. Renvoie le nombre de faits deduits."""
        avant = len(self.faits)
        for s in sorted(set(self.niveau.values())):
            regles_s = [r for r in self.regles if self.niveau[r[1][0]] == s]
            nouveau = True
            while nouveau:
                nouveau = False
                for nom, concl, conds, *_ in regles_s:
                    for valeurs in list(satisfaire(conds, {}, self.faits)):
                        f = instancier(concl, valeurs)
                        if f not in self.faits:
                            self.faits.add(f)
                            self.origine[f] = (nom, [self._decrire(c, valeurs) for c in conds])
                            nouveau = True
                            if afficher:
                                print(f"Déduit : {lisible(f)}, par {nom}, à partir de "
                                      f"[{', '.join(self.origine[f][1])}]")
        return len(self.faits) - avant

    def _decrire(self, c, valeurs):
        t = type_condition(c)
        if t == "comparaison":
            return f"{valeur(c[1], valeurs)} {c[0]} {valeur(c[2], valeurs)}"
        if t == "negation":
            return "non " + lisible(instancier(c[1:], valeurs))
        return lisible(instancier(c, valeurs))

    def demander(self, f):
        return f in self.faits

    # ---------- preuve d'un fait deduit ----------
    def preuve(self, f, niveau=0):
        decal = "    " * niveau
        if f not in self.origine:
            return [f"{decal}{lisible(f)} (fait observé)"]
        nom, conds = self.origine[f]
        lignes = [f"{decal}{lisible(f)} par {nom}"]
        for c, fait in self._premisses(nom, f):
            lignes += self.preuve(fait, niveau + 1) if fait else [f"{decal}    {c}"]
        return lignes

    def _premisses(self, nom, f):
        """Retrouve les faits positifs qui ont servi a deduire f (les autres conditions en texte)."""
        regle = next(r for r in self.regles if r[0] == nom)
        valeurs = unifier(regle[1], f, {})
        for v in satisfaire(regle[2], valeurs, self.faits):
            sortie = []
            for c in regle[2]:
                if type_condition(c) == "fait":
                    sortie.append((None, instancier(c, v)))
                else:
                    sortie.append((self._decrire(c, v), None))
            return sortie
        return []

    # ---------- explication d'un fait non deduit ----------
    def _meilleure_regle(self, but):
        """Parmi les regles qui peuvent conclure `but`, celle qui colle le mieux aux faits :
        le plus de conditions deduites vraies, puis le plus de conditions vraies."""
        deduits = {r[1][0] for r in self.regles}
        meilleur = None
        for regle in self.regles:
            v0 = unifier(regle[1], but, {})
            if v0 is None:
                continue
            for score, manque in self._partiels(regle[2], v0, deduits):
                if meilleur is None or score > meilleur[0]:
                    meilleur = (score, regle, manque)
        return meilleur

    def _partiels(self, conds, valeurs, deduits, score=(0, 0), manque=()):
        """Toutes les facons de satisfaire une partie des conditions (petite base : recherche complete)."""
        if not conds:
            yield score, list(manque)
            return
        c, reste = conds[0], conds[1:]
        t = type_condition(c)
        ok_deduit = (1 if (t != "comparaison" and (c[1] if t == "negation" else c[0]) in deduits) else 0)
        if t == "fait":
            for fait in list(self.faits):
                v2 = unifier(c, fait, valeurs)
                if v2 is not None:
                    yield from self._partiels(reste, v2, deduits,
                                              (score[0] + ok_deduit, score[1] + 1), manque)
            yield from self._partiels(reste, valeurs, deduits, score, manque + ((c, dict(valeurs)),))
        else:
            try:
                vrai = next(satisfaire([c], valeurs, self.faits), None) is not None
            except ValueError:
                vrai = False
            if vrai:
                yield from self._partiels(reste, valeurs, deduits, (score[0] + ok_deduit, score[1] + 1), manque)
            else:
                yield from self._partiels(reste, valeurs, deduits, score, manque + ((c, dict(valeurs)),))

    def expliquer(self, but, niveau=0, vus=None):
        """Explication courte d'un refus : pour chaque condition manquante,
        la regle la plus proche de s'appliquer et ce qui lui manque."""
        vus = set() if vus is None else vus
        if but in self.faits or but in vus:
            return []
        vus.add(but)
        decal = "    " * niveau
        m = self._meilleure_regle(but)
        if m is None:
            return [f"{decal}{lisible(but)} : aucune règle ne permet de le déduire"]
        score, regle, manque = m
        candidates = [r for r in self.regles if unifier(r[1], but, {}) is not None]
        if score == (0, 0) and len(candidates) > 1:
            # aucune regle n'a ne serait-ce qu'une condition vraie : on les cite toutes
            alternatives = []
            for r in candidates:
                v0 = unifier(r[1], but, {})
                alternatives.append(" et ".join(lisible(instancier(c, v0)) for c in r[2]))
            return [f"{decal}{lisible(but)} non déduit : aucune des règles "
                    f"{', '.join(r[0] for r in candidates)} ne s'applique "
                    f"(il faudrait {' ou '.join(alternatives)})"]
        textes = []
        for c, v in manque:
            t = type_condition(c)
            if t == "fait":
                textes.append(lisible(instancier(c, v)))
            elif t == "negation":
                textes.append(f"non {lisible(instancier(c[1:], v))} (faux)")
            else:
                try:
                    textes.append(f"{valeur(c[1], v)} {c[0]} {valeur(c[2], v)}")
                except ValueError:
                    textes.append(f"{c[1]} {c[0]} {c[2]}")
        lignes = [f"{decal}{lisible(but)} non déduit. Règle la plus proche : {regle[0]} "
                  f"({regle[3]}), il manque : {', '.join(textes)}"]
        deduits = {r[1][0] for r in self.regles}
        for c, v in manque:
            t = type_condition(c)
            if t == "fait" and c[0] in deduits:
                f = instancier(c, v)
                if not any(est_variable(x) for x in f[1:]):
                    lignes += self.expliquer(f, niveau + 1, vus)
            elif t == "negation":
                # le fait nie est vrai : on montre ce qui le rend vrai
                f = instancier(c[1:], v)
                if f in self.origine:
                    nom, conds = self.origine[f]
                    texte = next((r[3] for r in self.regles if r[0] == nom), "")
                    lignes.append(f"{decal}    {lisible(f)} est vrai, par {nom} ({texte}), "
                                  f"à partir de [{', '.join(conds)}]")
                    for x in conds:
                        if x.startswith("non "):
                            pred, args = x[4:].split("(", 1)
                            g = (pred,) + tuple(a.strip() for a in args[:-1].split(","))
                            lignes += self.expliquer(g, niveau + 2, vus)
        return lignes
