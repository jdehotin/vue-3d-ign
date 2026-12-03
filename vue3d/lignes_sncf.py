"""Lignes ferroviaires du RFN (Réseau Ferré National), lues sur l'open data SNCF.

Dataset : formes-des-lignes-du-rfn (SNCF Open Data, ODS v2.1)

Chaque tronçon porte son code_ligne (ex. « 475000 ») et son statut (libelle :
« Exploitée », « Neutralisée »…). Les tronçons d'une même ligne sont
identifiés par rg_troncon.

**Pas de comptage préalable.** L'API ODS ne supporte pas d'équivalent à
totalFeatures : on pagine directement (100 par page, max OBJETS_MAX).

**Rayon de recherche.** L'API filtre sur le centroïde du tronçon (geo_point_2d),
pas sur la géométrie complète. Le rayon inclut la demi-diagonale de l'emprise
plus RAYON_MARGE_M pour attraper les tronçons longs dont le centroïde déborde.
Chaque tronçon est ensuite découpé à l'emprise exacte par shapely.
"""

import datetime
import logging
import math
import time

import requests
import shapely
from shapely.geometry import box, mapping, shape

journal = logging.getLogger(__name__)

# Format de la couche. L'incrémenter ne refait que ces couches, pas les scènes.
LIGNES_SNCF_VERSION = 1

API_URL = ("https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets"
           "/formes-des-lignes-du-rfn/records")
# Les tronçons font typiquement 2–10 km ; un tronçon de 15 km a son centroïde
# à 7,5 km au plus du bord de l'emprise. 10 km de marge couvre ces cas.
RAYON_MARGE_M = 10_000
# Plafond par scène : peu de tronçons par zone rurale, plus en agglomération ;
# sur 15 km autour de Paris centre on en a ~50, 2 000 est très large.
OBJETS_MAX = 2000
DECIMALES = 7
# Retries sur l'API SNCF (pannes passagères).
ESSAIS = 3
ATTENTE_S = 3


def _rayon_m(west, south, east, north):
    """Rayon de recherche en mètres autour du centre de la bbox."""
    lat = (south + north) / 2
    dx = (east - west) * 111_320 * math.cos(math.radians(lat))
    dy = (north - south) * 110_540
    return math.hypot(dx, dy) / 2 + RAYON_MARGE_M


def _get(url, params, timeout=30):
    """GET avec retries sur l'API SNCF."""
    dernier = None
    for essai in range(ESSAIS):
        if essai:
            time.sleep(ATTENTE_S)
        try:
            r = requests.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r
        except requests.RequestException as exc:
            dernier = exc
    raise dernier


def fetch_lignes_sncf(west, south, east, north):
    """Tronçons de lignes ferroviaires dans le rayon autour de l'emprise.

    Returns:
        list[dict] brut de l'API ODS, champs : code_ligne, libelle, geo_shape… ;
        liste vide si aucun tronçon.

    Raises:
        requests.RequestException si le service ne répond pas.
    """
    lat = (south + north) / 2
    lon = (west + east) / 2
    rayon = int(_rayon_m(west, south, east, north))
    troncons = []
    offset = 0
    total = None
    while True:
        r = _get(API_URL, params={
            "where": f"distance(geo_point_2d, geom'POINT({lon} {lat})', {rayon}m)",
            "limit": 100,
            "offset": offset,
        })
        data = r.json()
        lot = data.get("results") or []
        if total is None:
            total = data.get("total_count", 0)
        troncons.extend(lot)
        if not lot or len(troncons) >= total or len(troncons) >= OBJETS_MAX:
            break
        offset += 100
    if len(troncons) > OBJETS_MAX:
        journal.warning("Lignes SNCF : %d tronçons, plafonné à %d", len(troncons), OBJETS_MAX)
        troncons = troncons[:OBJETS_MAX]
    return troncons


def _arrondir(geom):
    def coords(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], DECIMALES), round(c[1], DECIMALES)]
        return [coords(x) for x in c]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": coords(g["coordinates"])}


def _couper(geom_brut, cadre):
    """Coupe la géométrie à l'emprise ; retourne None si aucune partie n'intersecte."""
    try:
        geom = shapely.force_2d(shape(geom_brut)).intersection(cadre)
    except Exception:
        return None
    morceaux = [g for g in getattr(geom, "geoms", [geom])
                if g.geom_type == "LineString" and not g.is_empty]
    if not morceaux:
        return None
    result = morceaux[0] if len(morceaux) == 1 else shapely.MultiLineString(morceaux)
    return _arrondir(result)


def lignes_sncf_pour_emprise(west, south, east, north, brut, polygone=None):
    """Tronçons ferroviaires de l'emprise, découpés dessus, prêts pour la vue.

    Args:
        brut: list[dict] de fetch_lignes_sncf.
        polygone: contour optionnel (Polygone) pour la découpe.

    Returns:
        dict(version, lu_le, lignes) ; None si aucun tronçon dans l'emprise.
        - lignes : [{code_ligne, libelle, geometrie: GeoJSON}]
    """
    cadre = box(west, south, east, north) if polygone is None else polygone.forme()
    lignes = []
    for rec in (brut or []):
        gs = rec.get("geo_shape")
        if not isinstance(gs, dict):
            continue
        geom_brut = gs.get("geometry")
        if not geom_brut:
            continue
        geometrie = _couper(geom_brut, cadre)
        if not geometrie:
            continue
        lignes.append({
            "code_ligne": rec.get("code_ligne"),
            "libelle": rec.get("libelle"),
            "geometrie": geometrie,
        })
    if not lignes:
        return None
    journal.info("Lignes SNCF : %d tronçon(s)", len(lignes))
    return {"version": LIGNES_SNCF_VERSION, "lu_le": datetime.date.today().isoformat(),
            "lignes": lignes}
