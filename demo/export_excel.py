"""Écrit le classeur Excel de démonstration (avant / après 9h / après 17h30 / journal)."""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from suivi import COLONNES_AJOUTEES

FORMAT_DATE = "dd/mm/yyyy hh:mm"
FORMAT_JOUR = "dd/mm/yyyy"

ENTETE_FICHE = PatternFill("solid", fgColor="1F2937")      # gris foncé : colonnes existantes
ENTETE_SCRIPT = PatternFill("solid", fgColor="1D4ED8")     # bleu : colonnes ajoutées par le script
COULEURS = {
    "livre": "D9EAD3",
    "douane": "F4CCCC",
    "exception": "FCE5CD",
    "transit": "FFF2CC",
    "erreur": "D9D9D9",
}
BORDURE = Border(bottom=Side(style="thin", color="E5E7EB"))

LARGEURS = {
    "Produit": 32, "Référence": 13, "N° de série": 14, "Quantité": 9, "Origine": 12,
    "Date d'expédition": 14, "Numéro de suivi": 15, "Statut (saisi à la main)": 15, "Commentaire": 18,
    "Statut FedEx": 40, "Dernier scan FedEx": 17, "Lieu du dernier scan": 28, "Mis à jour le": 16,
    "Action requise": 60,
}


def _entete(ws, colonnes, ajoutees):
    for j, c in enumerate(colonnes, 1):
        cell = ws.cell(row=1, column=j, value=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = ENTETE_SCRIPT if c in ajoutees else ENTETE_FICHE
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(j)].width = LARGEURS.get(c, 16)
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "B2"


def feuille_fiche(wb, titre, lignes, colonnes_base, avec_script):
    ws = wb.create_sheet(titre)
    colonnes = colonnes_base + (COLONNES_AJOUTEES if avec_script else [])
    _entete(ws, colonnes, set(COLONNES_AJOUTEES))
    for i, l in enumerate(lignes, 2):
        for j, c in enumerate(colonnes, 1):
            v = l.get(c)
            cell = ws.cell(row=i, column=j, value=v if v not in ("", None) else None)
            cell.border = BORDURE
            cell.alignment = Alignment(vertical="center")
            if c == "Date d'expédition":
                cell.number_format = FORMAT_JOUR
            elif c in ("Dernier scan FedEx", "Mis à jour le"):
                cell.number_format = FORMAT_DATE
            elif c == "Numéro de suivi":
                cell.number_format = "@"
            if c == "Statut FedEx" and l.get("_cat"):
                cell.fill = PatternFill("solid", fgColor=COULEURS[l["_cat"]])
                cell.font = Font(bold=True)
            if c == "Action requise" and v:
                cell.font = Font(bold=True, color="B91C1C")
                cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(colonnes)), len(lignes) + 1)
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    return ws


def feuille_journal(wb, journal):
    ws = wb.create_sheet("Journal suivi")
    colonnes = ["Date et heure", "Colis interrogés", "Livrés", "Bloqués douane",
                "Autres exceptions", "En transit", "Erreurs", "Colis à traiter"]
    _entete(ws, colonnes, set())
    for j, w in enumerate([17, 15, 9, 14, 16, 11, 9, 90], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, (quand, c, a_traiter) in enumerate(journal, 2):
        valeurs = [quand, c["interroges"], c["livre"], c["douane"], c["exception"], c["transit"], c["erreur"],
                   "\n".join(a_traiter)]
        for j, v in enumerate(valeurs, 1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.alignment = Alignment(vertical="top", wrap_text=(j == 8))
        ws.cell(row=i, column=1).number_format = FORMAT_DATE
    return ws


def feuille_lisezmoi(wb):
    ws = wb.active
    ws.title = "Lisez-moi"
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 110
    lignes = [
        ("DÉMO – SUIVI FEDEX AUTOMATIQUE DE LA FICHE PRODUITS", "titre"),
        ("Toutes les données sont FICTIVES (produits, numéros de suivi, statuts). Aucune connexion à FedEx.", "alerte"),
        ("", None),
        ("Ce que montre ce fichier", "sous"),
        ("1 - Avant : la fiche telle qu'elle est tenue à la main aujourd'hui (statut saisi manuellement, souvent en retard).", None),
        ("2 - Après 9h00 : la fiche après le passage automatique du matin.", None),
        ("3 - Après 17h30 : la fiche après le passage du soir (des colis ont avancé, d'autres se sont bloqués).", None),
        ("Journal suivi : une ligne par passage, avec date, heure, compteurs et liste des colis à traiter.", None),
        ("", None),
        ("Colonnes ajoutées par le script (en-tête bleu)", "sous"),
        ("Statut FedEx : dernier statut connu chez FedEx, coloré selon la situation.", None),
        ("Dernier scan FedEx : date et heure (heure de Paris) du dernier mouvement du colis chez FedEx.", None),
        ("Lieu du dernier scan : ville et pays du dernier scan.", None),
        ("Mis à jour le : date et heure du passage du script sur la ligne.", None),
        ("Action requise : rempli seulement quand il faut intervenir (douane, échec de livraison, numéro invalide).", None),
        ("Les colonnes existantes (en-tête gris foncé) ne sont jamais modifiées.", None),
        ("", None),
        ("Code couleur du statut", "sous"),
        ("Vert : livré    Jaune : en transit / en livraison    Rouge : bloqué en douane    "
         "Orange : autre incident    Gris : numéro introuvable ou erreur", None),
        ("", None),
        ("Règles", "sous"),
        ("Un colis livré n'est plus interrogé aux passages suivants (sa date « Mis à jour le » reste celle du passage où il a été vu livré).", None),
        ("Une ligne sans numéro de suivi est ignorée.", None),
        ("En production : script Google Apps Script dans le Google Sheet, API officielle FedEx, passages vers 9h00 et 17h30 (± 15 min).", None),
    ]
    for i, (texte, style) in enumerate(lignes, 2):
        cell = ws.cell(row=i, column=2, value=texte)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if style == "titre":
            cell.font = Font(bold=True, size=15)
        elif style == "sous":
            cell.font = Font(bold=True, size=12, color="1D4ED8")
        elif style == "alerte":
            cell.font = Font(bold=True, color="B91C1C")
    return ws


def ecrire(chemin, colonnes_base, avant, apres_matin, apres_soir, journal):
    wb = Workbook()
    feuille_lisezmoi(wb)
    feuille_fiche(wb, "1 - Avant (fiche actuelle)", avant, colonnes_base, avec_script=False)
    feuille_fiche(wb, "2 - Après 9h00", apres_matin, colonnes_base, avec_script=True)
    feuille_fiche(wb, "3 - Après 17h30", apres_soir, colonnes_base, avec_script=True)
    feuille_journal(wb, journal)
    wb.save(chemin)
