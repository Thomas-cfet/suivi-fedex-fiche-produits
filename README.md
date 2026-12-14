# Suivi FedEx automatique de la fiche produits

- `production/suivi_fedex.gs` : script Google Apps Script à coller dans le Google Sheet (API officielle FedEx Track).
- `demo/` : démo locale avec faux serveur FedEx et données fictives (`pip install -r requirements.txt && python demo.py`).

## Installation en production
1. Dans le Google Sheet : Extensions > Apps Script, coller `production/suivi_fedex.gs`.
2. Adapter `CONFIG` (nom de l'onglet, colonnes) aux vraies colonnes de la fiche.
3. Paramètres du projet > Propriétés du script : ajouter `FEDEX_CLIENT_ID` et `FEDEX_CLIENT_SECRET`.
   Ne jamais les écrire dans le code ni dans ce dépôt.
4. Tester d'abord avec `FEDEX_BASE: 'https://apis-sandbox.fedex.com'`, puis passer sur `https://apis.fedex.com`.
5. Déclencheurs : deux passages par jour, vers 9h00 et 17h30.

Si la logique de `demo/suivi.py` change, répercuter la modification dans le script de production.
