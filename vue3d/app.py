"""Serveur de la vue 3D.

    GET /                          la page ; `?lat=…&lon=…` pour viser un point,
                                   `&zone=…` pour le côté de la zone, en mètres,
                                   ou `&poly=lat,lon;…` pour un contour de zone
    GET /api/scene?lat=…&lon=…     la scène, JSON gzippé (construite au besoin)
    GET /api/ortho?lat=…&lon=…     l'orthophoto de la scène, en JPEG
    GET /api/monuments?lat=…&lon=…   la couche des monuments OSM, JSON gzippé
    GET /api/ouvrages?lat=…&lon=…    la couche des ouvrages BD TOPO, JSON gzippé
    GET /api/emprises?lat=…&lon=…    la couche des emprises BD TOPO, JSON gzippé
    GET /api/reseaux?lat=…&lon=…     les canalisations BD TOPO, JSON gzippé
    GET /api/postes_enedis?lat=…&lon=…   les postes HTA/BT d'Enedis, JSON gzippé
    GET /api/nuage?lat=…&lon=…       le bâti du nuage LiDAR HD, JSON gzippé
                                   `&proche=1` : d'abord le carré autour du point
    GET /api/piscines?lat=…&lon=…    les piscines de l'orthophoto, si le service a un détecteur
    GET /api/navires?lat=…&lon=…     les navires de l'orthophoto, sur l'eau, de même
    GET /api/vehicules?lat=…&lon=…&detecteur=…   les véhicules vus d'un détecteur du service
    GET /api/panneaux?lat=…&lon=…    les panneaux solaires du registre, si le service en a un
    GET /api/enp?lat=…&lon=…         les espaces naturels protégés (INPN), couche à part
    GET /api/zones_humides?lat=…&lon=…  les zones humides BDZH, couche à part ; `actif: false`
                                   si la base n'est pas configurée (VUE3D_BDZH)
    GET /admin/zones-humides         interface d'import BDZH (réservé aux admins TC)
    POST /api/admin/bdzh?projet=…   remplace la base BDZH après vérification du rôle admin TC
    GET /api/dpe?lat=…&lon=…         les DPE de l'ADEME, à la demande de la page seulement
    GET /api/bornes?lat=…&lon=…      les bornes de recharge (IRVE, data.gouv.fr), de même
    GET /api/georisques/<couche>?lat=…&lon=…   inondations (surfaces inondables des TRI)
    GET /api/avancement?lat=…&lon=…  l'étape de la construction en cours
    GET /api/tuile/<couche>/<z>/<x>/<y>  une tuile WMTS de l'IGN (ortho, plan) : du
                                   stock du serveur, sinon redirigée vers l'IGN ;
                                   `?relire=1` après un refus, lue et gardée ici
    GET /api/sources               le catalogue des sources de données (fenêtre « Données »)
    GET /api/sante                 contrôle de vie, pour Docker
    POST /api/connect/fichier?projet=…&nom=…   dépose le fichier exporté (IFC ou
                                   CityGML, corps de la requête) à la racine du
                                   projet Trimble Connect ; le jeton d'accès est
                                   dans l'en-tête Authorization
    GET /api/connect/dossiers?projet=…  l'arborescence des dossiers du projet
                                   Trimble Connect, pour choisir où déposer
    GET /api/connect/emprise?projet=…   l'emprise du projet Trimble Connect, ou
                                   le message qui dit qu'elle reste à définir ;
                                   le jeton d'accès est dans l'en-tête Authorization

Toute route de scène accepte `use_connect=1` avec le jeton et `projet=…` : le
point et la zone viennent alors de l'emprise du projet Trimble Connect, et non
de `lat`, `lon`, `zone` ou `poly`.

Chaque route d'API accepte `zone=` (150 à 2 000 m, arrondie à 50 m) : sans
elle, l'emprise par défaut d'environ 356 m. `poly=` la remplace : un contour
`lat,lon;lat,lon;…` (au moins trois sommets, d'aire non nulle), dont la boîte
englobante est lue puis découpée au contour — aire conseillée jusqu'à 10 km²,
refusée au-delà du double.

La première demande d'un point construit sa scène : une vingtaine à une
trentaine de secondes, que la page annonce. Les suivantes la lisent sur disque.
Avec `VUE3D_QUOTA`, une même adresse IP n'en fait construire qu'autant par
heure (429 au-delà) ; derrière un proxy, `VUE3D_PROXY` dit combien croire de
`X-Forwarded-For`.
"""

import json
import logging
import math
import os
import re
import threading
import time

import requests
from flask import Flask, jsonify, redirect, request, send_file, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from .bornes import fetch_bornes
from .dpe import fetch_dpe
from .emprises import fetch_emprises
from .enp import fetch_enp
from .monuments import fetch_monuments
from .nuage import fetch_nuage
from .ouvrages import fetch_ouvrages
from .reseaux import fetch_reseaux
from .postes_enedis import fetch_postes_enedis
from .panneaux import REGISTRE_LICENCE
from .polygone import Polygone
from .panneaux import lecteur as lecteur_panneaux
from .zones_humides import lecteur as lecteur_zones_humides
from .scene import (COUCHES_GEORISQUES, GeorisquesIndisponibles)
from .scene import (NOM_BORNES, NOM_DPE, NOM_EMPRISES, NOM_ENP,
                    NOM_MONUMENTS,
                    NOM_NUAGE, NOM_NUAGE_PROCHE, NOM_ORTHO,
                    NOM_OUVRAGES, NOM_PANNEAUX, NOM_POSTES_ENEDIS, NOM_RESEAUX,
                    NOM_SCENE, NOM_ZONES_HUMIDES,
                    BornesIndisponibles, Cache,
                    DpeIndisponibles,
                    ENPIndisponibles,
                    EmprisesIndisponibles,
                    HorsEmprise, MonumentsIndisponibles, NuageIndisponible,
                    OuvragesIndisponibles,
                    PanneauxIndisponibles, PostesEnedisIndisponibles,
                    ReconstructionRefusee, ReseauxIndisponibles,
                    SceneIncomplete,
                    VehiculesDesactives, VehiculesIndisponibles, point_normalise,
                    ZonesHumidesDesactivees, ZonesHumidesIndisponibles,
                    zone_normalisee)

from .scene import aire_avertissement_m2, aire_max_m2
from .scene import construire as construire_scene
from .sources import catalogue
from .toits import autoriser_bassin
from .tuiles import (COUCHES, TUILES_RELECTURES_PAR_HEURE, Stock, TuileAbsente, TuileIllisible,
                     TuilesOccupees, fetch_tuile, url_ign, valide)
from .vehicules import MODE_PAR_DEFAUT, fetch_mer
from .vehicules import lecteur as lecteur_vehicules

# Noms de couche pour dossier_scene : les fichiers, eux, dépendent du mode et
# du détecteur.
COUCHE_VEHICULES = "vehicules"
COUCHE_PISCINES = "piscines"
COUCHE_NAVIRES = "navires"

logging.basicConfig(level=os.environ.get("VUE3D_LOG", "INFO"),
                    format="%(asctime)s %(levelname)s %(name)s : %(message)s")

ICI = os.path.dirname(os.path.abspath(__file__))

# Trimble Connect : le fichier exporté se dépose dans le projet par ici.
# L'API de Connect n'autorise pas l'en-tête Authorization depuis une autre
# origine : l'envoi part du serveur, jamais du navigateur. Ces trois origines
# sont les serveurs régionaux de Connect ; le projet n'en connaît qu'une.
ORIGINES_CONNECT = ("https://app21.connect.trimble.com",     # Europe
                    "https://app.connect.trimble.com",       # Amérique du Nord
                    "https://app31.connect.trimble.com")     # Asie
# L'extension (Netlify) demande l'emprise au serveur, depuis une autre origine
# que lui : `VUE3D_ORIGINES_AUTORISEES` ajoute des origines de développement.
ORIGINES_EXTENSION = tuple(
    origine.strip() for origine in os.environ.get(
        "VUE3D_ORIGINES_AUTORISEES",
        "https://vue3d-trimble-connect.netlify.app").split(",") if origine.strip())
TAILLE_MAX_DEPOT = 64 * 1024 * 1024
EXTENSIONS_DEPOT = (".ifc", ".gml")


class DepotRefuse(Exception):
    """Un dépôt dans le projet a été refusé ; le message est pour l'utilisateur."""

    def __init__(self, message, code=502):
        super().__init__(message)
        self.code = code


def _donnees(reponse):
    """Le corps utile d'une réponse de Connect : elle enveloppe parfois le sien
    dans `data`."""
    corps = reponse.json()
    return corps.get("data", corps) if isinstance(corps, dict) else corps


def _paire(paire):
    """(a, b) flottants d'une paire, ou None si elle est illisible."""
    if not isinstance(paire, (list, tuple)) or len(paire) < 2:
        return None
    try:
        return float(paire[0]), float(paire[1])
    except (TypeError, ValueError):
        return None


def _lon_lat(paire):
    """(lat, lon) d'une paire GeoJSON, toujours écrite longitude puis latitude."""
    valeurs = _paire(paire)
    if not valeurs:
        return None
    lon, lat = valeurs
    if abs(lat) > 90 or abs(lon) > 180:
        return None
    return lat, lon


def _sommets_emprise(geometry):
    """Les sommets (lat, lon) de l'`address.geometry` d'un projet, ou None.

    L'API Core documente deux formes pour cette géométrie : un GeoJSON —
    Point, Polygon, MultiPolygon, en longitude puis latitude — ou un simple
    tableau de sommets [lat, lon]. Tout le reste est illisible.
    """
    if isinstance(geometry, str):
        try:
            geometry = json.loads(geometry)
        except ValueError:
            return None
    if isinstance(geometry, list):
        paires = [_paire(sommet) for sommet in geometry]
        if not paires or not all(paires):
            return None
        # La forme documentée est [lat, lon] ; un premier composant hors des
        # bornes d'une latitude dit que l'ordre reçu est (lon, lat).
        if all(abs(a) <= 90 for a, _ in paires):
            return paires
        echanges = [(b, a) for a, b in paires]
        return echanges if all(abs(b) <= 90 for b, _ in echanges) else None
    if isinstance(geometry, dict):
        type_ = geometry.get("type")
        coord = geometry.get("coordinates")
        if type_ == "Point":
            sommet = _lon_lat(coord)
            return [sommet] if sommet else None
        if type_ == "Feature":
            return _sommets_emprise(geometry.get("geometry"))
        if type_ == "Polygon":
            anneaux = coord or []
            anneau = anneaux[0] if anneaux else None
            sommets = [_lon_lat(sommet) for sommet in (anneau or [])]
            return sommets if sommets and all(sommets) else None
        if type_ == "MultiPolygon":
            for polygone in coord or []:
                sommets = _sommets_emprise({"type": "Polygon", "coordinates": polygone})
                if sommets:
                    return sommets
        return None
    return None


MESSAGE_EMPRISE = ("L'emprise du projet n'est pas définie dans Trimble Connect : "
                   "à définir dans les paramètres du projet avant de synchroniser "
                   "la scène.")


def obtenir_emprise_projet(session, entetes, projet, avec_contour=False):
    """L'emprise d'un projet Connect : les bords min et max de son contour.

    Connect range le contour du projet dans `address.geometry` de sa fiche,
    lue sans seconde requête puisque `origine_projet` vient de la chercher.
    Un point d'ancrage, ou moins de trois sommets, ne dessine pas de zone :
    l'utilisateur doit tracer la limite dans les paramètres du projet.

    Returns:
        {"minLat": …, "maxLat": …, "minLon": …, "maxLon": …}, en degrés ; avec
        `avec_contour`, aussi "contour" : [[lat, lon], …], le tour du projet tel
        que la page le dessine sur la carte. Absent quand ce tour est croisé ou
        d'aire nulle : la page n'a alors que la boîte, qui est une zone valide.

    Raises:
        DepotRefuse: projet introuvable pour ce jeton, ou emprise non définie —
            le message est celui que la page affiche.
    """
    _, fiche = origine_projet(session, entetes, projet)
    adresse = fiche.get("address") or {}
    sommets = _sommets_emprise(adresse.get("geometry")) \
        if isinstance(adresse, dict) else None
    if sommets is None or len(sommets) < 3:
        raise DepotRefuse(MESSAGE_EMPRISE, 404)
    lats = [lat for lat, _ in sommets]
    lons = [lon for _, lon in sommets]
    emprise = {"minLat": min(lats), "maxLat": max(lats),
               "minLon": min(lons), "maxLon": max(lons)}
    if emprise["minLat"] == emprise["maxLat"] or emprise["minLon"] == emprise["maxLon"]:
        raise DepotRefuse(MESSAGE_EMPRISE, 404)
    if avec_contour:
        try:
            emprise["contour"] = [list(s) for s in Polygone(sommets).sommets]
        except ValueError:
            pass
    return emprise



def origine_projet(session, entetes, projet):
    """L'origine régionale du projet et sa fiche.

    Un projet vit dans une seule région : la première origine qui le connaît
    est la sienne.

    Raises:
        DepotRefuse: aucune origine ne connaît ce projet pour ce jeton.
    """
    for origine in ORIGINES_CONNECT:
        reponse = session.get(f"{origine}/tc/api/2.0/projects/{projet}",
                              headers=entetes, timeout=20)
        if reponse.status_code == 200:
            return origine, _donnees(reponse)
        if reponse.status_code not in (401, 403, 404):
            reponse.raise_for_status()
    raise DepotRefuse("Projet Trimble Connect introuvable pour ce jeton.", 404)


def deposer_dans_projet(jeton, projet, nom, donnees, session=None):
    """Dépose `donnees` à la racine du projet, et rend la fiche du fichier.

    Trois temps, ceux de l'API Core : `files/fs/initiate` ouvre le dépôt et
    rend une URL d'écriture, cette URL reçoit les octets, `files/fs/commit`
    crée la version.

    Raises:
        DepotRefuse: Connect a refusé l'un des trois temps.
    """
    return _deposer_dans_projet(jeton, projet, nom, donnees, "", session)


def deposer_dans_projet_specifique(jeton, projet, nom, donnees, dossier="", session=None):
    """Dépose `donnees` dans le dossier `dossier` du projet.

    Le chemin part de la racine du projet et s'écrit comme le montre Connect :
    « /10_REFERENCES/13_DONNEES_ENTREES ». Vide, ou « / », il dépose à la
    racine, comme `deposer_dans_projet`. Le dossier doit exister : un segment
    introuvable est dit, et rien n'est créé — un dépôt ne sème pas de dossiers
    vides dans le projet.

    Raises:
        DepotRefuse: dossier introuvable, ou Connect a refusé le dépôt.
    """
    return _deposer_dans_projet(jeton, projet, nom, donnees, dossier, session)


def _dossier_du_projet(session, entetes, origine, racine, dossier):
    """L'identifiant du dossier `dossier`, depuis la racine du projet.

    Chaque segment du chemin est cherché parmi les dossiers du parent, sans
    tenir compte de la casse (Connect nomme les dossiers à la main) ni des
    barres obliques inverses d'un chemin copié depuis Windows.

    Raises:
        DepotRefuse: un segment n'existe pas (404) ; le nom fautif est dit.
    """
    segments = [s for s in re.split(r"[\\/]+", dossier.strip()) if s and s != "."]
    parent = racine
    for segment in segments:
        reponse = session.get(f"{origine}/tc/api/2.1/folders/{parent}/items",
                              headers=entetes, timeout=30,
                              params={"objectTypes": "FOLDER", "pageSize": 500})
        if reponse.status_code != 200:
            raise DepotRefuse(
                f"Trimble Connect n'a pas listé le dossier « {segment} » "
                f"({reponse.status_code}).", 502)
        contenu = _donnees(reponse)
        items = contenu.get("items", []) if isinstance(contenu, dict) else contenu
        trouve = next((i for i in items or []
                       if str(i.get("type", "")).upper() == "FOLDER"
                       and str(i.get("name", "")).casefold() == segment.casefold()), None)
        if trouve is None or not trouve.get("id"):
            raise DepotRefuse(
                f"Dossier introuvable dans le projet Trimble Connect : {dossier}", 404)
        parent = trouve["id"]
    return parent


def lister_dossiers(session, entetes, projet, parent=""):
    """Les sous-dossiers de `parent` (identifiant ; vide : la racine du projet).

    Sert au sélecteur de dossier de la page, qui déplie l'arborescence un
    niveau à la fois : un projet compte vite des milliers de dossiers, que
    personne ne lit d'un coup.

    Returns:
        [{"id": …, "name": …}], triés par nom sans tenir compte de la casse.

    Raises:
        DepotRefuse: projet introuvable, ou Connect n'a pas listé le dossier.
    """
    origine, fiche = origine_projet(session, entetes, projet)
    parent = parent or fiche.get("rootId") or projet
    reponse = session.get(f"{origine}/tc/api/2.1/folders/{parent}/items",
                          headers=entetes, timeout=30,
                          params={"objectTypes": "FOLDER", "pageSize": 500})
    if reponse.status_code != 200:
        raise DepotRefuse(
            f"Trimble Connect n'a pas listé le dossier ({reponse.status_code}).", 502)
    contenu = _donnees(reponse)
    items = contenu.get("items", []) if isinstance(contenu, dict) else contenu
    dossiers = [{"id": i["id"], "name": str(i.get("name", ""))}
                for i in items or []
                if str(i.get("type", "")).upper() == "FOLDER" and i.get("id")]
    return sorted(dossiers, key=lambda d: d["name"].casefold())


def _deposer_dans_projet(jeton, projet, nom, donnees, dossier, session):
    """Les trois temps du dépôt, dans `dossier` (vide : la racine)."""
    session = session or requests.Session()
    entetes = {"Authorization": jeton, "Accept": "application/json"}
    origine, fiche = origine_projet(session, entetes, projet)
    api = f"{origine}/tc/api/2.0"
    racine = fiche.get("rootId") or projet
    parent = (racine if not dossier.strip("/\\")
              else _dossier_du_projet(session, entetes, origine, racine, dossier))

    amorce = session.post(f"{api}/files/fs/initiate",
                          headers={**entetes, "Content-Type": "application/json"},
                          json={"parentId": parent, "parentType": "FOLDER", "name": nom},
                          timeout=30)
    if amorce.status_code not in (200, 201):
        raise DepotRefuse(f"Trimble Connect a refusé d'ouvrir le dépôt ({amorce.status_code}).")
    ouverture = _donnees(amorce)

    envoi = session.put(ouverture["uploadURL"], data=donnees, timeout=180)
    if envoi.status_code not in (200, 201, 204):
        raise DepotRefuse(f"Trimble Connect a refusé le fichier ({envoi.status_code}).")

    commit = session.post(f"{api}/files/fs/commit",
                          headers={**entetes, "Content-Type": "application/json"},
                          json={"uploadId": ouverture["uploadId"]}, timeout=60)
    if commit.status_code not in (200, 201):
        raise DepotRefuse(f"Trimble Connect n'a pas enregistré le fichier ({commit.status_code}).")
    fichier = _donnees(commit) if commit.content else {}
    return {"ok": True, "projet": projet, "nom": nom, "fichier": fichier}


def entier_env(nom):
    """La variable `nom`, entier positif ou nul ; 0 si elle est absente."""
    valeur = os.environ.get(nom, "").strip()
    try:
        n = int(valeur or 0)
    except ValueError:
        n = -1
    if n < 0:
        raise ValueError(f"{nom}={valeur!r} : attendu un entier positif ou nul.")
    return n


class Quota:
    """Scènes neuves construites pour une même adresse IP, sur une heure
    glissante. Une scène neuve coûte une trentaine de requêtes à la
    Géoplateforme (Cache.RECONSTRUIRE_APRES_S), qui limite l'adresse du
    serveur, pas celle du visiteur : sans quota, un seul visiteur qui
    enchaîne les lieux ferait attendre tous les autres. Une scène en cache ne
    coûte rien et n'est jamais comptée. Tenu en mémoire : un redémarrage du
    service le remet à zéro.

    Il compte des scènes, pas des requêtes : une page qui ouvre un lieu neuf
    demande en même temps la scène, l'orthophoto et les couches du même
    point, toutes avant que la scène n'existe."""

    FENETRE_S = 3600

    def __init__(self, par_heure, horloge=time.monotonic):
        self.par_heure = par_heure
        self.horloge = horloge
        self._scenes = {}           # adresse -> {clé de scène: instant où elle a été comptée}
        self._verrou = threading.Lock()
        self._balayage = horloge()

    def attente(self, adresse, cle, compter=True):
        """0 si la scène `cle` peut être construite pour `adresse` — elle est
        alors comptée, sauf `compter=False` ; sinon, les secondes avant
        qu'une place se libère."""
        maintenant = self.horloge()
        limite = maintenant - self.FENETRE_S
        with self._verrou:
            if self._balayage <= limite:
                # Une adresse muette depuis une heure ne garde rien en mémoire.
                for a in [a for a, s in self._scenes.items()
                          if not s or max(s.values()) <= limite]:
                    del self._scenes[a]
                self._balayage = maintenant
            scenes = self._scenes.setdefault(adresse, {})
            for c in [c for c, t in scenes.items() if t <= limite]:
                del scenes[c]
            if cle in scenes:
                return 0
            if len(scenes) >= self.par_heure:
                return math.ceil(min(scenes.values()) - limite)
            if compter:
                scenes[cle] = maintenant
            return 0


def creer_app(dossier_cache=None, construire=construire_scene, lire_monuments=fetch_monuments,
              lire_ouvrages=fetch_ouvrages, lire_emprises=fetch_emprises,
              lire_reseaux=fetch_reseaux,
              lire_postes_enedis=fetch_postes_enedis,
              lire_vehicules=None,
              lire_panneaux=None,
              lire_nuage=fetch_nuage, lire_dpe=fetch_dpe, lire_mer=fetch_mer,
              lire_tuile=fetch_tuile, quota=None, proxy=None, relectures=None,
              lire_bornes=fetch_bornes, lire_georisques=None,
              lire_enp=fetch_enp, lire_zones_humides=None):
    """`lire_georisques` : {couche: lecture}, doublures des lectures de
    vue3d/georisques.py pour les tests.
    `construire`, `lire_monuments`, `lire_ouvrages`, `lire_emprises`,
    `lire_reseaux`, `lire_postes_enedis`, `lire_vehicules`,
    `lire_panneaux`, `lire_nuage`, `lire_dpe`, `lire_mer` et
    `lire_bornes` sont injectables
    pour les tests, qui n'appellent ni l'IGN, ni Overpass, ni l'ADEME, ni
    data.gouv, et ne chargent aucun réseau ni registre. `lire_vehicules` :
    de `vehicules.lecteur()` ; None, le service n'a ni véhicules, ni piscines,
    ni navires.
    `lire_panneaux` : de `panneaux.lecteur()` ; None, pas de panneaux.
    `lire_tuile` : (couche, z, x, y) -> octets d'une tuile WMTS de l'IGN.
    `quota` : scènes neuves par heure et par adresse IP, 0 sans limite ;
    `proxy` : proxys devant le service, dont on croit `X-Forwarded-For`.
    None : de VUE3D_QUOTA et VUE3D_PROXY, 0 en leur absence.
    `relectures` : tuiles relues par heure et par adresse IP, 0 sans limite ;
    None : TUILES_RELECTURES_PAR_HEURE si le service a un quota de scènes."""
    app = Flask(__name__, static_folder=os.path.join(ICI, "static"), static_url_path="/static")
    proxy = entier_env("VUE3D_PROXY") if proxy is None else proxy
    if proxy:
        # Sans cela, derrière Caddy, tous les visiteurs auraient l'adresse
        # 127.0.0.1, et un seul quota. Jamais sans proxy : un visiteur
        # changerait d'adresse à chaque requête en écrivant l'en-tête.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxy)
    quota = entier_env("VUE3D_QUOTA") if quota is None else quota
    quota = Quota(quota) if quota else None
    if quota:
        app.logger.info("Quota : %d scènes neuves par heure et par adresse IP, %s",
                        quota.par_heure, f"lue dans X-Forwarded-For ({proxy} proxy)"
                        if proxy else "celle de la connexion (aucun proxy déclaré)")
    # Absolu : send_from_directory résout un chemin relatif depuis le dossier
    # de l'application, pas depuis le répertoire courant — avec
    # VUE3D_CACHE=./cache, l'orthophoto répondait 404.
    # Chemin de la base BDZH : VUE3D_BDZH ou dossier_cache/bdzh.sqlite.
    # Toujours calculé pour que /api/admin/bdzh sache où écrire.
    bdzh = os.environ.get("VUE3D_BDZH", "").strip()
    if not bdzh:
        bdzh = os.path.join(
            os.path.abspath(dossier_cache or os.environ.get("VUE3D_CACHE", "/tmp/vue3d-cache")),
            "bdzh.sqlite")
    if lire_zones_humides is None:
        lire_zones_humides = lecteur_zones_humides(bdzh)
    cache = Cache(os.path.abspath(dossier_cache or os.environ.get("VUE3D_CACHE", "/tmp/vue3d-cache")),
                  lire_monuments=lire_monuments, lire_ouvrages=lire_ouvrages,
                  lire_emprises=lire_emprises, lire_reseaux=lire_reseaux,
                  lire_postes_enedis=lire_postes_enedis,
                  lire_vehicules=lire_vehicules, lire_panneaux=lire_panneaux,
                  lire_nuage=lire_nuage, lire_dpe=lire_dpe,
                  lire_mer=lire_mer, lire_bornes=lire_bornes,
                  lire_georisques=lire_georisques,
                  lire_enp=lire_enp, lire_zones_humides=lire_zones_humides)
    # Hors du dossier des versions de scène : une tuile ne dépend pas de
    # SCENE_VERSION.
    stock = Stock(os.path.join(cache.dossier, "tuiles"), lire=lire_tuile)
    if relectures is None:
        relectures = TUILES_RELECTURES_PAR_HEURE if quota else 0
    quota_tuiles = Quota(relectures) if relectures else None

    MESSAGE_POINT = ("Paramètres lat et lon attendus, en degrés décimaux ; zone, "
                     "facultative, en mètres ; poly, facultatif, une suite de "
                     "« lat,lon » séparés par des points-virgules — trois sommets "
                     "au moins, d'aire non nulle.")

    def point():
        """(lat, lon, zone) de la requête ; zone : côté en mètres, ou Polygone.

        `use_connect=1` remplace le point et la zone par l'emprise du projet
        Trimble Connect (`obtenir_emprise_projet`), lue une seule fois par
        requête malgré les dix routes que la page appelle.

        Raises:
            ValueError si lat, lon, zone ou poly manquent ou sont illisibles,
                avec le détail, que la page affiche.
            HorsEmprise si le point, ou un sommet du contour, n'est pas servi.
        """
        connect = emprise_connect()
        try:
            lat, lon = (connect["lat"], connect["lon"]) if connect else \
                (float(request.args["lat"]), float(request.args["lon"]))
        except (KeyError, ValueError):
            raise ValueError(MESSAGE_POINT)
        try:
            if connect:
                return lat, lon, connect["poly"]
            return lat, lon, zone_normalisee(request.args.get("zone"),
                                             polygone=request.args.get("poly"))
        except HorsEmprise:
            raise
        except ValueError as exc:
            raise ValueError(f"{MESSAGE_POINT} — {exc}")

    def emprise_connect():
        """(lat, lon, poly) lus sur Trimble Connect, ou None sans `use_connect`.

        Le centre de l'emprise du projet sert de point, son contour de zone :
        la page n'a alors pas de coordonnées à deviner. Connect répond une
        fois par requête (mémoïsé sur la requête), pas une fois par route.
        """
        if request.args.get("use_connect") != "1":
            return None
        if hasattr(request, "_emprise_connect"):
            return request._emprise_connect
        jeton = (request.headers.get("Authorization") or "").strip()
        projet = request.args.get("projet", "").strip()
        if len(jeton) < 20 or not projet:
            raise ValueError("use_connect=1 attend le jeton Trimble Connect "
                             "(en-tête Authorization) et le projet (projet=…).")
        if not jeton.lower().startswith("bearer "):
            jeton = f"Bearer {jeton}"
        try:
            bbox = obtenir_emprise_projet(requests.Session(),
                                          {"Authorization": jeton,
                                           "Accept": "application/json"}, projet)
            cles = ("minLat", "maxLat", "minLon", "maxLon")
            if any(cle not in bbox for cle in cles):
                raise DepotRefuse(MESSAGE_EMPRISE, 404)
            lat = (bbox["minLat"] + bbox["maxLat"]) / 2
            lon = (bbox["minLon"] + bbox["maxLon"]) / 2
            # Même écriture que ?poly= de la page, six décimales, même ordre.
            contour = ";".join(f"{vlat:.6f},{vlon:.6f}" for vlat, vlon in (
                (bbox["minLat"], bbox["minLon"]), (bbox["minLat"], bbox["maxLon"]),
                (bbox["maxLat"], bbox["maxLon"]), (bbox["maxLat"], bbox["minLon"])))
            request._emprise_connect = {"lat": lat, "lon": lon, "poly": contour}
        except DepotRefuse as exc:
            raise ValueError(str(exc)) from exc
        return request._emprise_connect

    def erreur(code, message):
        return jsonify({"erreur": message}), code

    def refus_quota(lat, lon, zone, reconstruction=False):
        """La réponse 429 si la scène du point est à construire et que le
        visiteur a épuisé son quota ; None sinon, la scène comptée. Une
        reconstruction est vérifiée avant de mettre la scène de côté, et
        comptée par l'appelant une fois acceptée : refusée ensuite, la scène
        resterait de côté.

        Raises:
            HorsEmprise: le point n'est pas servi.
        """
        if quota is None:
            return None
        lat, lon = point_normalise(lat, lon)
        if not reconstruction and cache.present(lat, lon, zone):
            return None
        attente = quota.attente(request.remote_addr, (lat, lon, zone),
                                compter=not reconstruction)
        if not attente:
            return None
        app.logger.warning("Quota de %d scènes neuves par heure atteint pour %s",
                           quota.par_heure, request.remote_addr)
        reponse, code = erreur(429, f"Ce serveur construit au plus {quota.par_heure} scènes "
                               "nouvelles par heure pour un même visiteur : chacune interroge "
                               "longuement les services de l'IGN. Les lieux déjà construits "
                               "restent ouverts ; un nouveau pourra l'être dans "
                               f"{math.ceil(attente / 60)} min.")
        reponse.headers["Retry-After"] = str(attente)
        return reponse, code

    def dossier_scene(couche=None, prelire=False, detecteur=None, georisques=None):
        try:
            p = point()
        except HorsEmprise as exc:
            return None, erreur(422, str(exc))
        except ValueError as exc:
            return None, erreur(400, str(exc))
        *p, zone = p
        try:
            # Toute route qui lit un dossier de scène la construit au besoin,
            # couches comprises : le quota se vérifie donc ici, pour toutes.
            refus = refus_quota(*p, zone)
            if refus:
                return None, refus
            if georisques:
                return cache.obtenir_georisques(georisques, *p, construire=construire,
                                                zone=zone), None
            if couche == NOM_MONUMENTS:
                return cache.obtenir_monuments(*p, construire=construire, zone=zone), None
            if couche == NOM_OUVRAGES:
                return cache.obtenir_ouvrages(*p, construire=construire, zone=zone), None
            if couche == NOM_EMPRISES:
                return cache.obtenir_emprises(*p, construire=construire, zone=zone), None
            # Sans ces deux branches, les routes recevaient le dossier de la
            # scène sans que la couche y soit jamais écrite : 500 à chaque
            # demande (FileNotFoundError sur reseaux-v1.json.gz, constaté à
            # Gordes le 24 novembre 2026).
            if couche == NOM_RESEAUX:
                return cache.obtenir_reseaux(*p, construire=construire, zone=zone), None
            if couche == NOM_POSTES_ENEDIS:
                return cache.obtenir_postes_enedis(*p, construire=construire, zone=zone), None
            if couche == NOM_ENP:
                return cache.obtenir_enp(*p, construire=construire, zone=zone), None
            if couche == NOM_ZONES_HUMIDES:
                return cache.obtenir_zones_humides(*p, construire=construire, zone=zone), None
            if couche == NOM_NUAGE:
                return cache.obtenir_nuage(*p, construire=construire, zone=zone), None
            if couche == NOM_NUAGE_PROCHE:
                return cache.obtenir_nuage_proche(*p, construire=construire, zone=zone), None
            if couche == NOM_DPE:
                return cache.obtenir_dpe(*p, construire=construire, zone=zone), None
            if couche == NOM_BORNES:
                return cache.obtenir_bornes(*p, construire=construire, zone=zone), None
            if couche == COUCHE_PISCINES:
                return cache.obtenir_piscines(*p, construire=construire, zone=zone), None
            if couche == COUCHE_NAVIRES:
                return cache.obtenir_navires(*p, construire=construire, zone=zone), None
            if couche == NOM_PANNEAUX:
                return cache.obtenir_panneaux(*p, construire=construire, zone=zone), None
            if couche == COUCHE_VEHICULES:
                return cache.obtenir_vehicules(*p, detecteur, construire=construire,
                                              zone=zone), None
            if prelire:
                # Les couches à part d'abord, en tâche de fond : leurs sources
                # répondent pendant que la scène se construit, et elles sont
                # souvent prêtes quand la page les demande.
                cache.prelire_monuments(*p, zone=zone)
                cache.prelire_ouvrages(*p, zone=zone)
                cache.prelire_emprises(*p, zone=zone)
                cache.prelire_reseaux(*p, zone=zone)
                cache.prelire_postes_enedis(*p, zone=zone)
                cache.prelire_vehicules(*p, zone=zone)
                cache.prelire_panneaux(*p, zone=zone)
                cache.prelire_enp(*p, zone=zone)
                cache.prelire_zones_humides(*p, zone=zone)
            return cache.obtenir(*p, construire=construire, zone=zone), None
        except HorsEmprise as exc:
            return None, erreur(422, str(exc))
        except SceneIncomplete as exc:
            # Rien n'a été mis en cache : la prochaine demande réessaiera.
            app.logger.warning("Scène incomplète pour %s : %s", p, exc)
            return None, erreur(503, "Un service de l'IGN n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except MonumentsIndisponibles as exc:
            app.logger.warning("Monuments OSM indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "OpenStreetMap n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except OuvragesIndisponibles as exc:
            app.logger.warning("Ouvrages indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "Un service de l'IGN n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except EmprisesIndisponibles as exc:
            app.logger.warning("Emprises indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "Un service de l'IGN n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except ReseauxIndisponibles as exc:
            app.logger.warning("Réseaux indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "Un service de l'IGN n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except PostesEnedisIndisponibles as exc:
            app.logger.warning("Postes Enedis indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "L'API Enedis n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except NuageIndisponible as exc:
            app.logger.warning("Nuage LiDAR HD indisponible pour %s : %s", p, exc)
            return None, erreur(503, "Un service de l'IGN n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except VehiculesIndisponibles as exc:
            app.logger.warning("Détection indisponible pour %s : %s", p, exc)
            return None, erreur(503, "La détection sur l'orthophoto n'a pas abouti ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except DpeIndisponibles as exc:
            app.logger.warning("DPE indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "L'API des DPE de l'ADEME n'a pas répondu ("
                                f"{exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except BornesIndisponibles as exc:
            app.logger.warning("Bornes de recharge indisponibles pour %s : %s", p, exc)
            return None, erreur(503, "La base des bornes de recharge de data.gouv.fr n'a pas "
                                f"répondu ({exc}). Rien n'a été mis en cache : réessayez "
                                "dans quelques instants.")
        except GeorisquesIndisponibles as exc:
            app.logger.warning("Géorisques indisponible pour %s : %s", p, exc)
            return None, erreur(503, f"Géorisques n'a pas répondu ({exc}). Rien n'a été "
                                "mis en cache : réessayez dans quelques instants.")
        except PanneauxIndisponibles as exc:
            app.logger.warning("Panneaux indisponibles pour %s : %s", p, exc)
            return None, erreur(503, f"Le registre des panneaux solaires n'a pas pu être lu ({exc}). "
                                "Rien n'a été mis en cache : réessayez dans quelques instants.")
        except ENPIndisponibles as exc:
            app.logger.warning("ENP indisponibles pour %s : %s", p, exc)
            return None, erreur(503, f"Le WFS INPN n'a pas répondu ({exc}). "
                                "Rien n'a été mis en cache : réessayez dans quelques instants.")
        except ZonesHumidesIndisponibles as exc:
            app.logger.warning("Zones humides indisponibles pour %s : %s", p, exc)
            return None, erreur(503, f"La base BDZH n'a pas pu être lue ({exc}). "
                                "Rien n'a été mis en cache : réessayez dans quelques instants.")
        except ZonesHumidesDesactivees as exc:
            return None, erreur(400, str(exc))
        except VehiculesDesactives as exc:
            return None, erreur(400, f"{exc} : détecteurs de ce service : "
                                f"{', '.join(cache.lire_vehicules.detecteurs) or 'aucun'}.")

    # Tout ce qui sort du dossier d'une scène est revalidé à chaque demande :
    # une scène et ses couches peuvent être reconstruites sous la même adresse
    # (Cache.reconstruire), et une couche change avec le détecteur du service
    # et avec sa version. Gardée un jour par le navigateur, la scène
    # reconstruite n'apparaissait pas, et la couche des véhicules montrait
    # encore les véhicules sans les piscines après une reconstruction de
    # l'image. Le validateur est le fichier lui-même, son nom et l'instant de
    # son écriture : un 304 sans corps tant qu'il n'a pas été réécrit.
    def validateur(chemin):
        etat = os.stat(chemin)
        return f"{os.path.basename(chemin)}-{etat.st_mtime_ns}-{etat.st_size}"

    def servir_gzip(dossier, nom):
        chemin = os.path.join(dossier, nom)
        etag = validateur(chemin)
        if request.if_none_match.contains(etag):
            reponse = app.response_class(status=304)
        else:
            with open(chemin, "rb") as f:
                charge = f.read()
            # Déjà gzippé : annoncé tel quel, le navigateur le décompresse.
            reponse = app.response_class(charge, mimetype="application/json")
            reponse.headers["Content-Encoding"] = "gzip"
        reponse.set_etag(etag)
        reponse.headers["Cache-Control"] = "no-cache"
        return reponse

    @app.after_request
    def ouvrir_au_panneau(reponse):
        """Laisse l'extension lire l'emprise, et elle seule.

        Une requête du panneau porte `Authorization` depuis l'origine Netlify :
        sans ces en-têtes, le navigateur la refuserait avant même l'envoi. Le
        reste du serveur garde son silence CORS.
        """
        origine = request.headers.get("Origin", "")
        if origine in ORIGINES_EXTENSION and request.path == "/api/connect/emprise":
            reponse.headers["Access-Control-Allow-Origin"] = origine
            reponse.headers["Access-Control-Allow-Headers"] = "Authorization"
            reponse.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"
            reponse.headers["Vary"] = "Origin"
        return reponse

    @app.get("/")
    def page():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/connect/emprise")
    def connect_emprise():
        """Récupère l'emprise du projet Trimble Connect.
        
        Le jeton est dans l'en-tête Authorization.
        """
        jeton = (request.headers.get("Authorization") or "").strip()
        if len(jeton) < 20:
            return erreur(401, "Jeton Trimble Connect manquant.")
        if not jeton.lower().startswith("bearer "):
            jeton = f"Bearer {jeton}"
        projet = request.args.get("projet", "").strip()
        if not projet:
            return erreur(400, "Projet Trimble Connect manquant.")
        try:
            session = requests.Session()
            entetes = {"Authorization": jeton, "Accept": "application/json"}
            emprise = obtenir_emprise_projet(session, entetes, projet, avec_contour=True)
            return jsonify(emprise)
        except DepotRefuse as exc:
            return erreur(exc.code, str(exc))
        except Exception as exc:
            app.logger.error("Erreur lors de la récupération de l'emprise : %s", exc)
            return erreur(500, "Erreur interne lors de la récupération de l'emprise.")

    @app.get("/api/scene")
    def scene():
        dossier, err = dossier_scene(prelire=True)
        if err:
            return err
        return servir_gzip(dossier, NOM_SCENE)

    @app.get("/api/monuments")
    def monuments():
        """La couche OSM, demandée par la page une fois la scène affichée :
        `null` quand l'emprise n'a aucune partie, le cas de presque partout."""
        dossier, err = dossier_scene(couche=NOM_MONUMENTS)
        if err:
            return err
        return servir_gzip(dossier, NOM_MONUMENTS)

    @app.get("/api/ouvrages")
    def ouvrages():
        """Murs, ponts, voies ferrées et terrains de sport, demandés par la
        page une fois la scène affichée : `null` quand l'emprise n'en a aucun."""
        dossier, err = dossier_scene(couche=NOM_OUVRAGES)
        if err:
            return err
        return servir_gzip(dossier, NOM_OUVRAGES)

    @app.get("/api/emprises")
    def emprises():
        """Cimetières, aérodromes et leurs pistes, postes de transformation et
        haies, demandés par la page une fois la scène affichée : `null` quand
        l'emprise n'en a aucune."""
        dossier, err = dossier_scene(couche=NOM_EMPRISES)
        if err:
            return err
        return servir_gzip(dossier, NOM_EMPRISES)

    @app.get("/api/reseaux")
    def reseaux():
        """Canalisations BD TOPO (réseaux souterrains), demandées par la page
        une fois la scène affichée : `null` quand l'emprise n'en a aucune."""
        dossier, err = dossier_scene(couche=NOM_RESEAUX)
        if err:
            return err
        return servir_gzip(dossier, NOM_RESEAUX)

    @app.get("/api/postes_enedis")
    def postes_enedis():
        """Postes HTA/BT Enedis, demandés par la page une fois la scène
        affichée : `null` quand l'emprise n'en a aucun."""
        dossier, err = dossier_scene(couche=NOM_POSTES_ENEDIS)
        if err:
            return err
        return servir_gzip(dossier, NOM_POSTES_ENEDIS)

    @app.get("/api/nuage")
    def nuage():
        """Le bâti du nuage LiDAR HD, demandé par la page une fois la scène
        affichée : `null` hors couverture LiDAR HD ou sans relief."""
        if request.args.get("proche"):
            trouve, err = dossier_scene(couche=NOM_NUAGE_PROCHE)
            if err:
                return err
            return servir_gzip(*trouve)
        dossier, err = dossier_scene(couche=NOM_NUAGE)
        if err:
            return err
        return servir_gzip(dossier, NOM_NUAGE)

    def sans_detecteur(**vide):
        """Réponse des couches de l'orthophoto quand le service n'a pas de
        détecteur : le mode, que la page lit, et rien à dessiner. Ce n'est
        pas une erreur. Jamais gardée : le service peut être relancé avec un
        détecteur."""
        reponse = jsonify({"mode": MODE_PAR_DEFAUT, **vide})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.get("/api/piscines")
    def piscines():
        """Les piscines de l'orthophoto, demandées par la page une fois la
        scène affichée : une demi-seconde de détection, la première couche
        prête."""
        if not cache.lire_vehicules:
            return sans_detecteur(piscines=[])
        trouve, err = dossier_scene(couche=COUCHE_PISCINES)
        if err:
            return err
        return servir_gzip(*trouve)

    @app.get("/api/navires")
    def navires():
        """Les navires de l'orthophoto, demandés par la page après les
        piscines : une demi-seconde de détection. La liste est vide loin de
        l'eau."""
        if not cache.lire_vehicules:
            return sans_detecteur(navires=[])
        trouve, err = dossier_scene(couche=COUCHE_NAVIRES)
        if err:
            return err
        return servir_gzip(*trouve)

    @app.get("/api/vehicules")
    def vehicules():
        """Les véhicules vus d'un détecteur (`detecteur=`), demandés par la
        page dans l'ordre que /api/sante lui donne, du rapide au lent : elle
        les réunit à mesure. Sans le paramètre, ou avec un détecteur que le
        service n'a pas : 400."""
        if not cache.lire_vehicules:
            return sans_detecteur(detecteur=None, vehicules=[])
        detecteur = request.args.get("detecteur")
        if not detecteur:
            return erreur(400, "Paramètre detecteur attendu : "
                          f"{', '.join(cache.lire_vehicules.detecteurs)}.")
        trouve, err = dossier_scene(couche=COUCHE_VEHICULES, detecteur=detecteur)
        if err:
            return err
        return servir_gzip(*trouve)

    @app.get("/api/panneaux")
    def panneaux():
        """Les panneaux solaires du registre OpenPVMapper, demandés par la
        page une fois la scène affichée. Sans registre, la réponse le dit
        (`actif: false`) : ce n'est pas une erreur."""
        if not cache.lire_panneaux:
            reponse = jsonify({"actif": False, "panneaux": []})
            reponse.headers["Cache-Control"] = "no-store"
            return reponse
        dossier, err = dossier_scene(couche=NOM_PANNEAUX)
        if err:
            return err
        return servir_gzip(dossier, NOM_PANNEAUX)

    @app.get("/api/enp")
    def enp():
        """Les espaces naturels protégés (INPN), demandés par la page une fois
        la scène affichée. `null` quand l'emprise n'en a pas."""
        dossier, err = dossier_scene(couche=NOM_ENP)
        if err:
            return err
        return servir_gzip(dossier, NOM_ENP)

    @app.get("/api/zones_humides")
    def zones_humides():
        """Les zones humides BDZH, demandées par la page une fois la scène
        affichée. `actif: false` si la base n'est pas configurée."""
        if not cache.lire_zones_humides:
            reponse = jsonify({"actif": False, "zones": []})
            reponse.headers["Cache-Control"] = "no-store"
            return reponse
        dossier, err = dossier_scene(couche=NOM_ZONES_HUMIDES)
        if err:
            return err
        return servir_gzip(dossier, NOM_ZONES_HUMIDES)

    @app.get("/admin/zones-humides")
    def admin_zones_humides():
        """Interface d'administration pour la mise à jour de la BDZH."""
        return send_from_directory(
            os.path.join(ICI, "static"), "admin-bdzh.html"
        )

    @app.post("/api/admin/bdzh")
    def admin_bdzh():
        """Import d'un GeoJSON BDZH : vérifie le rôle administrateur dans
        Trimble Connect, construit le SQLite, remplace le lecteur en mémoire."""
        import gzip
        import io
        import tempfile

        from .zones_humides import preparer, Lecteur

        projet = request.args.get("projet", "").strip()
        if not projet:
            return erreur(400, "Paramètre `projet` requis.")
        jeton = (request.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
        if not jeton:
            return erreur(401, "En-tête Authorization manquant.")
        if "fichier" not in request.files:
            return erreur(400, "Fichier GeoJSON manquant (champ `fichier`).")

        # Vérification du rôle administrateur dans Trimble Connect
        origine_tc = None
        for origine in ORIGINES_CONNECT:
            try:
                r = requests.get(
                    f"{origine}/tc/api/2.0/projects/{projet}/members",
                    headers={"Authorization": f"Bearer {jeton}"},
                    timeout=10,
                )
                if r.status_code == 200:
                    origine_tc = origine
                    membres = _donnees(r)
                    break
                if r.status_code in (401, 403):
                    return erreur(r.status_code,
                                  "Jeton refusé ou droits insuffisants sur ce projet.")
            except requests.RequestException:
                continue
        if origine_tc is None:
            return erreur(502, "Impossible de joindre l'API Trimble Connect.")

        # Chercher l'utilisateur courant et vérifier son rôle
        # L'API /me retourne l'utilisateur authentifié
        try:
            r_me = requests.get(
                f"{origine_tc}/tc/api/2.0/users/me",
                headers={"Authorization": f"Bearer {jeton}"},
                timeout=10,
            )
            r_me.raise_for_status()
            moi = _donnees(r_me)
            mon_id = moi.get("userId") or moi.get("id")
        except requests.RequestException as exc:
            return erreur(502, f"Impossible de lire le profil utilisateur : {exc}")

        est_admin = False
        if isinstance(membres, list):
            for m in membres:
                uid = m.get("userId") or m.get("id")
                if uid and str(uid) == str(mon_id):
                    est_admin = (m.get("role") or "").lower() == "administrator"
                    break
        if not est_admin:
            return erreur(403, "Vous n'êtes pas administrateur de ce projet Trimble Connect.")

        # Lecture du fichier GeoJSON (plain ou .gz)
        fichier = request.files["fichier"]
        try:
            donnees = fichier.read()
            if fichier.filename and fichier.filename.endswith(".gz"):
                donnees = gzip.decompress(donnees)
            collection = json.loads(donnees.decode("utf-8"))
        except Exception as exc:
            return erreur(400, f"Impossible de lire le GeoJSON : {exc}")
        if collection.get("type") != "FeatureCollection":
            return erreur(400, "Le fichier doit être un GeoJSON FeatureCollection.")

        # Construction du SQLite dans un fichier temporaire puis remplacement atomique
        try:
            fd, tmp = tempfile.mkstemp(suffix=".sqlite",
                                       dir=os.path.dirname(bdzh))
            os.close(fd)
            n = preparer(collection, tmp)
            os.replace(tmp, bdzh)
        except Exception as exc:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            return erreur(500, f"Erreur lors de la construction de la base : {exc}")

        # Mise à jour du lecteur en mémoire
        nouveau_lecteur = Lecteur(bdzh)
        cache.lire_zones_humides = nouveau_lecteur
        # Invalider le cache de la couche pour forcer le recalcul
        import glob as _glob
        for f in _glob.glob(os.path.join(cache.dossier, "**", f"*{NOM_ZONES_HUMIDES}"),
                            recursive=True):
            try:
                os.unlink(f)
            except OSError:
                pass

        reponse = jsonify({"ok": True, "zones": n})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.get("/api/georisques/<couche>")
    def georisques(couche):
        """Les couches de Géorisques : `inondations`, les surfaces inondables
        des TRI, demandées une fois la scène affichée. `null` quand l'emprise
        n'en a pas."""
        if couche not in COUCHES_GEORISQUES:
            return erreur(404, f"Couche inconnue : {couche}. Couches : "
                          f"{', '.join(COUCHES_GEORISQUES)}.")
        dossier, err = dossier_scene(georisques=couche)
        if err:
            return err
        return servir_gzip(dossier, COUCHES_GEORISQUES[couche][0])

    @app.get("/api/dpe")
    def dpe():
        """Les DPE de l'ADEME autour du point, rattachés aux bâtiments :
        demandés par la page au clic sur leur bouton, jamais d'office."""
        dossier, err = dossier_scene(couche=NOM_DPE)
        if err:
            return err
        return servir_gzip(dossier, NOM_DPE)

    @app.get("/api/bornes")
    def bornes():
        """Les bornes de recharge autour du point, réunies par station : au
        clic, comme les DPE."""
        dossier, err = dossier_scene(couche=NOM_BORNES)
        if err:
            return err
        return servir_gzip(dossier, NOM_BORNES)

    @app.get("/api/ortho")
    def ortho():
        dossier, err = dossier_scene()
        if err:
            return err
        # Revalidée comme la scène (servir_gzip) : send_from_directory donne
        # déjà son validateur, tiré de l'instant d'écriture du fichier.
        reponse = send_from_directory(dossier, NOM_ORTHO, mimetype="image/jpeg")
        reponse.headers["Cache-Control"] = "no-cache"
        return reponse

    @app.post("/api/reconstruire")
    def reconstruire():
        """Le bouton « Reconstruire la scène » de la page : la scène et ses
        couches sont mises de côté, et la page, rechargée, les reconstruit
        d'après les données de l'IGN du moment (Cache.reconstruire)."""
        try:
            p = point()
        except HorsEmprise as exc:
            return erreur(422, str(exc))
        except ValueError as exc:
            return erreur(400, str(exc))
        *p, zone = p
        try:
            refus = refus_quota(*p, zone, reconstruction=True)
            if refus:
                return refus
            cache.reconstruire(*p, zone=zone)
            if quota:
                quota.attente(request.remote_addr, (*point_normalise(*p), zone))
        except HorsEmprise as exc:
            return erreur(422, str(exc))
        except ReconstructionRefusee as exc:
            return erreur(exc.code, f"Reconstruction refusée : {exc}.")
        reponse = jsonify({"etat": "a_reconstruire"})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse, 202

    @app.get("/api/connect/dossiers")
    def connect_dossiers():
        """Les sous-dossiers d'un dossier du projet Trimble Connect.

        `parent` : identifiant du dossier ; absent, la racine du projet. Même
        jeton, même règle que le dépôt : il passe ici sans être gardé.
        """
        jeton = (request.headers.get("Authorization") or "").strip()
        if len(jeton) < 20:
            return erreur(401, "Jeton Trimble Connect manquant.")
        if not jeton.lower().startswith("bearer "):
            jeton = f"Bearer {jeton}"
        projet = request.args.get("projet", "").strip()
        parent = request.args.get("parent", "").strip()
        if not all(v and len(v) <= 64 and all(c.isalnum() or c in "-_" for c in v)
                   for v in ([projet] + ([parent] if parent else []))):
            return erreur(400, "Projet ou dossier Trimble Connect invalide.")
        try:
            entetes = {"Authorization": jeton, "Accept": "application/json"}
            dossiers = lister_dossiers(requests.Session(), entetes, projet, parent)
        except DepotRefuse as exc:
            return erreur(exc.code, str(exc))
        except (requests.RequestException, KeyError, ValueError) as exc:
            app.logger.warning("Liste des dossiers Connect impossible (%s) : %s", projet, exc)
            return erreur(503, "Trimble Connect n'a pas répondu.")
        reponse = jsonify({"dossiers": dossiers})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.post("/api/connect/fichier")
    def connect_fichier():
        """Le fichier exporté, déposé dans le projet Trimble Connect.

        Le panneau de l'extension confie son jeton d'accès à la page, qui le
        passe ici : l'envoi part du serveur, l'API de Connect n'ouvrant pas
        ses en-têtes CORS à l'origine de la page. Le jeton ne sert qu'à ce
        dépôt et n'est ni gardé ni journalisé. Le paramètre `dossier`
        (« /10_REFERENCES/13_DONNEES_ENTREES ») choisit le dossier d'accueil ;
        absent, le fichier va à la racine du projet.
        """
        jeton = (request.headers.get("Authorization") or "").strip()
        if len(jeton) < 20:
            return erreur(401, "Jeton Trimble Connect manquant.")
        if not jeton.lower().startswith("bearer "):
            jeton = f"Bearer {jeton}"
        projet = request.args.get("projet", "").strip()
        if not projet or len(projet) > 64 or not all(
                c.isalnum() or c in "-_" for c in projet):
            return erreur(400, "Projet Trimble Connect manquant ou invalide.")

        dossier = request.args.get("dossier", "").strip()
        if len(dossier) > 512 or any(c in dossier for c in "\r\n\0"):
            return erreur(400, "Dossier Trimble Connect invalide.")
        nom = os.path.basename(request.args.get("nom", "").strip())
        if os.path.splitext(nom)[1].lower() not in EXTENSIONS_DEPOT:
            return erreur(400, "Seuls les fichiers .ifc et .gml se déposent dans le projet.")
        if request.content_length and request.content_length > TAILLE_MAX_DEPOT:
            return erreur(413, "Fichier trop gros pour le dépôt (64 Mo au plus).")
        donnees = request.get_data(cache=False)
        if not donnees:
            return erreur(400, "Fichier vide.")
        if len(donnees) > TAILLE_MAX_DEPOT:
            return erreur(413, "Fichier trop gros pour le dépôt (64 Mo au plus).")
        try:
            if dossier:
                depose = deposer_dans_projet_specifique(jeton, projet, nom, donnees, dossier)
            else:
                depose = deposer_dans_projet(jeton, projet, nom, donnees)
        except DepotRefuse as exc:
            app.logger.warning("Dépôt Connect refusé (%s) : %s", projet, exc)
            return erreur(exc.code, str(exc))
        except (requests.RequestException, KeyError, ValueError) as exc:
            app.logger.warning("Dépôt Connect impossible (%s) : %s", projet, exc)
            return erreur(503, "Trimble Connect n'a pas répondu.")
        reponse = jsonify(depose)
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.get("/api/avancement")
    def avancement():
        """Pour la page qui attend sa scène : jamais mis en cache, il change
        d'une seconde à l'autre."""
        try:
            p = point()
        except HorsEmprise as exc:
            return erreur(422, str(exc))
        except ValueError as exc:
            return erreur(400, str(exc))
        try:
            reponse = jsonify(cache.avancement(*p))
        except HorsEmprise as exc:
            return erreur(422, str(exc))
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.get("/api/tuile/<couche>/<int:z>/<int:x>/<int:y>")
    def tuile(couche, z, x, y):
        """Une tuile WMTS de l'IGN (vue3d/tuiles.py) : du stock, sinon une
        redirection vers l'IGN ; avec `relire`, après un refus au
        navigateur, lue ici et gardée."""
        if not valide(couche, z, x, y):
            return erreur(404, "Tuile hors de ce que la page demande : couche, zoom ou position.")
        stock.purger_si_du()
        chemin = stock.present(couche, z, x, y)
        if chemin is None:
            if stock.absente(couche, z, x, y):
                reponse, code = erreur(404, "L'IGN n'a pas d'image pour cette tuile.")
                reponse.headers["Cache-Control"] = "no-store"
                return reponse, code
            if "relire" not in request.args:
                # Pas gardée par le navigateur : la tuile peut entrer au
                # stock, et la page doit alors la recevoir d'ici.
                reponse = redirect(url_ign(couche, z, x, y), 302)
                reponse.headers["Cache-Control"] = "no-store"
                return reponse
            if quota_tuiles and quota_tuiles.attente(request.remote_addr, (couche, z, x, y)):
                app.logger.warning("Quota de %d tuiles relues par heure atteint pour %s",
                                   quota_tuiles.par_heure, request.remote_addr)
                reponse, code = erreur(429, "Trop de tuiles relues pour ce visiteur.")
                reponse.headers["Retry-After"] = "600"
                return reponse, code
            try:
                chemin = stock.relire(couche, z, x, y)
            except TuileAbsente:
                reponse, code = erreur(404, "L'IGN n'a pas d'image pour cette tuile.")
                reponse.headers["Cache-Control"] = "no-store"
                return reponse, code
            except TuilesOccupees:
                reponse, code = erreur(503, "Le serveur relit déjà d'autres tuiles.")
                reponse.headers["Retry-After"] = "2"
                return reponse, code
            except (TuileIllisible, requests.RequestException) as exc:
                app.logger.warning("Tuile %s %d/%d/%d illisible à l'IGN : %s", couche, z, x, y, exc)
                return erreur(503, "Tuile illisible à l'IGN pour l'instant.")
        reponse = send_file(chemin, mimetype=COUCHES[couche][1], conditional=True)
        # Le délai que l'IGN donne lui-même à ses tuiles.
        reponse.headers["Cache-Control"] = "public, max-age=1814400"
        return reponse

    @app.get("/api/sources")
    def sources():
        """Le catalogue des sources, pour la fenêtre « Données » de la page :
        provenance, licence, version, et ce que ce service sait servir. Jamais
        gardé : le service peut être relancé avec un détecteur ou un registre."""
        reponse = jsonify({"sources": catalogue(cache.lire_vehicules, cache.lire_panneaux,
                                                cache.lire_zones_humides)})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    @app.get("/api/sante")
    def sante():
        """Contrôle de vie, et ce que le service sait détecter sur
        l'orthophoto : la page y lit les détecteurs à demander, dans
        l'ordre."""
        lecteur = cache.lire_vehicules
        reponse = jsonify({"ok": True, "vehicules": {
            "mode": lecteur.mode if lecteur else MODE_PAR_DEFAUT,
            "detecteurs": list(lecteur.detecteurs) if lecteur else []},
            "panneaux": {"actif": bool(cache.lire_panneaux),
                         "source": REGISTRE_LICENCE if cache.lire_panneaux else None},
            # Ce que le service construit : la page prévient avant le refus.
            "limites": {"aire_max_km2": aire_max_m2() / 1e6,
                        "aire_avertissement_km2": aire_avertissement_m2() / 1e6}})
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    return app


# Les toitures se calculent sur un bassin de processus (vue3d/toits.py), que
# le service autorise : gunicorn et flask gardent leur script principal, que
# chaque processus du bassin réexécute. Il naît dès maintenant, dans un fil à
# part, et non à la première scène, qui le trouve prêt. Sauf dans le
# processus qui surveille les fichiers sous `flask run --debug` : le
# rechargeur de werkzeug y importe aussi ce module, sans jamais y servir de
# scène, et un second bassin y naissait (22 processus au lieu de 11,
# constaté le 2 octobre 2026). Le processus qui sert porte WERKZEUG_RUN_MAIN.
autoriser_bassin(chauffer=not (os.environ.get("FLASK_DEBUG") == "1"
                               and "WERKZEUG_RUN_MAIN" not in os.environ))

# Le détecteur de VUE3D_VEHICULES et le registre de VUE3D_PANNEAUX sont
# chargés ici, une fois : demandés sans leur réseau ou leur base, ils
# arrêtent le démarrage, avec la commande qui les produit. Sur deux lignes :
# une trace d'erreur sur la ligne commune laissait croire que les panneaux
# étaient en cause quand c'était le réseau des véhicules qui manquait.
lire_vehicules = lecteur_vehicules()
lire_panneaux = lecteur_panneaux()
app = creer_app(lire_vehicules=lire_vehicules, lire_panneaux=lire_panneaux)
