"""
Demonstration du prototype.

  python demo.py            la decision pour chaque scenario
  python demo.py S7         un scenario : faits deduits, puis preuve ou explication du refus
"""

import sys

from base_regles import REGLES
from moteur import Moteur, lisible
from scenarios import SCENARIOS, faits

BUT = ("VolAutorise", "v1")

if __name__ == "__main__":
    filtre = sys.argv[1] if len(sys.argv) > 1 else None
    for s in SCENARIOS:
        if filtre and not s["nom"].startswith(filtre + " "):
            continue
        m = Moteur(REGLES)
        m.ajouter_faits(faits(s))
        print("=" * 78)
        print(s["nom"])
        if filtre:
            print()
        m.chainage_avant(afficher=bool(filtre))
        ok = m.demander(BUT)
        print("Decision :", "VOL AUTORISE" if ok else "VOL REFUSE")
        if not filtre:
            continue
        if ok:
            print("\nPreuve :")
            for ligne in m.preuve(BUT):
                print("   ", ligne)
        else:
            print("\nPourquoi le vol est refuse :")
            for ligne in m.expliquer(BUT):
                print("   ", ligne)
