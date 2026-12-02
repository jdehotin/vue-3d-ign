"""Zones humides de la BD Zones Humides (BDZH) de l'OFB/IGN.

Une couche à part, lue depuis une base SQLite locale (`bdzh.sqlite`) construite
par l'administrateur via l'interface /admin/zones-humides. La couche est
optionnelle : sans la base, elle est marquée indisponible dans le catalogue des
sources, mais la scène reste complète.

**Mise à jour par l'administrateur.** Le service expose POST /api/admin/bdzh :
il reçoit un fichier GeoJSON de la BDZH (OFB/IGN, Licence Ouverte 2.0,
disponible sur data.gouv.fr), vérifie que l'appelant est administrateur d'un
projet Trimble Connect, et reconstruit la base SQLite. Ainsi la donnée reste
maîtrisée localement, sans dépendance réseau à la lecture.

La variable d'environnement `VUE3D_BDZH` indique le chemin de la base ; sans
elle, le service l'attend dans le dossier de cache (`VUE3D_CACHE/bdzh.sqlite`).
"""

import json
import logging
import os
import sqlite3

journal = logging.getLogger(__name__)

# Format de la couche. L'incrémenter ne refait que la couche, pas les scènes.
ZONES_HUMIDES_VERSION = 1

# Arrondi des coordonnées : 7 décimales, un centimètre.
DECIMALES = 7


# --- Préparation : un GeoJSON BDZH -> une base SQLite ----------------------------

def preparer(collection, sortie):
    """Construit la base SQLite depuis une FeatureCollection GeoJSON de la BDZH.

    Args:
        collection: dict GeoJSON (FeatureCollection), déjà parsé.
        sortie: chemin du fichier SQLite à créer (écrasé s'il existe).

    Returns:
        le nombre de zones rangées.
    """
    if os.path.exists(sortie):
        os.remove(sortie)
    base = sqlite3.connect(sortie)
    base.executescript("""
        CREATE TABLE zones (
            id INTEGER PRIMARY KEY,
            milieu TEXT,
            nature TEXT,
            geom BLOB
        );
        CREATE VIRTUAL TABLE emprises USING rtree(id, lon_min, lon_max, lat_min, lat_max);
    """)
    n = 0
    for feature in collection.get("features", []):
        geom = feature.get("geometry")
        if not geom:
            continue
        p = feature.get("properties") or {}
        # Les attributs de la BDZH varient légèrement selon la version livrée.
        milieu = p.get("milieu") or p.get("MILIEU") or None
        nature = (p.get("nature") or p.get("NATURE") or p.get("milieu_1")
                  or p.get("type_zone") or None)
        # Boîte englobante depuis les coordonnées du premier anneau.
        try:
            lons, lats = _bbox_geom(geom)
        except (KeyError, TypeError, ValueError):
            continue
        if not lons or not lats:
            continue
        geom_bytes = json.dumps(geom, separators=(",", ":")).encode()
        n += 1
        base.execute("INSERT INTO zones VALUES (?, ?, ?, ?)",
                     (n, milieu, nature, geom_bytes))
        base.execute("INSERT INTO emprises VALUES (?, ?, ?, ?, ?)",
                     (n, min(lons), max(lons), min(lats), max(lats)))
        if n % 5000 == 0:
            base.commit()
            journal.info("Zones humides : %d zones rangées", n)
    base.commit()
    base.execute("VACUUM")
    base.close()
    journal.info("Zones humides : base créée avec %d zones (%s)", n, sortie)
    return n


def _bbox_geom(geom):
    """Lons et lats de tous les sommets d'une géométrie GeoJSON."""
    t = geom.get("type", "")
    coords = geom.get("coordinates") or []
    if t == "Polygon":
        pts = coords[0] if coords else []
    elif t == "MultiPolygon":
        pts = [pt for poly in coords for pt in (poly[0] if poly else [])]
    else:
        pts = []
    lons = [p[0] for p in pts if len(p) >= 2]
    lats = [p[1] for p in pts if len(p) >= 2]
    return lons, lats


# --- Lecture ----------------------------------------------------------------------

class Lecteur:
    """Lecture du registre BDZH pour `scene.Cache`, sur l'emprise d'une scène."""

    def __init__(self, chemin):
        self.chemin = chemin

    def __call__(self, west, south, east, north):
        """Zones humides dont l'emprise touche celle de la scène.

        Returns:
            [{milieu, nature, geom: dict GeoJSON}]
        """
        base = sqlite3.connect(f"file:{self.chemin}?mode=ro", uri=True)
        try:
            lignes = base.execute(
                "SELECT z.milieu, z.nature, z.geom FROM emprises e JOIN zones z ON z.id = e.id "
                "WHERE e.lon_max >= ? AND e.lon_min <= ? "
                "  AND e.lat_max >= ? AND e.lat_min <= ?",
                (west, east, south, north)).fetchall()
        finally:
            base.close()
        return [{"milieu": m, "nature": n, "geom": json.loads(g)} for m, n, g in lignes]


def lecteur(chemin=None):
    """Lecteur de la base BDZH ; None si la variable est vide ou la base absente.

    La base est optionnelle : son absence est silencieuse (couche non configurée,
    indisponible dans le catalogue), contrairement aux panneaux dont l'absence
    est une erreur de déploiement.
    """
    chemin = (os.environ.get("VUE3D_BDZH", "") if chemin is None else chemin).strip()
    if not chemin:
        return None
    if not os.path.exists(chemin):
        journal.info("Zones humides : base introuvable à %s — couche désactivée", chemin)
        return None
    journal.info("Zones humides : base %s", chemin)
    return Lecteur(chemin)


def zones_humides_pour_emprise(west, south, east, north, brut, polygone=None):
    """Zones humides de l'emprise, découpées dessus, prêtes pour la vue.

    Args:
        brut: liste de zones du Lecteur.
        polygone: contour optionnel (Polygone) pour la découpe.

    Returns:
        dict(version, zones) ; zones : [{milieu, nature, geometrie: GeoJSON}].
    """
    from shapely.geometry import Polygon, box, mapping
    cadre = box(west, south, east, north) if polygone is None else polygone.forme()
    zones = []
    for z in brut or []:
        geom_in = z.get("geom")
        if not geom_in:
            continue
        try:
            from shapely.geometry import shape
            poly = shape(geom_in).buffer(0)
            decoupe = poly.intersection(cadre)
        except Exception:
            continue
        morceaux = [g for g in getattr(decoupe, "geoms", [decoupe])
                    if g.geom_type == "Polygon" and g.area > 0]
        if not morceaux:
            continue
        from shapely.geometry import MultiPolygon
        import shapely
        geom_out = mapping(shapely.force_2d(MultiPolygon(morceaux)))

        def _arrondir(c):
            if isinstance(c[0], (int, float)):
                return [round(c[0], DECIMALES), round(c[1], DECIMALES)]
            return [_arrondir(x) for x in c]

        geometrie = {"type": geom_out["type"], "coordinates": _arrondir(geom_out["coordinates"])}
        zones.append({"milieu": z.get("milieu"), "nature": z.get("nature"),
                      "geometrie": geometrie})
    journal.info("Zones humides : %d zone(s) sur l'emprise", len(zones))
    return {"version": ZONES_HUMIDES_VERSION, "zones": zones}
