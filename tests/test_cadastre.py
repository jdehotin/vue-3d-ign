"""Cadastre WFS Parcellaire Express (vue3d/cadastre.py) : sans réseau."""
import unittest.mock as mock

from vue3d import cadastre as c


EMPRISE = (5.19, 43.90, 5.22, 43.92)


def _reponse(data, status=200):
    r = mock.MagicMock()
    r.status_code = status
    r.json.return_value = data
    r.raise_for_status = mock.MagicMock()
    return r


def _fc(*features):
    return {"type": "FeatureCollection", "totalFeatures": len(features), "features": list(features)}


def _parcelle(idu, section, numero, contenance, coords):
    return {
        "type": "Feature",
        "properties": {"idu": idu, "section": section, "numero": numero,
                       "contenance": contenance},
        "geometry": {"type": "Polygon", "coordinates": [coords]},
    }


PARCELLE_DANS = _parcelle(
    "13001000A0001", "A", "0001", 1234,
    [[5.19, 43.90], [5.22, 43.90], [5.22, 43.92], [5.19, 43.92], [5.19, 43.90]],
)
PARCELLE_HORS = _parcelle(
    "75056000B0042", "B", "0042", 500,
    [[2.3, 48.8], [2.4, 48.8], [2.4, 48.9], [2.3, 48.9], [2.3, 48.8]],
)


@mock.patch("vue3d.cadastre.get_avec_reprise")
@mock.patch("vue3d.cadastre.place")
def test_fetch_cadastre_absent(mock_place, mock_get):
    """totalFeatures=0 → FeatureCollection vide, pas de deuxième requête."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_get.return_value = _reponse({"totalFeatures": 0, "features": []})

    res = c.fetch_cadastre(*EMPRISE)
    assert res == {"type": "FeatureCollection", "features": []}
    assert mock_get.call_count == 1


@mock.patch("vue3d.cadastre.get_avec_reprise")
@mock.patch("vue3d.cadastre.place")
def test_fetch_cadastre_present(mock_place, mock_get):
    """Des parcelles → sondage puis lecture complète."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    sonde = {"totalFeatures": 1, "features": []}
    donnees = _fc(PARCELLE_DANS)
    mock_get.side_effect = [_reponse(sonde), _reponse(donnees)]

    res = c.fetch_cadastre(*EMPRISE)
    assert len(res["features"]) == 1
    assert mock_get.call_count == 2


@mock.patch("vue3d.cadastre.get_avec_reprise")
@mock.patch("vue3d.cadastre.place")
def test_fetch_cadastre_400(mock_place, mock_get):
    """400 → None."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_get.return_value = _reponse({}, status=400)

    assert c.fetch_cadastre(*EMPRISE) is None


def test_cadastre_pour_emprise_decoupe():
    brut = _fc(PARCELLE_DANS, PARCELLE_HORS)
    couche = c.cadastre_pour_emprise(5.195, 43.905, 5.215, 43.915, brut)
    assert couche is not None
    assert len(couche["parcelles"]) == 1
    p = couche["parcelles"][0]
    assert p["section"] == "A"
    assert p["numero"] == "0001"
    assert p["idu"] == "13001000A0001"
    assert couche["version"] == c.CADASTRE_VERSION


def test_cadastre_pour_emprise_hors():
    brut = _fc(PARCELLE_HORS)
    assert c.cadastre_pour_emprise(*EMPRISE, brut) is None


def test_cadastre_pour_emprise_vide():
    assert c.cadastre_pour_emprise(*EMPRISE, {"type": "FeatureCollection", "features": []}) is None


def test_cadastre_pour_emprise_brut_none():
    assert c.cadastre_pour_emprise(*EMPRISE, None) is None
