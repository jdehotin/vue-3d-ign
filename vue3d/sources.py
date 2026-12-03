"""Le catalogue des sources de données, lu par la fenêtre « Données » de la page.

Une source est une unité de lecture : ce que le service va chercher d'un
coup, chez un fournisseur, sous une licence. Elle porte une ou plusieurs
couches d'affichage (les boutons de la page) : les emprises BD TOPO, une
seule lecture, donnent les aérodromes, les postes et les haies.

Le catalogue dit la provenance (fournisseur, licence, lien) et ce que le
service sait servir (`disponible`) ; la page garde le branchement des
couches, et l'utilisateur ce qu'il veut charger. La provenance est écrite ici
une fois, au lieu d'être répétée dans chaque infobulle : c'est elle que les
sources de Géorisques et celles de l'utilisateur viendront compléter.

Trois modes, ceux que la page connaissait déjà :
- `scene` : dans la scène, qui est complète ou n'existe pas. Ses couches se
  masquent, elles ne se désactivent pas.
- `apres-scene` : une couche à part, demandée une fois la scène affichée,
  avec son fichier de cache et sa version. L'utilisateur peut ne pas la
  charger du tout.
- `au-clic` : lue à la demande de l'utilisateur seulement, et datée.
"""

from .bornes import BORNES_VERSION
from .cadastre import CADASTRE_VERSION
from .lignes_sncf import LIGNES_SNCF_VERSION
from .dpe import DPE_VERSION
from .emprises import EMPRISES_VERSION
from .enp import ENP_VERSION
from .georisques import GEORISQUES_VERSION
from .nuage import NUAGE_VERSION
from .ouvrages import OUVRAGES_VERSION
from .panneaux import PANNEAUX_VERSION
from .postes_enedis import POSTES_ENEDIS_VERSION
from .reseaux import RESEAUX_VERSION
from .scene import SCENE_VERSION
from .vehicules import VEHICULES_VERSION
from .zones_humides import ZONES_HUMIDES_VERSION

LICENCE_OUVERTE = "Licence Ouverte 2.0"
GEOSERVICES = "https://geoservices.ign.fr/"

# L'ordre est celui de la fenêtre : par thème, du socle au détail.
SOURCES = (
    {"id": "scene", "libelle": "Scène IGN", "theme": "Socle",
     "mode": "scene", "version": SCENE_VERSION,
     "fournisseur": "IGN — BD TOPO, LiDAR HD, RGE ALTI, BD Forêt, orthophotos",
     "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Bâtiments, toits, relief, végétation, eau, routes, lignes "
                    "haute tension et constructions ponctuelles."},
    {"id": "nuage", "libelle": "Nuage de points LiDAR HD", "theme": "Socle",
     "mode": "apres-scene", "version": NUAGE_VERSION,
     "fournisseur": "IGN — LiDAR HD (dalles COPC)", "licence": LICENCE_OUVERTE,
     "lien": "https://geoservices.ign.fr/lidarhd",
     "description": "Le bâti en points ; les ouvrages ajourés y sont toujours. "
                    "Lu en deux temps : le carré proche, puis la zone entière."},
    {"id": "monuments", "libelle": "Monuments 3D", "theme": "Bâti",
     "mode": "apres-scene", "version": None,
     "fournisseur": "Contributeurs OpenStreetMap (building:part)", "licence": "ODbL",
     "lien": "https://www.openstreetmap.org/copyright",
     "description": "Parties de bâtiments modélisées dans OpenStreetMap, là où "
                    "elles sont plus riches que la BD TOPO."},
    {"id": "ouvrages", "libelle": "Ouvrages", "theme": "Bâti",
     "mode": "apres-scene", "version": OUVRAGES_VERSION,
     "fournisseur": "IGN — BD TOPO", "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Murs, ponts, terrains de sport, voies ferrées et tramways."},
    {"id": "emprises", "libelle": "Emprises", "theme": "Territoire",
     "mode": "apres-scene", "version": EMPRISES_VERSION,
     "fournisseur": "IGN — BD TOPO", "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Aérodromes et leurs pistes, postes de transformation, haies."},
    {"id": "reseaux", "libelle": "Canalisations", "theme": "Réseaux et énergie",
     "mode": "apres-scene", "version": RESEAUX_VERSION,
     "fournisseur": "IGN — BD TOPO", "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Eau, assainissement, gaz, électricité, chaleur, "
                    "télécommunications, drapés sur le relief."},
    {"id": "postes_enedis", "libelle": "Postes HTA/BT", "theme": "Réseaux et énergie",
     "mode": "apres-scene", "version": POSTES_ENEDIS_VERSION,
     "fournisseur": "Enedis — open data", "licence": LICENCE_OUVERTE,
     "lien": "https://opendata.enedis.fr/explore/dataset/poste-electrique/information/",
     "description": "Postes de transformation du réseau de distribution."},
    {"id": "panneaux", "libelle": "Panneaux solaires", "theme": "Réseaux et énergie",
     "mode": "apres-scene", "version": PANNEAUX_VERSION,
     "fournisseur": "OpenPVMapper (G. Kasmi)", "licence": "CC-BY 4.0",
     "lien": "https://doi.org/10.5281/zenodo.19188878",
     "description": "Registre des installations photovoltaïques."},
    {"id": "dpe", "libelle": "DPE", "theme": "Réseaux et énergie",
     "mode": "au-clic", "version": DPE_VERSION,
     "fournisseur": "ADEME", "licence": LICENCE_OUVERTE,
     "lien": "https://data.ademe.fr/datasets/dpe03existant",
     "description": "Diagnostics de performance énergétique, rattachés aux bâtiments."},
    {"id": "inondations", "libelle": "Surfaces inondables (TRI)", "theme": "Risques",
     "mode": "apres-scene", "version": GEORISQUES_VERSION,
     "fournisseur": "Géorisques — directive inondation, rapportage 2020",
     "licence": LICENCE_OUVERTE, "lien": "https://www.georisques.gouv.fr/risques/inondations",
     "description": "Débordement de cours d'eau, ruissellement et submersion marine, "
                    "par scénario (fréquent, moyen, rare), dans les territoires à "
                    "risque important d'inondation."},
    {"id": "enp", "libelle": "Espaces naturels protégés", "theme": "Environnement",
     "mode": "apres-scene", "version": ENP_VERSION,
     "fournisseur": "MNHN/INPN — WFS ENP métropole",
     "licence": LICENCE_OUVERTE,
     "lien": "https://inpn.mnhn.fr/telechargement/cartes-et-information-geographique",
     "description": "Parcs nationaux et régionaux, réserves naturelles, Natura 2000 "
                    "(ZSC et ZPS), arrêtés de protection de biotope, ZNIEFF types 1 "
                    "et 2, zones Ramsar."},
    {"id": "zones_humides", "libelle": "Zones humides", "theme": "Environnement",
     "mode": "apres-scene", "version": ZONES_HUMIDES_VERSION,
     "fournisseur": "IGN — BCAE (Géoplateforme)",
     "licence": LICENCE_OUVERTE,
     "lien": "https://geoservices.ign.fr/",
     "description": "Zones humides effectives et tourbières déclarées au titre des BCAE "
                    "(Bonnes Conditions Agro-Environnementales), Géoplateforme IGN."},
    {"id": "cadastre", "libelle": "Parcelles cadastrales", "theme": "Territoire",
     "mode": "apres-scene", "version": CADASTRE_VERSION,
     "fournisseur": "IGN — Parcellaire Express (Géoplateforme)",
     "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Parcelles cadastrales issues du Parcellaire Express IGN, "
                    "avec section, numéro et superficie cadastrale."},
    {"id": "lignes_sncf", "libelle": "Lignes ferroviaires", "theme": "Transport",
     "mode": "apres-scene", "version": LIGNES_SNCF_VERSION,
     "fournisseur": "SNCF Open Data — Formes des lignes du RFN",
     "licence": "ODbL", "lien": "https://ressources.data.sncf.com/explore/dataset/formes-des-lignes-du-rfn/",
     "description": "Tronçons de lignes du Réseau Ferré National (RFN) : code, statut "
                    "(Exploitée, Neutralisée…) et tracé géographique."},
    {"id": "detections", "libelle": "Lus sur l'orthophoto", "theme": "Mobilité",
     "mode": "apres-scene", "version": VEHICULES_VERSION,
     "fournisseur": "Orthophoto IGN, détection RTMDet-R ou YOLO11-OBB",
     "licence": LICENCE_OUVERTE, "lien": GEOSERVICES,
     "description": "Véhicules, piscines et bateaux, le jour de la prise de vue."},
    {"id": "bornes", "libelle": "Bornes de recharge", "theme": "Mobilité",
     "mode": "au-clic", "version": BORNES_VERSION,
     "fournisseur": "Base nationale des IRVE (data.gouv.fr)", "licence": LICENCE_OUVERTE,
     "lien": "https://www.data.gouv.fr/fr/datasets/5448d3e0c751df01f85d0572/",
     "description": "Bornes de recharge réunies par station."},
)


def catalogue(lire_vehicules=None, lire_panneaux=None):
    """Les sources, et pour chacune si ce service sait la servir.

    Les détections demandent un détecteur (VUE3D_VEHICULES), les panneaux un
    registre (VUE3D_PANNEAUX), les zones humides une base BDZH (VUE3D_BDZH ou
    /admin/zones-humides). Les autres sont toujours servies.
    """
    disponibles = {
        "detections": bool(lire_vehicules and lire_vehicules.detecteurs),
        "panneaux": bool(lire_panneaux),
    }
    return [dict(source, disponible=disponibles.get(source["id"], True))
            for source in SOURCES]
