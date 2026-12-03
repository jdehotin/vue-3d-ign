"""Parcelles cadastrales, lues sur le WFS Parcellaire Express de la Géoplateforme IGN.

Couche CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle — une parcelle par feature :
  - `idu`      : identifiant unique (code_commune + prefixe + section + numero)
  - `section`  : lettre(s) de section (ex. « A », « ZB »)
  - `numero`   : numéro de parcelle sur 4 chiffres
  - `contenance` : superficie cadastrale en m²

**Comptage avant lecture.** Le sondage COUNT=1 rend totalFeatures : 0 et
l'absence est un fait, sinon on lit jusqu'à OBJETS_MAX objets.

**Les parcelles débordent de l'emprise.** Les parcelles en bordure sont
découpées à l'emprise avant d'être transmises.
"""

import datetime
import logging

import shapely
from shapely.geometry import box, mapping, shape

from .geopf import get_avec_reprise, place

journal = logging.getLogger(__name__)

# Format de la couche. L'incrémenter ne refait que ces couches, pas les scènes.
CADASTRE_VERSION = 1

WFS_URL = "https://data.geopf.fr/wfs"
TYPENAMES = "CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle"
# En centre urbain dense, quelques centaines de parcelles par km² ;
# sur une emprise de 1 km², un plafond de 2 000 est suffisant.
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


def fetch_cadastre(west, south, east, north):
    """Parcelles cadastrales sur l'emprise, depuis la Géoplateforme IGN.

    Returns:
        dict GeoJSON FeatureCollection (peut être vide) ; None si la couche
        n'est pas connue du service.

    Raises:
        requests.RequestException si le service ne répond pas.
    """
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
        journal.warning("Cadastre : %d parcelles sur l'emprise, plafonné à %d", total, OBJETS_MAX)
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


def cadastre_pour_emprise(west, south, east, north, brut, polygone=None):
    """Parcelles cadastrales de l'emprise, découpées dessus, prêtes pour la vue.

    Args:
        brut: GeoJSON FeatureCollection dict (de fetch_cadastre).
        polygone: contour optionnel (Polygone) pour la découpe.

    Returns:
        dict(version, lu_le, parcelles) ; None si l'emprise n'a pas de parcelles.
        - parcelles : [{idu, section, numero, contenance, geometrie: GeoJSON}]
    """
    cadre = box(west, south, east, north) if polygone is None else polygone.forme()
    parcelles = []
    for f in (brut or {}).get("features", []):
        geometrie = _decouper(f, cadre)
        if not geometrie:
            continue
        p = f.get("properties") or {}
        parcelles.append({
            "idu": p.get("idu"),
            "section": p.get("section"),
            "numero": p.get("numero"),
            "contenance": p.get("contenance"),
            "geometrie": geometrie,
        })
    if not parcelles:
        return None
    journal.info("Cadastre : %d parcelle(s)", len(parcelles))
    return {"version": CADASTRE_VERSION, "lu_le": datetime.date.today().isoformat(),
            "parcelles": parcelles}
