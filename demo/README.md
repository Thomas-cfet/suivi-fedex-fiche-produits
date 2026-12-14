# Démo suivi FedEx – fiche produits (données fictives)

## Lancer avec Claude Code
1. Décompresser ce dossier, ouvrir un terminal dedans, lancer `claude`.
2. Coller ce message :

   > Lis CLAUDE.md, installe les dépendances, lance la démo et résume-moi ce que montre chaque onglet du fichier Excel produit.

## Lancer sans Claude Code
```bash
pip install -r requirements.txt
python demo.py
```
Puis ouvrir `Fiche_produits_DEMO.xlsx`.

## Ce que montre la démo
11 produits fictifs, 2 passages (9h00 puis 17h30) :
livré, en transit → livré, en livraison → échec (bureau fermé), bloqué en douane toute la journée,
nouveau blocage douane l'après-midi, douane débloquée, étiquette créée mais colis pas parti,
numéro de suivi erroné, ligne sans numéro.
