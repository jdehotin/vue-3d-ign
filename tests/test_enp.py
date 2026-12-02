"""ENP (vue3d/enp.py) : lectures et assemblages, sans réseau."""
import types

import pytest
import requests

from vue3d import enp as e

EMPRISE = (5.19, 43.90, 5.22, 43.92)   # autour de Gordes


def carre(lon, lat, d):
    return {"type": "Polygon",
            "coordinates": [[[lon - d, lat - d], [lon + d, lat - d],
                              [lon + d, lat + d], [lon - d, lat + d],
                              [lon - d, lat - d]]]}


class Reponse:
    def __init__(self, code=200, texte="", corps=None):
        self.status_code, self.text = code, texte
        self.content = texte.encode()
        self._corps = corps

    def json(self):
        if self._corps is None:
            raise ValueError("pas de JSON")
        return self._corps


@pytest.fixture
def service(monkeypatch):
    """Un WFS INPN simulé : comptage, puis les objets."""
    appels = []
    etat = types.SimpleNamespace(compte=1, objets=None, code=200)

    def get(url, params=None, timeout=None, headers=None):
        appels.append(dict(params))
        if params.get("resultType") == "hits":
            return Reponse(etat.code,
                           f'<wfs:FeatureCollection numberMatched="{etat.compte}" '
                           'numberReturned="0"/>')
        objets = etat.objets if etat.objets is not None else etat.compte
        return Reponse(200, "{}", {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"NomEN": f"Zone {i}"},
             "geometry": carre(5.20, 43.91, 0.005)}
            for i in range(objets)
        ]})

    monkeypatch.setattr(e.requests, "get", get)
    monkeypatch.setattr(e, "ATTENTE_S", 0)
    etat.appels = appels
    return etat


def test_couche_vide_est_un_fait_sans_seconde_requete(service):
    service.compte = 0
    result = e.lire_wfs_inpn("ENP:PN", *EMPRISE)
    assert result == {"type": "FeatureCollection", "features": []}
    assert len(service.appels) == 1


def test_couche_inconnue_renvoie_none(monkeypatch):
    def get(url, params=None, timeout=None, headers=None):
        return Reponse(400, "Unknown typename: ENP:INCONNU")

    monkeypatch.setattr(e.requests, "get", get)
    result = e.lire_wfs_inpn("ENP:INCONNU", *EMPRISE)
    assert result is None


def test_la_lecture_demande_un_objet_de_plus(service):
    result = e.lire_wfs_inpn("ENP:PN", *EMPRISE)
    assert len(result["features"]) == 1
    lecture = service.appels[-1]
    assert lecture["count"] == 2
    # 43.90 et 43.9 sont le même flottant, Python peut afficher l'un ou l'autre.
    assert lecture["bbox"].startswith("43.9") and ",5.19," in lecture["bbox"]


def test_lecture_incomplete_est_un_incident(service):
    service.objets = 0
    with pytest.raises(requests.RequestException, match="0 objets rendus sur 1"):
        e.lire_wfs_inpn("ENP:PN", *EMPRISE)


def test_comptage_illisible_est_un_incident(service):
    # Un 503 (5xx) est retenté par _get puis lève "INPN injoignable".
    service.code = 503
    with pytest.raises(requests.RequestException, match="INPN injoignable"):
        e.lire_wfs_inpn("ENP:PN", *EMPRISE)


def test_zones_enp_sont_decoupees_sur_l_emprise():
    brut = {
        "PN": {"features": [
            {"properties": {"NomEN": "Parc des Calanques"},
             "geometry": carre(5.20, 43.91, 0.05)}
        ]},
        "PNR": {"features": []},
        "ZSC": None,
    }
    # Compléter brut avec toutes les couches attendues.
    for code, _, _ in e.TYPES_ENP:
        brut.setdefault(code, {"features": []})
    couche = e.enp_pour_emprise(*EMPRISE, brut)
    assert couche is not None
    [zone] = couche["zones"]
    assert zone["type_code"] == "PN"
    assert zone["nom"] == "Parc des Calanques"
    lons = [x for x, _ in zone["geometrie"]["coordinates"][0][0]]
    assert min(lons) == pytest.approx(EMPRISE[0])
    assert max(lons) == pytest.approx(EMPRISE[2])
    assert couche["version"] == e.ENP_VERSION and couche["lu_le"]


def test_hors_de_tout_enp_vaut_none():
    brut = {code: {"features": []} for code, _, _ in e.TYPES_ENP}
    brut["PN"] = {"features": [
        {"properties": {}, "geometry": carre(8.0, 48.0, 0.001)}
    ]}
    assert e.enp_pour_emprise(*EMPRISE, brut) is None
    assert e.enp_pour_emprise(*EMPRISE, {}) is None
