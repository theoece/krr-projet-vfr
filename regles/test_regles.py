"""
Tests du prototype de la seance 4. Lancer : python test_regles.py

Pour chaque scenario, verifie :
1. que le chainage avant donne la decision attendue ;
2. que le fichier Datalog regles.dl donne la meme decision, de deux facons :
   relu par notre moteur, et execute par clingo (si le module clingo est installe) ;
3. pour un refus, que l'explication cite la bonne regle et le bon fait manquant.
Verifie aussi qu'une conclusion est obtenue par plusieurs regles enchainees.
"""

import os

from base_regles import REGLES, _atome, exporter_datalog, lire_datalog
from moteur import Moteur
from scenarios import SCENARIOS, faits

ICI = os.path.dirname(os.path.abspath(__file__))
BUT = ("VolAutorise", "v1")


def decider(s, regles=REGLES):
    m = Moteur(regles)
    m.ajouter_faits(faits(s))
    m.chainage_avant()
    return m


def regles_seules(chemin):
    """Le texte de regles.dl sans les faits d'exemple (pour y mettre ceux d'un autre scenario)."""
    texte, garder = [], True
    for ligne in open(chemin, encoding="utf-8"):
        if ligne.startswith("% ---------- Faits du scenario"):
            garder = False
        if ligne.startswith("% Ce que clingo"):
            garder = True
        if garder:
            texte.append(ligne)
    return "".join(texte)


def clingo_autorise(programme, s):
    """Execute le programme Datalog avec clingo et dit si vol_autorise(v1) est dans le modele."""
    import clingo
    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], programme + "\n" + "\n".join(f"{_atome(f)}." for f in faits(s)))
    ctl.ground([("base", [])])
    modeles = []
    ctl.solve(on_model=lambda m: modeles.append({str(x) for x in m.symbols(shown=True)}))
    assert len(modeles) == 1, "un programme stratifie doit avoir un seul modele"
    return "vol_autorise(v1)" in modeles[0]


def profondeur(m, f):
    if f not in m.origine:
        return 0
    return 1 + max((profondeur(m, x) for _, x in m._premisses(m.origine[f][0], f) if x), default=0)


def main():
    exporter_datalog(os.path.join(ICI, "regles.dl"), faits(SCENARIOS[0]))
    regles_dl = lire_datalog(os.path.join(ICI, "regles.dl"))
    assert len(regles_dl) == len(REGLES), (len(regles_dl), len(REGLES))

    try:
        import clingo
        programme = regles_seules(os.path.join(ICI, "regles.dl"))
        print(f"clingo {clingo.__version__} : le fichier regles.dl est aussi execute par clingo\n")
    except ImportError:
        programme = None
        print("clingo non installe (pip install clingo) : colonne clingo ignoree\n")

    erreurs = 0
    print(f"{'Scenario':48} {'attendu':8} {'moteur':7} {'datalog':8} {'clingo':7} explication")
    for s in SCENARIOS:
        m = decider(s)
        obtenu = m.demander(BUT)
        datalog = decider(s, regles_dl).demander(BUT)
        par_clingo = clingo_autorise(programme, s) if programme else datalog
        expl = "-"
        expl_ok = True
        if s["explication"]:
            derniere = m.expliquer(BUT)[-1]
            regle, manque = s["explication"]
            if " est vrai, par " in derniere:
                expl_ok = f"par {regle} (" in derniere and manque in derniere
            elif "aucune des règles" in derniere:
                expl_ok = regle in derniere and manque in derniere
            else:
                expl_ok = f"proche : {regle} (" in derniere and manque in derniere.split("il manque :")[1]
            expl = f"{regle}, {manque}"
        ok = obtenu == datalog == par_clingo == s["attendu"] and expl_ok
        erreurs += not ok
        mot = lambda b: "oui" if b else "non"
        print(f"{s['nom'][:48]:48} {mot(s['attendu']):8} {mot(obtenu):7} {mot(datalog):8} "
              f"{mot(par_clingo) if programme else '-':7} {expl}"
              f"{'' if ok else '   <-- ERREUR'}")

    m = decider(SCENARIOS[0])
    print(f"\nS1 : VolAutorise(v1) obtenu par {profondeur(m, BUT)} regles enchainees")
    assert profondeur(m, BUT) >= 2
    print(f"Regles : {len(REGLES)} lignes Datalog (R1 a R28, R16 en deux regles R16a et R16b)")
    print("\nTous les tests passent." if erreurs == 0 else f"\n{erreurs} test(s) en erreur.")
    return erreurs


if __name__ == "__main__":
    raise SystemExit(main())
