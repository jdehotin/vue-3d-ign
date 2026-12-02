"""Espaces naturels protégés (ENP), lus sur le WFS de l'INPN/MNHN.

Une couche à part, que la page demande une fois la scène affichée. Réserves
naturelles, parcs nationaux et régionaux, Natura 2000, arrêtés de protection
de biotope et ZNIEFF.

**Comptage avant lecture.** Chaque couche est d'abord comptée
(resultType=hits) : 0 et l'absence est un fait ; sinon la lecture doit rendre
exactement ce nombre d'objets, ou c'est un incident.

**Les surfaces débordent de l'emprise.** Un parc naturel régional couvre
souvent plusieurs centaines de km² ; chaque géométrie est découpée à l'emprise
avant d'être transmise.

**Les noms de couche WFS** sont ceux du service INPN au 2026-12-02 et doivent
être vérifiés en cas de mise à jour avec :
  GET https://ws.carmencarto.fr/WFS/119/ENP_metropole
      ?SERVICE=WFS&REQUEST=GetCapabilities&VERSION=2.0.0
"""

import concurrent.futures
import datetime
import logging
import re
import time

import requests
import shapely
from shapely.geometry import box, mapping, shape

journal = logging.getLogger(__name__)

# Format de la couche. L'incrémenter ne refait que ces couches, pas les scènes.
ENP_VERSION = 1

WFS_URL = "https://ws.carmencarto.fr/WFS/119/ENP_metropole"

# Couches ENP à lire, et leur catégorie. Par ordre de priorité d'affichage.
# Les noms exacts dépendent de la version du service ; un GetCapabilities les
# confirme. Une couche absente du service renvoie 0 objets et est ignorée.
TYPES_ENP = [
    ("PN",      "ENP:PN",      "Parc national"),
    ("PNM",     "ENP:PNM",     "Parc national marin"),
    ("PNR",     "ENP:PNR",     "Parc naturel régional"),
    ("RNN",     "ENP:RNN",     "Réserve naturelle nationale"),
    ("RNR",     "ENP:RNR",     "Réserve naturelle régionale"),
    ("APB",     "ENP:APB",     "Protection de biotope"),
    ("ZSC",     "ENP:ZSC",     "Natura 2000 — ZSC/SIC"),
    ("ZPS",     "ENP:ZPS",     "Natura 2000 — ZPS"),
    ("ZNIEFF1", "ENP:ZNIEFF1", "ZNIEFF type 1"),
    ("ZNIEFF2", "ENP:ZNIEFF2", "ZNIEFF type 2"),
    ("RAMSAR",  "ENP:RAMSAR",  "Zone Ramsar"),
]

# Lectures simultanées : onze couches, dont la plupart vides — 4 suffit.
LECTURES_SIMULTANEES = 4
# Plafond : un massif de ZNIEFF peut contenir des centaines de sous-zones.
OBJETS_MAX = 1000
TIMEOUT_S = 60
ESSAIS = 3
ATTENTE_S = 2
DECIMALES = 7


class ENPIllisible(requests.RequestException):
    """L'INPN a répondu, mais pas ce qu'on attendait."""


def _get(url, params):
    """Un GET vers l'INPN, réessayé sur 5xx, 429 et coupure."""
    dernier = None
    for essai in range(ESSAIS):
        try:
            reponse = requests.get(url, params=params, timeout=TIMEOUT_S,
                                   headers={"User-Agent": "vue-3d-ign"})
            if reponse.status_code < 500 and reponse.status_code != 429:
                return reponse
            dernier = requests.RequestException(f"HTTP {reponse.status_code} sur {url}")
        except requests.RequestException as exc:
            dernier = exc
        if essai + 1 < ESSAIS:
            time.sleep(ATTENTE_S)
    raise requests.RequestException(f"INPN injoignable : {dernier}")


def _bbox(west, south, east, north):
    # WFS 2.0 en EPSG:4326 par son URN : l'ordre des axes est lat, lon.
    return f"{south},{west},{north},{east},urn:ogc:def:crs:EPSG::4326"


def lire_wfs_inpn(typename, west, south, east, north):
    """GeoJSON d'une couche ENP sur l'emprise, sans objet manquant.

    Returns:
        FeatureCollection dict, ou None si la couche est absente ou inconnue.

    Raises:
        requests.RequestException si le service ne répond pas ou rend un
        nombre d'objets différent du compte.
    """
    params = {
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": typename, "bbox": _bbox(west, south, east, north),
    }
    reponse = _get(WFS_URL, {**params, "resultType": "hits"})
    if reponse.status_code == 400:
        # Couche inconnue du service : on l'ignore silencieusement.
        return None
    trouve = re.search(r'numberMatched="(\d+)"', reponse.text)
    if reponse.status_code != 200 or not trouve:
        raise ENPIllisible(f"{typename} : comptage illisible (HTTP {reponse.status_code})")
    attendus = int(trouve.group(1))
    if attendus == 0:
        return {"type": "FeatureCollection", "features": []}
    if attendus > OBJETS_MAX:
        raise ENPIllisible(f"{typename} : {attendus} objets, plus que {OBJETS_MAX}")
    # count = N + 1 : même comportement que Géorisques (MapServer).
    reponse = _get(WFS_URL, {**params, "outputFormat": "geojson", "count": attendus + 1})
    try:
        geojson = reponse.json()
    except ValueError as exc:
        raise ENPIllisible(
            f"{typename} : réponse illisible ({len(reponse.content)} octets)") from exc
    rendus = len(geojson.get("features") or [])
    if reponse.status_code != 200 or rendus != attendus:
        raise ENPIllisible(f"{typename} : {rendus} objets rendus sur {attendus}")
    return geojson


def _arrondir(geom):
    """GeoJSON 2D arrondi au centimètre."""
    def coords(c):
        if isinstance(c[0], (int, float)):
            return [round(c[0], DECIMALES), round(c[1], DECIMALES)]
        return [coords(x) for x in c]
    g = mapping(geom)
    return {"type": g["type"], "coordinates": coords(g["coordinates"])}


def _decouper(feature, cadre):
    """La géométrie surfacique d'un objet, ramenée à l'emprise ; None sinon."""
    if not feature.get("geometry"):
        return None
    try:
        geom = shapely.force_2d(shape(feature["geometry"])).buffer(0).intersection(cadre)
    except Exception:
        return None
    morceaux = [g for g in getattr(geom, "geoms", [geom])
                if g.geom_type == "Polygon" and g.area > 0]
    return _arrondir(shapely.MultiPolygon(morceaux)) if morceaux else None


def _aujourdhui():
    return datetime.date.today().isoformat()


def fetch_enp(west, south, east, north):
    """Les couches ENP sur l'emprise.

    Returns:
        {"<type_code>": GeoJSON|None} — None pour une couche absente du service.

    Raises:
        requests.RequestException à la première couche illisible (hors 400).
    """
    with concurrent.futures.ThreadPoolExecutor(LECTURES_SIMULTANEES,
                                               thread_name_prefix="enp") as bassin:
        lectures = {
            code: bassin.submit(lire_wfs_inpn, typename, west, south, east, north)
            for code, typename, _libelle in TYPES_ENP
        }
        return {code: lecture.result() for code, lecture in lectures.items()}


def enp_pour_emprise(west, south, east, north, brut):
    """ENP de l'emprise, prêts à être affichés.

    Returns:
        dict(version, lu_le, zones) ; None si l'emprise n'est dans aucun ENP.
        - zones : [{type_code, libelle, nom, geometrie}], dans l'ordre de TYPES_ENP.
    """
    cadre = box(west, south, east, north)
    zones = []
    libelles = {code: libelle for code, _typename, libelle in TYPES_ENP}
    for code, _typename, libelle in TYPES_ENP:
        collection = (brut or {}).get(code)
        if not collection:
            continue
        for f in collection.get("features", []):
            geometrie = _decouper(f, cadre)
            if not geometrie:
                continue
            p = f.get("properties") or {}
            nom = (p.get("NomEN") or p.get("nom_site") or p.get("nom")
                   or p.get("NOM") or p.get("lib_en") or None)
            zones.append({
                "type_code": code,
                "libelle": libelle,
                "nom": nom,
                "geometrie": geometrie,
            })
    if not zones:
        return None
    journal.info("ENP : %d zone(s)", len(zones))
    return {"version": ENP_VERSION, "lu_le": _aujourdhui(), "zones": zones}
