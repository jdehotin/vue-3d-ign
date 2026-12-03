"""Zones humides WFS BCAE (vue3d/zones_humides.py) : sans réseau."""
import unittest.mock as mock

import pytest

from vue3d import zones_humides as zh


EMPRISE = (5.19, 43.90, 5.22, 43.92)


def _reponse(data, status=200):
    r = mock.MagicMock()
    r.status_code = status
    r.json.return_value = data
    r.raise_for_status = mock.MagicMock()
    return r


def _fc(*features):
    return {"type": "FeatureCollection", "totalFeatures": len(features), "features": list(features)}


def _feature(type_zone, coords):
    return {
        "type": "Feature",
        "properties": {"type_zone": type_zone},
        "geometry": {"type": "Polygon", "coordinates": [coords]},
    }


ZONE_DANS_EMPRISE = _feature(
    "zone humide effective",
    [[5.19, 43.90], [5.22, 43.90], [5.22, 43.92], [5.19, 43.92], [5.19, 43.90]],
)
ZONE_HORS_EMPRISE = _feature(
    "tourbière",
    [[8.0, 48.0], [8.1, 48.0], [8.1, 48.1], [8.0, 48.1], [8.0, 48.0]],
)


@mock.patch("vue3d.zones_humides.get_avec_reprise")
@mock.patch("vue3d.zones_humides.place")
def test_fetch_zones_humides_absent(mock_place, mock_get):
    """totalFeatures=0 → FeatureCollection vide, pas de deuxième requête."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_get.return_value = _reponse({"totalFeatures": 0, "features": []})

    res = zh.fetch_zones_humides(*EMPRISE)
    assert res == {"type": "FeatureCollection", "features": []}
    assert mock_get.call_count == 1  # sondage seulement


@mock.patch("vue3d.zones_humides.get_avec_reprise")
@mock.patch("vue3d.zones_humides.place")
def test_fetch_zones_humides_present(mock_place, mock_get):
    """Des zones → sondage puis lecture complète."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    sonde = {"totalFeatures": 1, "features": []}
    donnees = _fc(ZONE_DANS_EMPRISE)
    mock_get.side_effect = [_reponse(sonde), _reponse(donnees)]

    res = zh.fetch_zones_humides(*EMPRISE)
    assert len(res["features"]) == 1
    assert mock_get.call_count == 2


@mock.patch("vue3d.zones_humides.get_avec_reprise")
@mock.patch("vue3d.zones_humides.place")
def test_fetch_zones_humides_400(mock_place, mock_get):
    """400 → None (couche absente du service)."""
    mock_place.return_value.__enter__ = lambda s: s
    mock_place.return_value.__exit__ = mock.MagicMock(return_value=False)
    mock_get.return_value = _reponse({}, status=400)

    res = zh.fetch_zones_humides(*EMPRISE)
    assert res is None


def test_zones_humides_pour_emprise_decoupe():
    brut = _fc(ZONE_DANS_EMPRISE, ZONE_HORS_EMPRISE)
    # Emprise plus petite : seule la zone continentale se croise
    couche = zh.zones_humides_pour_emprise(5.195, 43.905, 5.215, 43.915, brut)
    assert couche is not None
    assert len(couche["zones"]) == 1
    assert couche["zones"][0]["type_zone"] == "zone humide effective"
    assert couche["version"] == zh.ZONES_HUMIDES_VERSION


def test_zones_humides_pour_emprise_hors():
    brut = _fc(ZONE_HORS_EMPRISE)
    couche = zh.zones_humides_pour_emprise(*EMPRISE, brut)
    assert couche is None


def test_zones_humides_pour_emprise_vide():
    couche = zh.zones_humides_pour_emprise(*EMPRISE, {"type": "FeatureCollection", "features": []})
    assert couche is None


def test_zones_humides_pour_emprise_brut_none():
    couche = zh.zones_humides_pour_emprise(*EMPRISE, None)
    assert couche is None
