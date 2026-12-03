"""Zones humides et tourbières, lues sur le WFS BCAE de la Géoplateforme IGN.

Couche TOURBIERES_ZONES-HUMIDES.BCAE — deux types d'objets :
  - « zone humide effective » (surfaces déclarées en zone humide BCAE)
  - « tourbière »

**Comptage avant lecture.** Le sondage COUNT=1 rend totalFeatures : 0 et
l'absence est un fait, sinon on lit jusqu'à OBJETS_MAX objets.

**Les surfaces débordent de l'emprise.** Une grande tourbière peut couvrir
plusieurs km² ; chaque géométrie est découpée à l'emprise avant d'être
transmise.
"""

import datetime
import logging

import shapely
from shapely.geometry import box, mapping, shape

from .geopf import get_avec_reprise, place

journal = logging.getLogger(__name__)

# Format de la couche. L'incrémenter ne refait que ces couches, pas les scènes.
ZONES_HUMIDES_VERSION = 1

WFS_URL = "https://data.geopf.fr/wfs"
TYPENAMES = "TOURBIERES_ZONES-HUMIDES.BCAE:bcae"
# Plafond par scène : la Camargue en a ~5 000 sur 40×50 km ;
# sur une emprise de quelques km², on reste bien en deçà.
OBJETS_MAX = 2000
DECIMALES = 7


def _url(west, south, east, north, count=None):
    u = (f"{WFS_URL}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature"
         f"&TYPENAMES={TYPENAMES}"
         f"&OUTPUTFORMAT=application/json&SRSNAME=EPSG:4326"
         f"&BBOX={west},{south},{east},{north},EPSG:4326")
    if count is not None:
        u += f"&COUNT={count}"
    return u


def fetch_zones_humides(west, south, east, north):
    """Zones humides et tourbières sur l'emprise, depuis la Géoplateforme IGN.

    Returns:
        dict GeoJSON FeatureCollection (peut être vide) ; None si la couche
        n'est pas connue du service (ne devrait pas arriver).

    Raises:
        requests.RequestException si le service ne répond pas.
    """
    # Sondage COUNT=1 : totalFeatures donne le compte sans tout télécharger.
    with place():
        reponse = get_avec_reprise(_url(west, south, east, north, count=1), timeout=60)
    if reponse.status_code == 400:
        return None
    reponse.raise_for_status()
    sonde = reponse.json()
    total = sonde.get("totalFeatures") or sonde.get("numberMatched") or 0
    if total == 0:
        return {"type": "FeatureCollection", "features": []}
    n = min(total, OBJETS_MAX)
    if total > OBJETS_MAX:
        journal.warning("Zones humides : %d objets sur l'emprise, plafonné à %d", total, OBJETS_MAX)
    with place():
        reponse = get_avec_reprise(_url(west, south, east, north, count=n + 1), timeout=60)
    reponse.raise_for_status()
    return reponse.json()


def _arrondir(geom):
    def coords(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], DECIMALES), round(c[1], DECIMALES)]
        return [coords(x) for x in c]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": coords(g["coordinates"])}


def _decouper(feature, cadre):
    if not feature.get("geometry"):
        return None
    try:
        geom = shapely.force_2d(shape(feature["geometry"])).buffer(0).intersection(cadre)
    except Exception:
        return None
    morceaux = [g for g in getattr(geom, "geoms", [geom])
                if g.geom_type == "Polygon" and g.area > 0]
    return _arrondir(shapely.MultiPolygon(morceaux)) if morceaux else None


def zones_humides_pour_emprise(west, south, east, north, brut, polygone=None):
    """Zones humides de l'emprise, découpées dessus, prêtes pour la vue.

    Args:
        brut: GeoJSON FeatureCollection dict (de fetch_zones_humides).
        polygone: contour optionnel (Polygone) pour la découpe.

    Returns:
        dict(version, lu_le, zones) ; None si l'emprise est hors de toute zone.
        - zones : [{type_zone, geometrie: GeoJSON}]
    """
    cadre = box(west, south, east, north) if polygone is None else polygone.forme()
    zones = []
    for f in (brut or {}).get("features", []):
        geometrie = _decouper(f, cadre)
        if not geometrie:
            continue
        p = f.get("properties") or {}
        zones.append({"type_zone": p.get("type_zone"), "geometrie": geometrie})
    if not zones:
        return None
    journal.info("Zones humides : %d zone(s)", len(zones))
    return {"version": ZONES_HUMIDES_VERSION, "lu_le": datetime.date.today().isoformat(),
            "zones": zones}
