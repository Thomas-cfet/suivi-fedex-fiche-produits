/**
 * Suivi FedEx automatique – fiche produits Satisfy
 * ------------------------------------------------
 * Met à jour le Google Sheet à partir de l'API FedEx Track
 * (Basic Integrated Visibility), 2 fois par jour.
 *
 * Colonnes écrites par le script (créées automatiquement si absentes) :
 *   - Statut FedEx            : dernier statut renvoyé par FedEx
 *   - Dernier scan FedEx      : date + heure du dernier scan FedEx (heure de Paris)
 *   - Lieu du dernier scan    : ville / pays du dernier scan
 *   - Mis à jour le           : date + heure du passage du script
 *   - Action requise          : "OUI – …" si douane ou exception, vide sinon
 * Un onglet "Journal suivi" garde l'historique de chaque passage (date, heure, compteurs).
 *
 * Installation : voir les instructions envoyées avec ce fichier.
 */

const CONFIG = {
  NOM_ONGLET: 'Fiche produits',        // ← nom exact de l'onglet à mettre à jour
  LIGNE_EN_TETE: 1,                    // ← ligne qui contient les titres de colonnes
  FUSEAU: 'Europe/Paris',
  FORMAT_DATE: 'dd/MM/yyyy HH:mm',
  IGNORER_LIVRES: true,                // ne plus interroger FedEx pour les colis déjà livrés
  EMAIL_ALERTE: '',                    // ← optionnel : adresse qui reçoit un e-mail si colis bloqué
  COLONNES: {
    suivi: 'Numéro de suivi',          // ← titre EXACT de la colonne des numéros FedEx (doit exister)
    statut: 'Statut FedEx',
    dernierScan: 'Dernier scan FedEx',
    lieu: 'Lieu du dernier scan',
    miseAJour: 'Mis à jour le',
    action: 'Action requise',
  },
  ONGLET_JOURNAL: 'Journal suivi',
  HEURES: [{ h: 9, m: 0 }, { h: 17, m: 30 }], // passages quotidiens (± 15 min, limite Google)
  FEDEX_BASE: 'https://apis.fedex.com',        // tests : 'https://apis-sandbox.fedex.com'
  TAILLE_LOT: 30,                              // max FedEx par requête
};

const COULEURS = {
  livre: '#d9ead3',     // vert
  douane: '#f4cccc',    // rouge
  exception: '#fce5cd', // orange
  transit: '#fff2cc',   // jaune
  erreur: '#d9d9d9',    // gris
};

/* ========================= Menu ========================= */

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Suivi FedEx')
    .addItem('Mettre à jour maintenant', 'majSuivi')
    .addItem('Installer les mises à jour automatiques (9h et 17h30)', 'installerDeclencheurs')
    .addToUi();
}

/* ===================== Fonction principale ===================== */

function majSuivi() {
  const verrou = LockService.getScriptLock();
  if (!verrou.tryLock(30 * 1000)) return; // un passage est déjà en cours

  try {
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const sh = ss.getSheetByName(CONFIG.NOM_ONGLET);
    if (!sh) throw new Error('Onglet introuvable : "' + CONFIG.NOM_ONGLET + '"');

    const cols = trouverColonnes_(sh);
    const premiere = CONFIG.LIGNE_EN_TETE + 1;
    const nb = sh.getLastRow() - CONFIG.LIGNE_EN_TETE;
    if (nb <= 0) return;

    // Lecture colonne par colonne (on n'écrase jamais les autres colonnes du fichier)
    const lire = (c) => sh.getRange(premiere, c + 1, nb, 1).getValues();
    const suivi = lire(cols.suivi);
    const statut = lire(cols.statut);
    const scan = lire(cols.dernierScan);
    const lieu = lire(cols.lieu);
    const maj = lire(cols.miseAJour);
    const action = lire(cols.action);
    const fonds = sh.getRange(premiere, cols.statut + 1, nb, 1).getBackgrounds();

    // Numéros à interroger
    const aSuivre = [];
    suivi.forEach((r, i) => {
      const num = String(r[0] || '').replace(/\s/g, '');
      if (!num) return;
      if (CONFIG.IGNORER_LIVRES && String(statut[i][0]).indexOf('Livré') === 0) return;
      aSuivre.push({ i: i, num: num });
    });

    const maintenant = new Date();
    const compteur = { interroges: aSuivre.length, livre: 0, douane: 0, exception: 0, transit: 0, erreur: 0 };
    const bloques = [];

    if (aSuivre.length) {
      const jeton = jetonFedex_();
      for (let k = 0; k < aSuivre.length; k += CONFIG.TAILLE_LOT) {
        const lot = aSuivre.slice(k, k + CONFIG.TAILLE_LOT);
        let resultats = {};
        let erreurLot = null;
        try {
          resultats = suivreLot_(jeton, lot.map((x) => x.num));
        } catch (e) {
          erreurLot = e.message;
        }

        lot.forEach(({ i, num }) => {
          const info = erreurLot
            ? { cat: 'erreur', statut: 'Erreur API (réessai au prochain passage)', date: null, lieu: '', action: '' }
            : interpreter_(resultats[num]);

          statut[i][0] = info.statut;
          scan[i][0] = info.date || scan[i][0];
          lieu[i][0] = info.lieu || lieu[i][0];
          maj[i][0] = maintenant;
          action[i][0] = info.action;
          fonds[i][0] = COULEURS[info.cat];
          compteur[info.cat]++;
          if (info.cat === 'douane' || info.cat === 'exception') {
            bloques.push(num + ' – ' + info.statut);
          }
        });
      }
    }

    // Écriture
    const ecrire = (c, v) => sh.getRange(premiere, c + 1, nb, 1).setValues(v);
    ecrire(cols.statut, statut);
    ecrire(cols.dernierScan, scan);
    ecrire(cols.lieu, lieu);
    ecrire(cols.miseAJour, maj);
    ecrire(cols.action, action);
    sh.getRange(premiere, cols.statut + 1, nb, 1).setBackgrounds(fonds);
    sh.getRange(premiere, cols.dernierScan + 1, nb, 1).setNumberFormat(CONFIG.FORMAT_DATE);
    sh.getRange(premiere, cols.miseAJour + 1, nb, 1).setNumberFormat(CONFIG.FORMAT_DATE);

    journaliser_(ss, maintenant, compteur);
    alerter_(maintenant, bloques);
  } finally {
    verrou.releaseLock();
  }
}

/* ===================== Interprétation FedEx ===================== */

function interpreter_(res) {
  if (!res) {
    return { cat: 'erreur', statut: 'Introuvable chez FedEx', date: null, lieu: '', action: '' };
  }
  if (res.error) {
    return { cat: 'erreur', statut: 'Erreur FedEx : ' + (res.error.message || res.error.code), date: null, lieu: '', action: '' };
  }

  const d = res.latestStatusDetail || {};
  const code = d.code || d.derivedCode || '';
  const desc = d.description || d.statusByLocale || code;
  const anc = (d.ancillaryDetails || []).map((a) => a.reasonDescription || '').join(' ');
  const ev = (res.scanEvents || [])[0] || {};

  const texte = [desc, anc, ev.eventDescription, ev.exceptionDescription].join(' ').toLowerCase();
  const douane = code === 'CD' || /customs|clearance|douane|dédouan/.test(texte);

  let cat;
  if (code === 'DL') cat = 'livre';
  else if (douane) cat = 'douane';
  else if (['DE', 'SE', 'RS', 'CA'].indexOf(code) !== -1 || ev.exceptionCode) cat = 'exception';
  else cat = 'transit';

  // Date + heure du dernier scan (ou de la livraison effective)
  let iso = ev.date;
  if (!iso) {
    const liv = (res.dateAndTimes || []).find((x) => x.type === 'ACTUAL_DELIVERY');
    iso = liv && liv.dateTime;
  }
  const date = iso ? new Date(iso) : null;

  const loc = ev.scanLocation || d.scanLocation || {};
  const lieu = [loc.city, loc.countryCode].filter(Boolean).join(', ');

  const detail = (ev.exceptionDescription || anc || desc).trim();
  let action = '';
  if (cat === 'douane') action = 'OUI – bloqué en douane : ' + detail;
  if (cat === 'exception') action = 'OUI – ' + detail;

  return { cat: cat, statut: cat === 'livre' ? 'Livré' : desc, date: date, lieu: lieu, action: action };
}

/* ========================= Appels FedEx ========================= */

function jetonFedex_() {
  const cache = CacheService.getScriptCache();
  const enCache = cache.get('fedex_token');
  if (enCache) return enCache;

  const p = PropertiesService.getScriptProperties();
  const id = p.getProperty('FEDEX_CLIENT_ID');
  const secret = p.getProperty('FEDEX_CLIENT_SECRET');
  if (!id || !secret) {
    throw new Error('Ajoute FEDEX_CLIENT_ID et FEDEX_CLIENT_SECRET dans Paramètres du projet > Propriétés du script.');
  }

  const r = UrlFetchApp.fetch(CONFIG.FEDEX_BASE + '/oauth/token', {
    method: 'post',
    contentType: 'application/x-www-form-urlencoded',
    payload: { grant_type: 'client_credentials', client_id: id, client_secret: secret },
    muteHttpExceptions: true,
  });
  if (r.getResponseCode() !== 200) {
    throw new Error('Connexion FedEx refusée (' + r.getResponseCode() + ') : ' + r.getContentText().slice(0, 300));
  }
  const json = JSON.parse(r.getContentText());
  cache.put('fedex_token', json.access_token, Math.max(60, (json.expires_in || 3600) - 300));
  return json.access_token;
}

function suivreLot_(jeton, numeros) {
  const corps = {
    includeDetailedScans: true,
    trackingInfo: numeros.map((n) => ({ trackingNumberInfo: { trackingNumber: n } })),
  };
  const r = UrlFetchApp.fetch(CONFIG.FEDEX_BASE + '/track/v1/trackingnumbers', {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: 'Bearer ' + jeton, 'X-locale': 'en_US' },
    payload: JSON.stringify(corps),
    muteHttpExceptions: true,
  });
  if (r.getResponseCode() !== 200) {
    throw new Error('FedEx Track ' + r.getResponseCode() + ' : ' + r.getContentText().slice(0, 300));
  }
  const sortie = JSON.parse(r.getContentText()).output || {};
  const parNumero = {};
  (sortie.completeTrackResults || []).forEach((c) => {
    parNumero[c.trackingNumber] = (c.trackResults || [])[0];
  });
  return parNumero;
}

/* ===================== Colonnes, journal, alertes ===================== */

function trouverColonnes_(sh) {
  const largeur = Math.max(sh.getLastColumn(), 1);
  const enTetes = sh.getRange(CONFIG.LIGNE_EN_TETE, 1, 1, largeur).getValues()[0].map((v) => String(v).trim());
  const cols = {};
  Object.keys(CONFIG.COLONNES).forEach((cle) => {
    const titre = CONFIG.COLONNES[cle];
    let idx = enTetes.indexOf(titre);
    if (idx === -1) {
      if (cle === 'suivi') throw new Error('Colonne des numéros de suivi introuvable : "' + titre + '"');
      idx = enTetes.length;
      sh.getRange(CONFIG.LIGNE_EN_TETE, idx + 1).setValue(titre).setFontWeight('bold');
      enTetes.push(titre);
    }
    cols[cle] = idx;
  });
  return cols;
}

function journaliser_(ss, quand, c) {
  let j = ss.getSheetByName(CONFIG.ONGLET_JOURNAL);
  if (!j) {
    j = ss.insertSheet(CONFIG.ONGLET_JOURNAL);
    j.appendRow(['Date et heure', 'Colis interrogés', 'Livrés', 'Bloqués douane', 'Autres exceptions', 'En transit', 'Erreurs']);
    j.getRange(1, 1, 1, 7).setFontWeight('bold');
  }
  j.appendRow([quand, c.interroges, c.livre, c.douane, c.exception, c.transit, c.erreur]);
  j.getRange(j.getLastRow(), 1).setNumberFormat(CONFIG.FORMAT_DATE);
}

function alerter_(quand, bloques) {
  if (!CONFIG.EMAIL_ALERTE || !bloques.length) return;
  const heure = Utilities.formatDate(quand, CONFIG.FUSEAU, CONFIG.FORMAT_DATE);
  MailApp.sendEmail(
    CONFIG.EMAIL_ALERTE,
    'Suivi FedEx – ' + bloques.length + ' colis à traiter (' + heure + ')',
    'Colis nécessitant une intervention :\n\n- ' + bloques.join('\n- ') +
      '\n\nFiche : ' + SpreadsheetApp.getActiveSpreadsheet().getUrl()
  );
}

/* ========================= Déclencheurs ========================= */

function installerDeclencheurs() {
  ScriptApp.getProjectTriggers()
    .filter((t) => t.getHandlerFunction() === 'majSuivi')
    .forEach((t) => ScriptApp.deleteTrigger(t));

  CONFIG.HEURES.forEach(({ h, m }) => {
    ScriptApp.newTrigger('majSuivi')
      .timeBased()
      .atHour(h)
      .nearMinute(m)
      .everyDays(1)
      .inTimezone(CONFIG.FUSEAU)
      .create();
  });
}
