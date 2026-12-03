"""Lignes ferroviaires SNCF Open Data (vue3d/lignes_sncf.py) : sans réseau."""
import unittest.mock as mock

import requests

from vue3d import lignes_sncf as ls


EMPRISE = (5.19, 43.90, 5.22, 43.92)


def _reponse(results, total=None, status=200):
    r = mock.MagicMock()
    r.status_code = status
    r.json.return_value = {"total_count": total if total is not None else len(results),
                           "results": results}
    r.raise_for_status = mock.MagicMock(
        side_effect=(requests.HTTPError(f"HTTP {status}") if status >= 400 else None))
    return r


def _troncon(code, libelle, coords):
    return {
        "code_ligne": code,
        "libelle": libelle,
        "geo_shape": {"type": "Feature", "geometry": {"type": "LineString", "coordinates": coords}},
        "geo_point_2d": {"lon": coords[0][0], "lat": coords[0][1]},
    }


TRONCON_DANS = _troncon("123000", "Exploitée",
    [[5.19, 43.90], [5.20, 43.91], [5.22, 43.92]])
TRONCON_HORS = _troncon("456000", "Neutralisée",
    [[2.30, 48.80], [2.40, 48.90]])


@mock.patch("vue3d.lignes_sncf.requests.get")
def test_fetch_lignes_sncf_absent(mock_get):
    """Aucun tronçon → liste vide."""
    mock_get.return_value = _reponse([], total=0)
    res = ls.fetch_lignes_sncf(*EMPRISE)
    assert res == []
    assert mock_get.call_count == 1


@mock.patch("vue3d.lignes_sncf.requests.get")
def test_fetch_lignes_sncf_present(mock_get):
    """Des tronçons → une seule requête (total_count ≤ 100)."""
    mock_get.return_value = _reponse([TRONCON_DANS], total=1)
    res = ls.fetch_lignes_sncf(*EMPRISE)
    assert len(res) == 1
    assert res[0]["code_ligne"] == "123000"
    assert mock_get.call_count == 1


@mock.patch("vue3d.lignes_sncf.requests.get")
def test_fetch_lignes_sncf_pagination(mock_get):
    """101 tronçons → deux requêtes (pagination offset=100)."""
    lot1 = [_troncon(str(i), "Exploitée", [[5.20, 43.91], [5.21, 43.92]]) for i in range(100)]
    lot2 = [_troncon("999", "Exploitée", [[5.20, 43.91], [5.21, 43.92]])]
    mock_get.side_effect = [_reponse(lot1, total=101), _reponse(lot2, total=101)]
    res = ls.fetch_lignes_sncf(*EMPRISE)
    assert len(res) == 101
    assert mock_get.call_count == 2


@mock.patch("vue3d.lignes_sncf.time.sleep")
@mock.patch("vue3d.lignes_sncf.requests.get")
def test_fetch_lignes_sncf_erreur(mock_get, mock_sleep):
    """Erreur HTTP → exception RequestException après ESSAIS essais."""
    mock_get.return_value = _reponse([], status=500)
    try:
        ls.fetch_lignes_sncf(*EMPRISE)
        assert False, "doit lever"
    except requests.RequestException:
        pass
    assert mock_get.call_count == ls.ESSAIS


def test_lignes_sncf_pour_emprise_decoupe():
    res = ls.lignes_sncf_pour_emprise(*EMPRISE, [TRONCON_DANS, TRONCON_HORS])
    assert res is not None
    assert len(res["lignes"]) == 1
    assert res["lignes"][0]["code_ligne"] == "123000"
    assert res["version"] == ls.LIGNES_SNCF_VERSION


def test_lignes_sncf_pour_emprise_hors():
    assert ls.lignes_sncf_pour_emprise(*EMPRISE, [TRONCON_HORS]) is None


def test_lignes_sncf_pour_emprise_vide():
    assert ls.lignes_sncf_pour_emprise(*EMPRISE, []) is None


def test_lignes_sncf_pour_emprise_brut_none():
    assert ls.lignes_sncf_pour_emprise(*EMPRISE, None) is None


def test_rayon_m_minimum():
    """Un point donne un rayon ≥ RAYON_MARGE_M."""
    r = ls._rayon_m(5.20, 43.91, 5.20, 43.91)
    assert r >= ls.RAYON_MARGE_M
