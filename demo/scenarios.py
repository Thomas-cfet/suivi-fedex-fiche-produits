"""
Données 100 % FICTIVES pour la démo.

- FICHE : la fiche produits "actuelle", telle qu'elle est remplie à la main aujourd'hui.
- SCENARIOS : ce que la fausse API FedEx répond pour chaque numéro de suivi,
  au passage du matin (9h00) et à celui du soir (17h30).
  None = numéro inconnu chez FedEx.

Pour tester d'autres cas, il suffit de modifier ce fichier.
"""
from datetime import date

PASSAGES = [
    ("matin", "2026-12-14T09:00:00"),
    ("soir", "2026-12-14T17:30:00"),
]


def ev(code, desc, event, city, country, date_iso, exc="", reason=""):
    """Un état de colis, au format utilisé par la fausse API FedEx."""
    return {
        "code": code,          # code statut FedEx (DL, IT, OD, CD, DE, PU, OC…)
        "desc": desc,          # libellé du statut
        "event": event,        # description du dernier scan
        "city": city,
        "country": country,
        "date": date_iso,      # date + heure du dernier scan, avec fuseau
        "exc": exc,            # description d'exception éventuelle
        "reason": reason,      # raison détaillée éventuelle
    }


FICHE = [
    {"Produit": 'Short running 5" – Noir', "Référence": "SR5-NOI-M", "N° de série": "SN-26-00117",
     "Quantité": 120, "Origine": "Portugal", "Date d'expédition": date(2026, 12, 8),
     "Numéro de suivi": "794600000101", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "T-shirt running – Blanc", "Référence": "TSR-BLA-L", "N° de série": "SN-26-00118",
     "Quantité": 200, "Origine": "Portugal", "Date d'expédition": date(2026, 12, 10),
     "Numéro de suivi": "794600000102", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": 'Short trail 7" – Olive', "Référence": "ST7-OLI-M", "N° de série": "SN-26-00121",
     "Quantité": 80, "Origine": "Italie", "Date d'expédition": date(2026, 12, 11),
     "Numéro de suivi": "794600000103", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "Débardeur running – Gris", "Référence": "DBR-GRI-S", "N° de série": "SN-26-00125",
     "Quantité": 150, "Origine": "Maroc", "Date d'expédition": date(2026, 12, 9),
     "Numéro de suivi": "794600000104", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "Coupe-vent running – Sable", "Référence": "CVR-SAB-M", "N° de série": "SN-26-00130",
     "Quantité": 60, "Origine": "États-Unis", "Date d'expédition": date(2026, 12, 11),
     "Numéro de suivi": "794600000105", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "Chaussettes running (lot de 3)", "Référence": "CHR-LOT3", "N° de série": "SN-26-00133",
     "Quantité": 300, "Origine": "Portugal", "Date d'expédition": date(2026, 12, 12),
     "Numéro de suivi": "794600000106", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "Legging running – Noir", "Référence": "LGR-NOI-S", "N° de série": "SN-26-00140",
     "Quantité": 90, "Origine": "Portugal", "Date d'expédition": date(2026, 12, 12),
     "Numéro de suivi": "794600000107", "Statut (saisi à la main)": "Expédié", "Commentaire": ""},
    {"Produit": "Casquette running – Bleu nuit", "Référence": "CAS-BLN-U", "N° de série": "SN-26-00142",
     "Quantité": 110, "Origine": "Portugal", "Date d'expédition": date(2026, 12, 13),
     "Numéro de suivi": "794600000108", "Statut (saisi à la main)": "Expédié", "Commentaire": ""},
    {"Produit": "Veste thermique – Noir", "Référence": "VTH-NOI-L", "N° de série": "SN-26-00144",
     "Quantité": 40, "Origine": "Chine", "Date d'expédition": date(2026, 12, 10),
     "Numéro de suivi": "794600000190", "Statut (saisi à la main)": "?", "Commentaire": "Numéro à vérifier"},
    {"Produit": "T-shirt running – Noir", "Référence": "TSR-NOI-M", "N° de série": "SN-26-00146",
     "Quantité": 180, "Origine": "Turquie", "Date d'expédition": date(2026, 12, 9),
     "Numéro de suivi": "794600000110", "Statut (saisi à la main)": "En transit", "Commentaire": ""},
    {"Produit": "Bandeau running – Gris", "Référence": "BDR-GRI-U", "N° de série": "SN-26-00150",
     "Quantité": 70, "Origine": "Portugal", "Date d'expédition": None,
     "Numéro de suivi": "", "Statut (saisi à la main)": "À expédier", "Commentaire": "Pas encore parti"},
]


SCENARIOS = {
    # 1. Déjà livré dès le matin → ignoré au passage du soir
    "794600000101": {
        "matin": ev("DL", "Delivered", "Delivered", "PARIS", "FR", "2026-12-13T10:42:00+01:00"),
        "soir": ev("DL", "Delivered", "Delivered", "PARIS", "FR", "2026-12-13T10:42:00+01:00"),
    },
    # 2. En transit le matin → en cours de livraison le soir
    "794600000102": {
        "matin": ev("IT", "In transit", "Arrived at FedEx hub", "ROISSY CHARLES DE GAULLE", "FR", "2026-12-14T06:15:00+01:00"),
        "soir": ev("OD", "On FedEx vehicle for delivery", "On FedEx vehicle for delivery", "PARIS", "FR", "2026-12-14T13:05:00+01:00"),
    },
    # 3. En transit le matin → livré l'après-midi
    "794600000103": {
        "matin": ev("IT", "In transit", "Departed FedEx hub", "LIEGE", "BE", "2026-12-14T04:50:00+01:00"),
        "soir": ev("DL", "Delivered", "Delivered", "PARIS", "FR", "2026-12-14T15:22:00+01:00"),
    },
    # 4. Bloqué en douane matin ET soir → intervention requise
    "794600000104": {
        "matin": ev("CD", "Clearance delay", "Clearance delay - Import", "ROISSY CHARLES DE GAULLE", "FR",
                    "2026-12-13T18:30:00+01:00", exc="Import documentation required",
                    reason="Commercial invoice missing or incomplete"),
        "soir": ev("CD", "Clearance delay", "Clearance delay - Import", "ROISSY CHARLES DE GAULLE", "FR",
                   "2026-12-13T18:30:00+01:00", exc="Import documentation required",
                   reason="Commercial invoice missing or incomplete"),
    },
    # 5. En transit le matin → bloqué en douane l'après-midi (nouveau blocage)
    "794600000105": {
        "matin": ev("IT", "In transit", "Departed FedEx hub", "MEMPHIS, TN", "US", "2026-12-13T22:10:00-06:00"),
        "soir": ev("CD", "Clearance delay", "Clearance delay - Import", "ROISSY CHARLES DE GAULLE", "FR",
                   "2026-12-14T14:02:00+01:00", exc="Duties and taxes due",
                   reason="Import duties and taxes must be paid before release"),
    },
    # 6. En livraison le matin → échec de livraison l'après-midi
    "794600000106": {
        "matin": ev("OD", "On FedEx vehicle for delivery", "On FedEx vehicle for delivery", "PARIS", "FR", "2026-12-14T08:20:00+01:00"),
        "soir": ev("DE", "Delivery exception", "Delivery exception", "PARIS", "FR", "2026-12-14T11:47:00+01:00",
                   exc="Business closed - delivery attempted"),
    },
    # 7. Étiquette créée mais colis pas encore remis à FedEx
    "794600000107": {
        "matin": ev("OC", "Label created", "Shipment information sent to FedEx", "PORTO", "PT", "2026-12-12T16:00:00+00:00"),
        "soir": ev("OC", "Label created", "Shipment information sent to FedEx", "PORTO", "PT", "2026-12-12T16:00:00+00:00"),
    },
    # 8. Pris en charge le matin → en transit le soir
    "794600000108": {
        "matin": ev("PU", "Picked up", "Picked up", "LISBOA", "PT", "2026-12-14T07:30:00+00:00"),
        "soir": ev("IT", "In transit", "Departed FedEx location", "LISBOA", "PT", "2026-12-14T13:10:00+00:00"),
    },
    # 9. "794600000190" absent → introuvable chez FedEx (erreur de saisie)
    # 10. Bloqué en douane le matin → débloqué l'après-midi
    "794600000110": {
        "matin": ev("CD", "Clearance delay", "Clearance delay - Import", "ROISSY CHARLES DE GAULLE", "FR",
                    "2026-12-13T21:15:00+01:00", exc="Awaiting customs inspection",
                    reason="Shipment selected for customs inspection"),
        "soir": ev("IT", "In transit", "International shipment release - Import", "ROISSY CHARLES DE GAULLE", "FR",
                   "2026-12-14T12:30:00+01:00"),
    },
}
