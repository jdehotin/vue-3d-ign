"""Zones humides BDZH (vue3d/zones_humides.py) : préparation et lecture, sans réseau."""
import json
import os

import pytest

from vue3d import zones_humides as zh


def collection_factice():
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"milieu": "Continental", "nature": "Prairie humide"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [[5.19, 43.90], [5.22, 43.90], [5.22, 43.92],
                         [5.19, 43.92], [5.19, 43.90]]
                    ],
                },
            },
            {
                "type": "Feature",
                "properties": {"milieu": "Marin", "nature": "Vasière"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [[8.0, 48.0], [8.1, 48.0], [8.1, 48.1],
                         [8.0, 48.1], [8.0, 48.0]]
                    ],
                },
            },
        ],
    }


def test_preparer_cree_la_base(tmp_path):
    sortie = str(tmp_path / "bdzh.sqlite")
    n = zh.preparer(collection_factice(), sortie)
    assert n == 2
    assert os.path.exists(sortie)


def test_lecteur_renvoie_none_sans_base(tmp_path):
    assert zh.lecteur(str(tmp_path / "inexistant.sqlite")) is None


def test_lecteur_renvoie_none_sans_chemin(monkeypatch):
    monkeypatch.delenv("VUE3D_BDZH", raising=False)
    assert zh.lecteur() is None


def test_lecture_dans_l_emprise(tmp_path):
    sortie = str(tmp_path / "bdzh.sqlite")
    zh.preparer(collection_factice(), sortie)
    lire = zh.Lecteur(sortie)
    # Emprise autour de Gordes, qui contient la zone Continental
    resultats = lire(5.19, 43.90, 5.22, 43.92)
    assert len(resultats) == 1
    assert resultats[0]["milieu"] == "Continental"
    assert resultats[0]["nature"] == "Prairie humide"
    assert resultats[0]["geom"]["type"] == "Polygon"


def test_lecture_hors_emprise(tmp_path):
    sortie = str(tmp_path / "bdzh.sqlite")
    zh.preparer(collection_factice(), sortie)
    lire = zh.Lecteur(sortie)
    resultats = lire(1.0, 44.0, 2.0, 45.0)
    assert resultats == []


def test_zones_humides_pour_emprise_decoupe(tmp_path):
    sortie = str(tmp_path / "bdzh.sqlite")
    zh.preparer(collection_factice(), sortie)
    lire = zh.Lecteur(sortie)
    brut = lire(5.19, 43.90, 5.22, 43.92)
    couche = zh.zones_humides_pour_emprise(5.195, 43.905, 5.215, 43.915, brut)
    assert len(couche["zones"]) == 1
    assert couche["zones"][0]["milieu"] == "Continental"
    assert couche["version"] == zh.ZONES_HUMIDES_VERSION


def test_zones_humides_pour_emprise_vide():
    couche = zh.zones_humides_pour_emprise(1.0, 44.0, 2.0, 45.0, [])
    assert couche["zones"] == []
