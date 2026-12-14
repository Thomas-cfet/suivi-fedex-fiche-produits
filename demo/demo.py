"""
Démo du suivi FedEx automatique de la fiche produits (données fictives).

Lancement :  python demo.py
Résultat  :  Fiche_produits_DEMO.xlsx  (avant / après 9h00 / après 17h30 / journal)
"""
import copy
import sys
from datetime import datetime

import mock_fedex
from export_excel import ecrire
from scenarios import FICHE, PASSAGES
from suivi import mettre_a_jour

SORTIE = "Fiche_produits_DEMO.xlsx"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    serveur, base = mock_fedex.demarrer()
    print("Faux FedEx lancé sur", base, "(données fictives)\n")

    colonnes_base = list(FICHE[0].keys())
    lignes = copy.deepcopy(FICHE)
    instantanes = [copy.deepcopy(lignes)]
    journal = []

    for moment, iso in PASSAGES:
        serveur.moment = moment
        quand = datetime.fromisoformat(iso)
        compteur, a_traiter = mettre_a_jour(lignes, base, mock_fedex.CLIENT_ID_DEMO,
                                            mock_fedex.CLIENT_SECRET_DEMO, quand)
        instantanes.append(copy.deepcopy(lignes))
        journal.append((quand, compteur, a_traiter))

        print("=== Passage du %s ===" % quand.strftime("%d/%m/%Y %H:%M"))
        print("  Colis interrogés : %(interroges)d | livrés : %(livre)d | douane : %(douane)d | "
              "autres incidents : %(exception)d | en transit : %(transit)d | erreurs : %(erreur)d" % compteur)
        if a_traiter:
            print("  E-mail d'alerte qui serait envoyé :")
            for x in a_traiter:
                print("   -", x)
        print()

    serveur.shutdown()
    ecrire(SORTIE, colonnes_base, *instantanes, journal)
    print("Fichier créé :", SORTIE)


if __name__ == "__main__":
    main()
