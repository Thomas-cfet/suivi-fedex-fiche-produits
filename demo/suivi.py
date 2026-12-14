"""
Logique de suivi : même fonctionnement que le script Google Apps Script (suivi_fedex.gs).

1. Récupère un jeton FedEx (OAuth client_credentials)
2. Interroge FedEx par lots de 30 numéros
3. Classe chaque colis : livré / douane / exception / transit / erreur
4. Met à jour les colonnes ajoutées par le script, sans toucher aux autres
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

FUSEAU = ZoneInfo("Europe/Paris")
TAILLE_LOT = 30

COL_SUIVI = "Numéro de suivi"
COLONNES_AJOUTEES = ["Statut FedEx", "Dernier scan FedEx", "Lieu du dernier scan", "Mis à jour le", "Action requise"]

LIBELLES = {  # code FedEx -> libellé lisible pour l'équipe
    "DL": "Livré",
    "OD": "En cours de livraison",
    "IT": "En transit",
    "AR": "En transit",
    "DP": "En transit",
    "PU": "Pris en charge par FedEx",
    "OC": "Étiquette créée (pas encore remis à FedEx)",
    "CD": "Bloqué en douane",
    "DE": "Échec de livraison",
    "SE": "Incident d'expédition",
    "RS": "Retour à l'expéditeur",
    "CA": "Annulé",
}


def _post(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("FedEx %s : %s" % (e.code, e.read().decode()[:300]))


def jeton(base, client_id, secret):
    data = urllib.parse.urlencode({"grant_type": "client_credentials",
                                   "client_id": client_id, "client_secret": secret}).encode()
    return _post(base + "/oauth/token", data,
                 {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]


def suivre_lot(base, tok, numeros):
    corps = {"includeDetailedScans": True,
             "trackingInfo": [{"trackingNumberInfo": {"trackingNumber": n}} for n in numeros]}
    rep = _post(base + "/track/v1/trackingnumbers", json.dumps(corps).encode(),
                {"Content-Type": "application/json", "Authorization": "Bearer " + tok, "X-locale": "en_US"})
    return {c["trackingNumber"]: (c.get("trackResults") or [None])[0]
            for c in rep.get("output", {}).get("completeTrackResults", [])}


def interpreter(res):
    """Traduit un trackResult FedEx en informations pour la fiche."""
    if not res:
        return {"cat": "erreur", "statut": "Introuvable chez FedEx", "date": None, "lieu": "", "action": ""}
    if res.get("error"):
        return {"cat": "erreur", "statut": "Introuvable chez FedEx",
                "date": None, "lieu": "", "action": "Vérifier le numéro de suivi"}

    d = res.get("latestStatusDetail", {})
    code = d.get("code") or d.get("derivedCode") or ""
    desc = d.get("description") or d.get("statusByLocale") or code
    anc = " ".join(a.get("reasonDescription", "") for a in d.get("ancillaryDetails", []))
    ev = (res.get("scanEvents") or [{}])[0]

    texte = " ".join([desc, anc, ev.get("eventDescription", ""), ev.get("exceptionDescription", "")]).lower()
    douane = code == "CD" or re.search(r"customs|clearance|douane|dédouan", texte) is not None

    if code == "DL":
        cat = "livre"
    elif douane:
        cat = "douane"
    elif code in ("DE", "SE", "RS", "CA") or ev.get("exceptionCode"):
        cat = "exception"
    else:
        cat = "transit"

    iso = ev.get("date") or next((x["dateTime"] for x in res.get("dateAndTimes", [])
                                  if x.get("type") == "ACTUAL_DELIVERY"), None)
    date = datetime.fromisoformat(iso).astimezone(FUSEAU).replace(tzinfo=None) if iso else None

    loc = ev.get("scanLocation") or d.get("scanLocation") or {}
    lieu = ", ".join(x for x in [(loc.get("city") or "").title(), loc.get("countryCode")] if x)

    detail = " – ".join(x for x in [ev.get("exceptionDescription", ""), anc] if x) or desc
    action = ""
    if cat == "douane":
        action = "OUI – bloqué en douane : " + detail
    elif cat == "exception":
        action = "OUI – " + detail

    return {"cat": cat, "statut": LIBELLES.get(code, desc), "date": date, "lieu": lieu, "action": action}


def mettre_a_jour(lignes, base, client_id, secret, quand, ignorer_livres=True):
    """Met à jour les lignes (liste de dicts) comme le ferait le script sur le Google Sheet."""
    for l in lignes:
        for c in COLONNES_AJOUTEES:
            l.setdefault(c, None)
        l.setdefault("_cat", None)

    a_suivre = []
    for l in lignes:
        num = re.sub(r"\s", "", str(l.get(COL_SUIVI) or ""))
        if not num:
            continue
        if ignorer_livres and str(l.get("Statut FedEx") or "").startswith("Livré"):
            continue
        a_suivre.append((l, num))

    compteur = {"interroges": len(a_suivre), "livre": 0, "douane": 0, "exception": 0, "transit": 0, "erreur": 0}
    a_traiter = []
    if not a_suivre:
        return compteur, a_traiter

    tok = jeton(base, client_id, secret)
    for k in range(0, len(a_suivre), TAILLE_LOT):
        lot = a_suivre[k:k + TAILLE_LOT]
        try:
            resultats = suivre_lot(base, tok, [n for _, n in lot])
            erreur_lot = None
        except Exception as e:  # le passage continue, réessai au suivant
            resultats, erreur_lot = {}, str(e)

        for l, num in lot:
            info = ({"cat": "erreur", "statut": "Erreur API (réessai au prochain passage)",
                     "date": None, "lieu": "", "action": ""} if erreur_lot else interpreter(resultats.get(num)))
            l["Statut FedEx"] = info["statut"]
            l["Dernier scan FedEx"] = info["date"] or l["Dernier scan FedEx"]
            l["Lieu du dernier scan"] = info["lieu"] or l["Lieu du dernier scan"]
            l["Mis à jour le"] = quand
            l["Action requise"] = info["action"]
            l["_cat"] = info["cat"]
            compteur[info["cat"]] += 1
            if info["action"]:
                a_traiter.append("%s (%s) – %s" % (l.get("Produit", ""), num, info["action"]))
    return compteur, a_traiter
