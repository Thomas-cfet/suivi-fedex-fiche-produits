"""
Fausse API FedEx (serveur local) pour la démo.

Elle reproduit les deux appels utilisés par le vrai script :
  POST /oauth/token                   -> jeton d'accès (client_credentials)
  POST /track/v1/trackingnumbers      -> statut de 1 à 30 numéros de suivi
avec la même forme de réponse JSON que l'API FedEx Track.
Aucune donnée réelle, aucune connexion à FedEx.
"""
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from scenarios import SCENARIOS

CLIENT_ID_DEMO = "demo-client-id"
CLIENT_SECRET_DEMO = "demo-client-secret"
JETON_DEMO = "demo-access-token"


def _resultat(numero, etat):
    """Construit un trackResult au format FedEx."""
    if etat is None:
        return {
            "trackingNumberInfo": {"trackingNumber": numero, "carrierCode": ""},
            "error": {
                "code": "TRACKING.TRACKINGNUMBER.NOTFOUND",
                "message": "Tracking number cannot be found. Please correct the tracking number and try again.",
            },
        }
    lieu = {"city": etat["city"], "countryCode": etat["country"]}
    detail = {
        "code": etat["code"],
        "derivedCode": etat["code"],
        "statusByLocale": etat["desc"],
        "description": etat["desc"],
        "scanLocation": lieu,
    }
    if etat["reason"]:
        detail["ancillaryDetails"] = [{"reason": etat["code"], "reasonDescription": etat["reason"]}]
    scan = {
        "date": etat["date"],
        "eventType": etat["code"],
        "eventDescription": etat["event"],
        "exceptionCode": etat["code"] if etat["exc"] else "",
        "exceptionDescription": etat["exc"],
        "scanLocation": lieu,
        "derivedStatusCode": etat["code"],
        "derivedStatus": etat["desc"],
    }
    dates = [{"type": "ACTUAL_DELIVERY", "dateTime": etat["date"]}] if etat["code"] == "DL" else []
    return {
        "trackingNumberInfo": {"trackingNumber": numero, "carrierCode": "FDXE"},
        "latestStatusDetail": detail,
        "dateAndTimes": dates,
        "scanEvents": [scan],
    }


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silence
        pass

    def _repondre(self, code, corps):
        data = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        longueur = int(self.headers.get("Content-Length", 0))
        brut = self.rfile.read(longueur).decode()

        if self.path == "/oauth/token":
            f = {k: v[0] for k, v in parse_qs(brut).items()}
            if (f.get("grant_type") != "client_credentials" or f.get("client_id") != CLIENT_ID_DEMO
                    or f.get("client_secret") != CLIENT_SECRET_DEMO):
                return self._repondre(401, {"errors": [{"code": "NOT.AUTHORIZED.ERROR",
                                                        "message": "The given client credentials were not valid."}]})
            return self._repondre(200, {"access_token": JETON_DEMO, "token_type": "bearer",
                                        "expires_in": 3599, "scope": "CXS"})

        if self.path == "/track/v1/trackingnumbers":
            if self.headers.get("Authorization") != "Bearer " + JETON_DEMO:
                return self._repondre(401, {"errors": [{"code": "NOT.AUTHORIZED.ERROR", "message": "Unauthorized"}]})
            corps = json.loads(brut or "{}")
            infos = corps.get("trackingInfo", [])
            if not 1 <= len(infos) <= 30:
                return self._repondre(400, {"errors": [{"code": "TRACKING.TRACKINGNUMBER.LIMIT",
                                                        "message": "Between 1 and 30 tracking numbers per request."}]})
            moment = self.server.moment
            resultats = []
            for info in infos:
                num = info["trackingNumberInfo"]["trackingNumber"]
                etat = SCENARIOS.get(num, {}).get(moment)
                resultats.append({"trackingNumber": num, "trackResults": [_resultat(num, etat)]})
            return self._repondre(200, {"transactionId": str(uuid.uuid4()),
                                        "output": {"completeTrackResults": resultats}})

        self._repondre(404, {"errors": [{"code": "NOT.FOUND", "message": self.path}]})


def demarrer():
    """Lance le faux FedEx sur un port libre. Renvoie (serveur, url_de_base)."""
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    serveur.moment = "matin"
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return serveur, "http://127.0.0.1:%d" % serveur.server_address[1]
