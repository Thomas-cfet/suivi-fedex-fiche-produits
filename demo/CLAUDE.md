# Démo – suivi FedEx automatique de la fiche produits

## Contexte
Maquette fictive pour montrer à l'équipe ce que donnerait l'automatisation
de la fiche produits (Google Sheet) qui suit les livraisons FedEx : deux mises à jour
par jour (vers 9h00 et 17h30), avec statut, date et heure du dernier scan,
lieu, horodatage du passage et colonne « Action requise » (douane, échec de livraison…).

La version de production prévue est le script Google Apps Script `suivi_fedex.gs`
(dans le Google Sheet, API officielle FedEx Track). Ce dossier n'en est qu'une démo locale.

## Lancer la démo
```bash
pip install -r requirements.txt
python demo.py
```
Résultat : `Fiche_produits_DEMO.xlsx` avec 5 onglets
(Lisez-moi, 1 - Avant, 2 - Après 9h00, 3 - Après 17h30, Journal suivi)
et, dans le terminal, le résumé de chaque passage et l'e-mail d'alerte qui serait envoyé.

## Structure
- `scenarios.py` : fiche fictive (FICHE) + réponses FedEx par colis et par passage (SCENARIOS). C'est ici qu'on ajoute/modifie des cas.
- `mock_fedex.py` : faux serveur FedEx local (`/oauth/token`, `/track/v1/trackingnumbers`), réponses au format réel de l'API Track.
- `suivi.py` : logique de mise à jour (jeton, lots de 30, classement livré/douane/exception/transit/erreur, colonnes ajoutées). Même logique que `suivi_fedex.gs`.
- `export_excel.py` : mise en forme du classeur (couleurs, formats de date, journal).
- `demo.py` : orchestre les deux passages et écrit le fichier.
- `suivi_fedex.gs` : script de production (Apps Script), pour référence.

## Règles
- Données 100 % fictives uniquement. Ne jamais mettre de vrais numéros de suivi, identifiants FedEx,
  données Satisfy ou liens vers le vrai Google Sheet dans ce dossier.
- Ne jamais appeler la vraie API FedEx depuis cette démo.
- Si la logique de `suivi.py` change (classement, libellés, colonnes), signaler qu'il faut
  répercuter le même changement dans `suivi_fedex.gs`.
- Textes visibles par l'équipe en français ; dates au format jj/mm/aaaa hh:mm, heure de Paris.
- Les colonnes existantes de la fiche ne doivent jamais être modifiées par le script ;
  il n'écrit que dans les colonnes ajoutées (en-tête bleu).

## Demandes fréquentes
- « Ajoute un cas » → nouvelle ligne dans FICHE + entrée dans SCENARIOS (matin/soir), relancer `python demo.py`.
- « Adapte aux vraies colonnes » → renommer les clés de FICHE et `COL_SUIVI` dans `suivi.py` (et `NOM_ONGLET` / `COLONNES` dans `suivi_fedex.gs`).
- « Change les libellés » → dictionnaire `LIBELLES` dans `suivi.py`.
