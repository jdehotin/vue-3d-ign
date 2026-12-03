# Journal des changements

Le projet n'a pas de versions numérotées : ce qui tient lieu de version est le
**format de la scène** (`SCENE_VERSION` dans `vue3d/scene.py`). L'incrémenter
invalide tout le cache — chaque lieu est reconstruit à sa première ouverture —
et c'est donc à lui que ce journal s'accroche. Les changements qui ne touchent
pas la scène (page, outils, documentation) sont rangés sous la version en
cours à leur date.

Les plus récents en premier. Les chiffres cités sont ceux mesurés au moment du
changement, sur des lieux publics ; le détail et la méthode sont dans les
messages de commit et dans les commentaires des modules.

## Scène v16 — 26 octobre 2026

- **Couche Lignes SNCF** (3 décembre 2026) : tronçons du Réseau Ferré National
  (RFN) depuis l'open data SNCF (`formes-des-lignes-du-rfn`, API ODS v2.1).
  Couche à part (`NOM_LIGNES_SNCF`, route `/api/lignes_sncf`), rubans (3 m)
  drapés sur le relief, colorés par statut (bordeaux pour les exploitées, gris
  pour les neutralisées). Code ligne et statut en infobulle au clic. Filtre par
  distance autour du centre de la scène + découpe shapely à l'emprise exacte.
  Présente dans l'AFFICHAGE par défaut. Licence ODbL.

- **Couche Cadastre** (3 décembre 2026) : parcelles cadastrales issues du WFS
  Parcellaire Express de la Géoplateforme IGN
  (`CADASTRALPARCELS.PARCELLAIRE_EXPRESS:parcelle`). Couche à part
  (`NOM_CADASTRE`, route `/api/cadastre`), contours drapés sur le relief en
  ambre, numéro de parcelle (section + numéro) et superficie cadastrale en
  infobulle au clic. Sondage COUNT=1 + plafond 2 000 objets. Présente dans
  l'AFFICHAGE par défaut, exportable en IFC et CityGML (genre `parcelle` →
  `IFCGEOGRAPHICELEMENT`).



- **Couche Gaz, Espaces naturels protégés (ENP) et Zones humides** (2 décembre
  2026) : trois nouvelles couches à part, visibles dans la vue 3D, la fenêtre
  des couches et l'export IFC.
  - **Gaz** : les canalisations de gaz déjà présentes dans `/api/reseaux`
    (BD TOPO, `nature='Gaz'`) sont séparées côté page dans un groupe distinct
    (`groupeGaz`, `#t-gaz`, `#x-gaz`, couche d'export `gaz`). Aucun changement
    serveur ; le genre IFC est `reseau_gaz` → `IFCGEOGRAPHICELEMENT`.
  - **Espaces naturels protégés** (`vue3d/enp.py`) : 11 types INPN lus en
    parallèle depuis le WFS Carmen (ws.carmencarto.fr, Licence Ouverte 2.0) —
    parcs nationaux, parcs régionaux, réserves, Natura 2000, APB, ZNIEFF 1 et
    2, Ramsar. Un `400` pour un type inconnu est silencieux. Couche à part
    (`NOM_ENP`, route `/api/enp`), aplats drapés sur le relief, colorés par
    type. Genre IFC : `enp` → `IFCGEOGRAPHICELEMENT`.
  - **Zones humides** (`vue3d/zones_humides.py`) : remplacé la BD Zones Humides
    SQLite (OFB/IGN) par le WFS BCAE de la Géoplateforme IGN
    (`TOURBIERES_ZONES-HUMIDES.BCAE:bcae`). La couche est toujours disponible,
    sans configuration ; deux types : « zone humide effective » (bleu foncé)
    et « tourbière » (brun). Chaque scène fait un sondage COUNT=1 pour connaître
    le total avant de tout lire (plafonné à 2 000 objets). Le mécanisme
    d'import SQLite (`/admin/zones-humides`, `POST /api/admin/bdzh`) est
    supprimé. Genre IFC : `zone_humide` → `IFCGEOGRAPHICELEMENT`.
  - Registre des sources (`sources.py`) mis à jour : entrées ENP et zones
    humides dans le thème « Environnement ».



- **Postes HTA/BT gardés dans le contour** (25 novembre 2026) : en zone
  dessinée (`?poly=`), la couche Enedis dessinait et exportait tous les
  postes que l'API rendait pour la boîte englobante, hors contour compris ;
  ils sont désormais gardés dans l'emprise et dans le contour, comme les
  bornes. La couche passe en version 2 (`postes-enedis-v2.json.gz`) : les
  couches écrites avant sont relues, pas les scènes.
- **Modules des couches retirées supprimés** (25 novembre 2026) :
  `foret.py`, `rpg.py`, `chemins.py` et `dvf.py` (avec `tests/test_dvf.py`)
  n'étaient plus appelés depuis le retrait de leurs couches le 21 novembre.
  Contrairement à ce que disait cette entrée-là, `foret.py` ne servait pas
  aux houppiers : la BD Forêt de la scène est lue par `couches.py`
  (`COUCHE_FORET`), qui reste. README et CLAUDE.md ne décrivent plus DVF ;
  `/api/reseaux` et `/api/postes_enedis` y sont documentées.
  `outils/essai-navigateur.mjs` ne clique plus `#t-dvf`, bouton disparu, qui
  faisait échouer l'essai. Nouveaux tests sans réseau : `test_reseaux.py`,
  `test_postes_enedis.py` (pagination, plafond, reprise, contour) et
  `test_sources.py`.

- **Plus d'archive vers Trimble Connect** (24 novembre 2026) : le zip est
  réservé au téléchargement et à l'enregistrement local. Vers le projet, les
  fichiers des couches et l'image du relief texturé sont déposés tels quels,
  un par un ; en un seul fichier avec l'orthophoto sur le terrain, le modèle
  et son image partent aussi séparément, là où une archive partait jusqu'ici.
  Vérifié à Gordes avec un jeton factice et les dépôts interceptés : 4 IFC et
  1 JPEG par couche, 1 IFC et 1 JPEG en un seul fichier, aucun zip.
- **Export par couche** (24 novembre 2026) : l'IFC et le CityGML se
  découpent désormais en un fichier par couche de données — relief,
  bâtiments, monuments OSM, arbres, masses, routes, hydrographie, ouvrages,
  lignes HT, aérodromes, postes, haies, réseaux, panneaux, postes HTA/BT,
  zones inondables —, comprimés ensemble dans une archive zip, l'orthophoto
  du relief texturé à côté. Les fichiers partagent origine, projection et
  ancrage et se superposent ; chacun a son projet et son site. Vers Trimble
  Connect, chaque fichier est déposé à part. « Un seul fichier », dans la
  fenêtre d'export, rend l'export d'avant. Vérifié à Gordes (zone de 350 m) :
  4 IFC complets, 0,9 Mo comprimés pour 3,2 Mo, la somme exacte de l'IFC
  unique ; 4 CityGML valides, 1,3 Mo pour 22,6 Mo. `outils/verifier-export.mjs`
  contrôle le découpage : chaque genre a sa couche, chaque élément un seul
  fichier, chaque fichier son projet. `outils/essai-navigateur.mjs` choisit
  « Un seul fichier » avant ses exports.
- **Risques réduits aux surfaces inondables des TRI** (24 novembre 2026) : le
  zonage des obligations légales de débroussaillement, les cavités
  souterraines et la fiche « Risques de la commune » (AZI, PAPI, arrêtés
  CatNat, sans géométrie) sont retirés de la page, de l'export, du catalogue
  et du service (`/api/georisques/old`, `cavites` et `commune` répondent 404).
  Restent les surfaces inondables, drapées sur le relief et exportées en IFC
  et CityGML. Une préférence « éteinte » d'une source retirée n'est plus
  comptée dans la fenêtre « Données ».
- **Mes sources** (24 novembre 2026) : la fenêtre « Données et couches »
  accepte les données de l'utilisateur — fichiers GeoJSON, KML, GPX et CSV,
  adresses GeoJSON, WFS et OGC API Features. Elles vivent dans le navigateur
  (IndexedDB) et ne passent jamais par le serveur ; une adresse est lue par
  le navigateur, sous réserve de CORS. La projection est reconnue d'après les
  coordonnées (degrés, y compris écrits en (lat, lon), Lambert-93, CC42 à
  CC50, UTM 30 à 32, Web Mercator) ou choisie ; chaque source est découpée
  exactement au contour ou à l'emprise, puis posée en aplats drapés, rubans de
  1,5 m ou épingles de 15 m, avec couleur, opacité, infobulle de ses
  propriétés et mention aux crédits. Vérifié à Gordes : KML, GPX, CSV (un
  point hors scène écarté), GeoJSON en Lambert-93 sans `crs`, et le WFS
  `BDTOPO_V3:zone_d_activite_ou_d_interet` de la Géoplateforme lu depuis le
  navigateur (14 zones sur l'emprise, 6 dans un contour triangulaire).
  `outils/verifier-sources.mjs` vérifie la lecture, la projection (aller-retour
  à 1e-7°) et le découpage (aires exactes sous un contour concave). Pas
  encore dans l'export IFC et CityGML.
- **Les risques dans l'export IFC et CityGML** (24 novembre 2026) : trois
  interrupteurs de plus, « Zones inondables », « Débroussaillement » et
  « Cavités », éteints quand la scène ne porte pas la couche. Les zonages
  partent des triangles de la vue, redrapés sans exagération au même décalage,
  une entité par surface : `IfcGeographicElement` « Zone inondable » ou « Zone
  de débroussaillement » en IFC, `GenericCityObject` en CityGML, avec le type,
  le scénario, le TRI, l'arrêté, le lien de la préfecture et la date de
  lecture ; le zonage OLD y est dit informatif. Une cavité exporte l'épingle
  de la vue, en symbole et non en forme (`HauteurSymbole`, 30 m). Vérifié à
  Avignon (6 surfaces inondables sur 6), à Gordes (6 zones OLD sur 6) et à
  Arras (9 cavités sur 9, posées entre 70 et 73 m). Corrigé au passage : l'IFC
  d'une scène portant des canalisations ou des panneaux solaires échouait, faute
  d'entité IFC pour leur genre. `outils/verifier-export.mjs` vérifie
  désormais que chaque genre et chaque style de la page ont leur entité et
  leur teinte.
- **Risques de Géorisques** (24 novembre 2026), dans un nouveau thème
  « Risques » de la fenêtre « Données ». Trois couches à part, drapées sur le
  relief : les **zones inondables** des TRI (débordement, ruissellement,
  submersion ; scénarios fréquent, moyen, moyen avec changement climatique,
  rare), le **zonage des obligations légales de débroussaillement** (massifs
  exposés aux feux de forêt et bandes de 200 m, IGN pour le MASA) et les
  **cavités souterraines** de BDCavité, en épingles de 30 m au-dessus des
  toits. Au clic, la fiche **« Risques de la commune »** : atlas des zones
  inondables, TRI, PAPI, inondations reconnues catastrophe naturelle et
  obligation de débroussaillement au point. Mesuré à Avignon (12 surfaces
  inondables du Rhône, 18 arrêtés d'inondation sur 24), à Gordes (bande OLD,
  arrêté du 22 octobre 2025) et à Arras (34 cavités sur 1 km²). L'AZI, les PAPI
  et l'historique ne sont servis par aucun service national en géométrie ; la
  base des inondations historiques n'est pas dans l'API : la fiche donne à sa
  place les arrêtés CatNat. Ces couches ne sont jamais lues d'avance par le
  serveur : éteintes dans la fenêtre, elles ne coûtent aucune requête. Les
  épingles de la fenêtre sont désormais gardées en écarts aux défauts, pour
  qu'une couche nouvelle arrive au panneau. Pas encore dans l'export IFC et
  CityGML.

- **Fenêtre « Données et couches »** (24 novembre 2026), ouverte depuis le
  panneau. Chaque source y dit son fournisseur, sa licence, sa version et son
  état (chargée, rien ici, en échec, éteinte, non servie par ce service), lus
  dans le nouveau catalogue `/api/sources` (`vue3d/sources.py`). Une couche à
  part peut ne pas être chargée : éteinte, elle ne coûte plus aucune requête,
  pas même anticipée. Chaque couche s'affiche ou se masque, et ★ la garde dans
  le panneau : il passe de 28 boutons à 14 par défaut, les autres restant à un
  clic dans la fenêtre. Les choix sont gardés dans le navigateur
  (`localStorage`), « Réglages d'origine » les efface. La scène n'est pas
  touchée.

- **Réseaux souterrains et postes HTA/BT de nouveau servis** (24 novembre
  2026) : `/api/reseaux` et `/api/postes_enedis` répondaient 500 à chaque
  demande. La route ne savait pas construire ces couches et servait le
  dossier de la scène, où leur fichier n'était jamais écrit. Une panne de
  leur source rend désormais 503, sans rien mettre en cache.

- **Couches BD Forêt (polygones), RPG et Chemins/pistes retirées** de l'affichage
  et de l'export : ces couches à part n'étaient plus proposées. Le module
  `foret.py` reste utilisé pour la segmentation des houppiers.

- **Source systématique dans chaque infobulle** : aérodromes, haies, pylônes
  (BD TOPO), monuments (OpenStreetMap) et bornes de recharge (Base nationale
  IRVE, data.gouv.fr) affichent désormais leur source en italique, comme les
  cimetières, pistes, postes BD TOPO, réseaux et panneaux le faisaient déjà.
  Les boutons Relief, Bâtiments, Arbres et Masses de sursol du module d'export
  portent également leur source dans leur infobulle.

- **Nouvelles couches dans le module d'export** : Monuments OSM, Panneaux
  solaires (OpenPVMapper) et Postes HTA/BT Enedis sont désormais proposés à
  l'export IFC et CityGML, aux côtés des couches déjà présentes.

- **Survol des postes HTA/BT Enedis corrigé** : les cubes des postes Enedis
  répondent maintenant au survol de la souris (infobulle avec commune,
  département et source).

- **Couches Ventes DVF et Cimetières retirées** : la couche des ventes
  immobilières (DVF/DGFiP) et celle des cimetières BD TOPO sont supprimées de
  la page, du serveur et des exports IFC et CityGML. Les imports `dvf.py`
  disparaissent de `scene.py` et `app.py` ; `emprises.py` ne lit plus
  `BDTOPO_V3:cimetiere`.



- **Nouvelle charte graphique** : orange `#e07b00` → `#FFB100`, fond sombre
  `#1f2328`/`#2b3138`/`#3a4149` → bleu `#264FC4` (et ses deux teintes dérivées,
  même méthode que la luminance de `--muted`, plus bas), vert de l'emprise du
  projet Trimble Connect sur la carte `#35c28a` → `#7AB327`. Les dégradés et
  teintes d'alerte dérivées (badge, bouton principal de l'accueil, avertissements)
  suivent la même transformation HSL, teinte et saturation d'origine conservées,
  pour rester dans la même famille. `--muted` est éclairci (`#9aa0a6` →
  `#ACB1B9`) : sur le nouveau fond, bien plus clair que l'ancien (46 % de
  luminance contre 14 %), le texte atténué tombait sous 3:1 de contraste.
  Le texte blanc sur un bouton plein accent devient `#111` (`--accent-text`,
  déjà la teinte des pastilles DPE/DVF) : blanc sur `#FFB100` ne fait que
  1,8:1, `#111` en fait plus de 10. Les couleurs qui représentent une donnée
  réelle (essences d'arbres, matériaux des véhicules, légende de qualité du
  MNT, voile 3D sans fond cartographique) ne sont pas concernées : ce n'est
  pas la charte de l'application.

- **Bâtiments, Bâtiment, Terrain et Végétation & sursol repliés par défaut**
  dans le panneau : ces quatre sections sont maintenant des `<details>` fermés
  d'un clic sur leur titre — le panneau n'affiche plus d'emblée les statistiques
  de la scène construite (toits mesurés, dénivelé médian, écarts au nuage
  LiDAR…) ni la fiche d'un bâtiment, qui l'allongeaient sans qu'on les ait
  demandées. La fiche d'un bâtiment (BD TOPO, mesures LiDAR) s'ouvre tout de
  même d'elle-même quand on clique un bâtiment dans la vue ou « voir la fiche »
  depuis une infobulle — sinon l'ouvrir manuellement resterait nécessaire après
  chaque sélection. Les valeurs se chargent normalement même fermées
  (`textContent` par id) ; seul l'affichage change.

- **Export de l'orthophoto en GeoTIFF**, à la place du JPEG + `.jgw` + `.prj` :
  géoréférencée par ses propres balises (`ModelPixelScaleTag`,
  `ModelTiepointTag`, `GeoKeyDirectoryTag` — le système par son code EPSG,
  les quatorze proposés à l'export en font tous partie), sans fichier à part.
  Une seule bande RGBA, compressée en Adobe Deflate (zlib) quand le navigateur
  a `CompressionStream` ; hors du contour dessiné, l'alpha à 0 (transparente),
  au lieu du blanc opaque du JPEG — qui reste le format de la texture collée
  sur le relief de l'IFC et du CityGML (plus haut), seul format que ces
  visionneuses chargent. `outils/verifier-export.mjs` relit le GeoTIFF avec
  Pillow (déjà une dépendance du projet) : taille, mode RGBA, coins et
  balises de géoréférencement, GeoKeyDirectoryTag et compression.
- **Orthophoto collée sur le relief de l'IFC** : le même interrupteur « Orthophoto
  sur le terrain » vaut désormais pour l'IFC. Le maillage du terrain reçoit une
  `IfcImageTexture` (image désignée par son nom), un `IfcSurfaceStyleWithTextures`
  sur fond blanc et une `IfcIndexedTriangleTextureMap` à un (s, t) par sommet,
  à six décimales (`reelIfc` n'en garde que trois : un pixel sur 1 000). Le
  fichier devient, comme en CityGML, une archive zip : le `.ifc` compressé et
  le `.jpg`. Validé par ifcopenshell (schéma et règles EXPRESS), qui relit la
  carte ; beaucoup de logiciels de conception (Revit, ArchiCAD, Trimble
  Connect) ignorent les textures IFC, et n'en montreront que le fond blanc.
- **Orthophoto collée sur le relief du CityGML** (interrupteur « Orthophoto sur le
  terrain », sous le format CityGML de la fenêtre d'export) : le TIN reçoit un
  `app:Appearance` / `ParameterizedTexture` dont la cible est la surface
  triangulée, avec une liste de coordonnées (s, t) par triangle — chaque
  anneau a son `gml:id`. L'image est celle de l'export « Orthophoto », dans la
  projection du fichier. Le livrable devient une archive zip : le `.gml`,
  compressé (deflate, `CompressionStream` : 55 Mo en clair à Gordes, 3,7 Mo
  dans l'archive, sous la limite de 64 Mo du dépôt Connect), et le `.jpg` qu'il
  désigne. Éteint par défaut, puisqu'il change le livrable. Validé contre les
  schémas CityGML 2.0 de l'OGC (lxml) ; `outils/verifier-export.mjs` relit les
  coordonnées de chaque triangle et le zip avec `zipfile`.
- **Export de l'orthophoto** (`⬇ Orthophoto (zip)` au panneau, « Orthophoto · image »
  dans la fenêtre d'export) : la mosaïque de la scène, lue en EPSG:4326, est
  rééchantillonnée dans la projection choisie (la même liste que l'IFC et le
  CityGML) et rendue en archive zip avec son world file `.jgw`, son `.prj` et
  la mention de licence — un SIG la pose sans autre réglage, et le dépôt dans le
  projet Trimble Connect reste un seul fichier. Le plan de sortie est le plus
  grand rectangle d'axes que l'image couvre en entier ; l'inverse de la
  projection est calculé en 33 × 33 nœuds et interpolé (0,0002 px d'écart à
  l'inverse exact sur 5 km à Brest ; un dégradé de position restitué à 0,7/255). Hors du
  contour dessiné, l'image est blanche. `outils/verifier-export.mjs` relit les
  `.prj` des quatorze projections avec pyproj (position à 1e-8°) et le zip avec
  `zipfile`.
- **Contour croisé détecté avant l'envoi** : un contour reçu par `?poly=` dont deux côtés se
  coupent est remplacé par sa boîte, avec un message ; le tracé (accueil et vue)
  refuse de valider un « huit » au lieu de laisser le serveur répondre « contour
  croisé » sur une scène vide.
- **Borne d'aire de l'emprise à 50 km² en local** (20 km² avant) : `VUE3D_AIRE_MAX_KM2`
  la baisse pour un service à la mémoire juste, comme Render (2,5 km²).
- **Emprise du projet Trimble Connect sur la carte** : l'accueil la trace en
  vert (par `?poly=…&origine=tc`, ou lue avec le jeton de l'extension par
  `/api/connect/emprise`, qui rend désormais aussi le `contour` du projet quand
  il est valide) et la prend pour zone par défaut, tant que rien d'autre n'est
  choisi ; le bouton « ▣ Emprise du projet » la reprend. Trop grande pour le
  serveur, elle reste tracée, l'ouverture est bloquée et l'utilisateur est
  invité à saisir une zone plus petite (✎ Dessiner, ou un carré). Le bloc
  « Valider / Annuler » du tracé ne s'affiche plus hors du tracé.
- **Export des ouvrages BD TOPO** : murs, ponts, voies ferrées et terrains de
  sport s'exportent en IFC et en CityGML (interrupteur « Ouvrages » de la
  fenêtre d'export), relus dans la scène comme les autres couches : murs et
  tabliers en volumes, voies (ballast et rails) et terrains drapés. Essayé à
  Vers-Pont-du-Gard : l'aqueduc (tablier à 47,8 m) et un second pont, dans les
  deux formats.
- **Alertes de taille** : l'accueil prévient avant « Ouvrir » quand la boîte
  de l'emprise dépasse l'avertissement du service, et bloque l'ouverture
  au-delà de sa borne ; `/api/sante` donne ces bornes (`limites`), l'outil de
  tracé de la vue les suit. L'export prévient d'un fichier de plus de 64 Mo
  (limite du dépôt dans le projet) et le refuse avant l'envoi, avec le conseil
  de décocher les couches lourdes.
- **Mémoire du service** : `VUE3D_AIRE_MAX_KM2` borne l'aire de boîte d'un
  contour ou d'un carré, avec un refus clair (render.yaml : 2,5 km² pour les
  2 Go du plan Standard) au lieu d'un processus tué par manque de mémoire ;
  `malloc_trim` rend la mémoire après chaque construction, et
  `MALLOC_ARENA_MAX=2` limite ce que la libc garde. `ProcessPoolExecutor` est
  importé au démarrage (import circulaire entre fils vu sur Render).
- **Export vers Trimble Connect** : le jeton envoyé par l'extension est capté
  dès le chargement de la page (le module de la scène, lancé au clic, le
  manquait et « Enregistrer dans le projet » restait caché). Un bouton « Parcourir
  les dossiers du projet… » lit l'arborescence par `GET /api/connect/dossiers`,
  un niveau à la fois, et remplit le champ du dossier. Le nom du fichier, pris
  aussi pour le CityGML, reçoit le focus à l'ouverture de la fenêtre.
  Par défaut il vaut « <nom du projet Connect>_ContexteIgn3D ».
  Sans jeton (page ouverte à la main, hors extension), ces deux boutons
  restent visibles mais éteints, et la note dit pourquoi : un bouton qui
  disparaît se lit comme une régression.

## Scène v16 — 21 octobre 2026

### Ajouté

- **Le relief bascule sur le LiDAR HD là où le RGE ALTI n'est pas laser.** Le
  masque de source du RGE ALTI
  (`ELEVATIONGRIDCOVERAGE.HIGHRES.QUALITY`, et non
  `ELEVATION.ELEVATIONGRIDCOVERAGE.THRESHOLD`, qui donne des seuils de pente
  agricoles) dit, pour chaque cellule, si le MNT à 1 m vient déjà du LiDAR
  (laser30, laser50, laser80) ou d'une source moins précise (images, radar,
  BD ALTI). `relief.fetch_relief` garde le RGE ALTI dans le premier cas et
  remplace les cellules du second par le MNT LiDAR HD
  (`IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G`) quand il est
  valide — altitude entre -20 et 9 000 m —, avec un fondu de deux pixels pour
  éviter une marche entre les deux sources. Le masque PNG est embarqué dans la
  scène (`relief.qualite`), qui déclare aussi `source`, `precision` et
  `lidar_part`. Mesuré : Bordeaux (44,84, -0,58) passe à 100 % LiDAR HD,
  Gordes reste au RGE ALTI (déjà laser30), Saint-Malo aussi (LiDAR invalide sur
  l'emprise). Première scène : 9,9 s à Gordes, 20,8 s à Bordeaux ; masque de
  7,7 Ko et 1,8 Ko. Une panne du masque ou du LiDAR laisse le RGE ALTI et la
  scène se construit.
- **La source du MNT se voit.** Le bouton **Qualité MNT** drape le masque sur
  le terrain, aux couleurs de la légende de l'IGN — vert pour le LiDAR, bleu
  pour les images, orange pour le radar, rouge pour la BD ALTI —, sans second
  jeu d'UV : le shader lit la position des sommets, donc le masque suit le
  maillage et l'exagération. Il n'apparaît que si la scène porte le masque.
- **Les voies ferrées ont leur propre bouton et leurs rails.** Les voies
  quittent le groupe des murs et des ponts pour `groupeVoies`, avec le bouton
  **Voies ferrées** ; chacune porte deux files d'acier de 0,09 m, écartées de
  1,435 m, au sol comme sur un ouvrage, en plus du ballast. Le bouton n'est
  révélé que si la scène a des voies : 60 à Part-Dieu, aucune à Gordes, où
  l'ancien bouton restait caché faute de murs ou de ponts.
- **L'emprise d'un projet Trimble Connect est une zone proposée.** Le panneau
  lit désormais `address.geometry` avant `location` : un projet qui donne à la
  fois un point d'ancrage et un contour garde son emprise. Celle-ci est le
  choix par défaut, à côté des zones de 500 m, 1 km et 2 km, et le bouton
  **Emprise** permet d'y revenir après avoir choisi une zone. Le lien porte
  `origine=tc` ; la page y lit le libellé « Emprise du projet Trimble
  Connect ». Changer de zone ou dessiner un contour retire `origine`, qui ne
  décrit plus la scène.
- **La scène peut se synchroniser sur l'emprise du projet.** `use_connect=1`
  fait lire au serveur la fiche du projet (`address.geometry`, en GeoJSON ou en
  tableau `[lat, lon]`) : son centre devient le point, son contour la zone. Une
  adresse absente, un simple point d'ancrage ou moins de trois sommets ne
  dessinent pas d'emprise : la page affiche alors « L'emprise du projet n'est
  pas définie dans Trimble Connect : à définir dans les paramètres du projet
  avant de synchroniser la scène. » La fiche n'est lue qu'une fois par requête,
  et les dix routes de la page en héritent. Le bouton « Emprise » du panneau
  demande cette lecture au serveur et annonce le centre et les dimensions, ou
  la raison de l'absence ; le serveur n'ouvre son CORS qu'à l'origine de
  l'extension (`VUE3D_ORIGINES_AUTORISEES` pour le développement).
- **Les houppiers se coupent par l'environnement.** `VUE3D_HOUPIERS=non` saute
  le calcul des arbres et des constructions ; sans cette variable, ils restent.

### Vérifié

- 499 tests Python passent sous Windows ; les trois échecs connus restent
  propres à Windows (`test_toits_rapides[pret]`, `test_toits_rapides[tot]`,
  `test_tuiles`) et passent sous Linux. 18 tests Node passent dans l'extension.
- Scène de Gordes (500 m) : `s-src` affiche « RGE ALTI (IGN) », le bouton
  **Qualité MNT** apparaît, **Voies ferrées** reste caché. Scène de Bordeaux
  (500 m) : « LiDAR HD + RGE ALTI », **Qualité MNT** et **Voies ferrées**
  apparaissent. Page avec `?poly=…&origine=tc` : le sélecteur affiche
  « Emprise du projet Trimble Connect (150 m au plus) », et le passage à 500 m
  retire `origine` et `poly` de l'URL.

### Déploiement

- **Le service Render répond sur `https://vue3d-ign-oncdesncf.onrender.com`.**
  Le sous-domaine `onrender.com` est attribué à la **création** du service :
  renommer un service dans le dashboard change son nom, pas son adresse —
  l'ancienne continue de répondre et la nouvelle renvoie 404. Pour obtenir
  une nouvelle adresse, il a fallu recréer le service : l'ancien est devenu
  `vue3d-ign-jdehotin-ancien`, a gardé
  `https://vue3d-ign-jdehotin.onrender.com` en secours le temps de la bascule,
  puis a été supprimé avec son disque — il n'est plus dans le Blueprint, qui ne
  recrée donc pas ce que l'on vient d'effacer. Le nouveau service a son propre
  disque et son cache propre, vide au départ. Le panneau Trimble Connect suit
  la nouvelle adresse ; son manifeste est inchangé et l'extension n'a pas eu
  besoin d'être réinstallée.
- **Le Blueprint ne crée rien tout seul.** Un push qui modifie `render.yaml`
  prépare la modification et la soumet : il faut cliquer *Approve* sur la
  proposition. *Auto Sync* sur *Yes* fait apparaître la proposition, pas
  l'appliquer. Trois push et une CI verte avaient suffi à le laisser croire en
  place ; l'onglet *Resources* affichait « No resources managed by this
  Blueprint ».

## Scène v15 — 15 octobre 2026

### Ajouté

- **L'IFC dit où se trouve son site, et la fenêtre laisse choisir comment.**
  Sous la projection, un sélecteur d'ancrage décide de la place du site dans le
  fichier. *Origine locale*, le défaut : le site reste à zéro et
  `IFCMAPCONVERSION` déclare les coordonnées de cette origine — la convention de
  Revit, d'ArchiCAD et de Bonsai, où la géométrie reste près de zéro.
  *Coordonnées absolues* : le site est posé à ses coordonnées et la conversion
  part de zéro, la géométrie restant locale au site — c'est ce que lisent
  Trimble Connect et les visionneuses qui ignorent `IfcMapConversion`, que
  Tekla nomme « IfcSite coordinate system ». Le décalage n'est jamais porté
  deux fois : `outils/valider_ifc.py` refuse désormais un fichier où le site et
  la conversion le portent tous les deux (le modèle partirait à 1 200 km) comme
  un fichier où personne ne le porte (il reviendrait à zéro). Vérifié sur la
  scène de Mantes-la-Jolie : en ancrage absolu, le site est à 605 119 E,
  6 877 422 N, 35 m, la conversion à zéro, et les coordonnées monde d'ifcopenshell
  couvrent bien 597 988 à 612 562 E. Sans effet sur le CityGML, toujours en
  absolu.
- **La projection de l'export se choisit.** La fenêtre d'export gagne un
  sélecteur de projection, sous le format : Lambert-93 (EPSG:2154, le défaut,
  celui de la BD TOPO et de la vue), les neuf coniques conformes CC42 à CC50
  (EPSG:3942 à 3950, les zones des grands projets), l'UTM 30N, 31N ou 32N
  (EPSG:32630 à 32632) et le Web Mercator (EPSG:3857). Toutes sont projetées
  et en mètres : un IFC 4 ne sait déclarer qu'un CRS projeté, et un CityGML
  en degrés se relit mal dans les outils de SIG. Le fichier déclare le CRS de
  ses coordonnées, pas un autre — `IFCPROJECTEDCRS` et `IFCMAPCONVERSION` de
  l'IFC, `srsName` du CityGML —, et le nord vrai, qui dépend de la projection,
  se calcule dans celle qui est écrite. L'altitude NGF ne se compose qu'avec
  RGF93 : en UTM, elle est écrite sans être déclarée, et la note le dit.
  - Les conversions sont dans la page — conique conforme pour Lambert-93 et
    les CC, série de Krüger à l'ordre 6 pour l'UTM, Mercator sphérique — et
    vérifiées contre pyproj 3.8 : 0,07 mm au pire, sur 7 systèmes et 39
    points, dont Brest à 13° du méridien de la zone 32 et Gordes à 8° de
    celui de la 30, où la série de Snyder s'égare de 77 cm.
  - Vérifié sur des exports réels de la scène de Mantes-la-Jolie : un IFC en
    UTM 31N (origine 405 153 E, 5 427 123 N) passe `outils/valider_ifc.py`
    sans erreur, un CityGML en CC45 (`urn:ogc:def:crs,crs:EPSG::3945,
    crs:EPSG::5720`) passe `outils/valider_citygml.py`.
- **Une zone de forme libre, dessinée au sol.** **✎ Dessiner une zone**, au
  panneau — ou l'entrée « Dessiner un contour… » du sélecteur **Zone** — entre
  en tracé : chaque clic au sol pose un sommet, l'aperçu est drapé sur le
  relief et la surface s'affiche au fil de l'eau ; **Entrée** charge la zone,
  **Retour arrière** retire le dernier point, **Échap** ou « Annuler »
  sortent du tracé. Le contour s'écrit en clair dans l'URL
  (`&poly=lat,lon;lat,lon;…`, six décimales, comme le lit le serveur) et
  remplace le carré : la boîte englobante est lue, chaque source BD TOPO est
  découpée au contour avant tout calcul, les houppiers sont gardés par leur
  sommet, la scène porte l'anneau et la page masque le terrain au-delà — rien
  n'est calculé, dessiné ni exporté hors du contour. Le cache est celui du
  contour (`_poly-<clé>`), et deux contours n'en partagent pas. Un contour
  croisé, de moins de trois sommets ou d'aire nulle est refusé (400), comme un
  contour hors de l'emprise servie (422). Au-delà de 10 km² la page prévient —
  elle propose d'éteindre la végétation et le nuage LiDAR, qui pèsent ; au-delà
  de 20 km² le service refuse, car c'est la boîte du contour qui est lue, et
  une zone de 2 000 m (4 km²) tient déjà 3,2 Go au pic.
  - Vérifié dans la page : un triangle posé de trois clics (26,7 ha) donne
    « Contour de 3 sommets, 26,68 ha », « Charger cette zone » s'active, et la
    scène `?poly=…` se construit avec sa clé `polygone`.
  - 25 tests neufs (`tests/test_polygone.py`), et les 471 précédents passent.
- **Le service sous `container`, l'outil d'Apple, à la place de Docker
  Desktop.** `run_container.sh` construit le même `Dockerfile` et lance le
  service dans une petite machine virtuelle Linux (macOS 26, Apple silicon,
  `brew install container`), avec les variables et les défauts de
  `docker-compose.yml`. Il lui donne tous les cœurs et 4 Go, au lieu du
  1 Go par défaut de `container`, et garde les scènes dans le volume
  `vue-3d-ign-scenes`. Pas de CoreML : les détecteurs y tournent au
  processeur, comme sous Docker.
- **Un jeu en drone : la traque.** En vol, le bouton **Jeu** lâche dans la
  scène un petit bonhomme, Vladimir Poutine en figurine, qui court sur les
  routes BD TOPO de véhicule en véhicule : il en choisit un à 30 à 150 m par
  la route, y va par le plus court chemin, s'y cache quelques secondes, et
  détale quand le drone approche à moins de 45 m. Toutes les 15 s, un indice
  au milieu de la vue dit de quel côté tourner (« Tournez à droite »,
  « Demi-tour »…), avec sa distance, le point cardinal, s'il court ou se
  cache, une grande flèche et un bip ; la petite flèche du bandeau, en haut
  à gauche, passait inaperçue. **F**, ou **TIR** au doigt, tire sous le
  réticule rouge, un clic ou un toucher tire là où il désigne. Touché, il
  tombe, une nouvelle manche commence 5 s plus tard, loin du drone ; le
  meilleur temps est gardé dans le navigateur. `?jeu=1` ouvre la page dans
  la traque, drone décollé. À Gordes, il reste à 16 m d'un véhicule en médiane, contre 132 m
  au hasard des carrefours. Rien dans la scène ni dans le cache ; sans la
  couche des véhicules, il court au hasard des routes.
- **Une zone de 2 000 m**, par `&zone=2000` dans l'URL ; la
  zone par défaut reste de 1 000 m, et ses scènes sont les mêmes à l'octet
  (Gordes et 700 m, vérifié contre la version d'avant). Quatre fois la
  surface, à la même finesse :
  - la grille de hauteurs à 0,5 m (3 971 px du nord au sud), le terrain sous
    les toits et la verdure de l'orthophoto se lisent en tuiles de 2 048 px,
    le plafond du WMS : au-delà, toits et houppiers auraient perdu leur
    résolution ;
  - la mosaïque d'orthophoto garde 0,49 m par pixel (4 096 px, en tuiles,
    réencodée à la qualité du WMS), le relief sa maille de 2 m (1 024
    points), l'anneau sa maille de 44 m (256 points) ;
  - les fonds en tuiles WMTS de l'anneau et du Plan IGN descendent d'un
    zoom : 582 tuiles au lieu de 1 624 à Gordes.

  À Gordes, la scène se construit en 9,5 s au lieu de 4,4 (1 564 bâtiments,
  81 875 houppiers, 3,8 Mo gzippés au lieu de 1,1) ; son calcul tient 3,2 Go
  de mémoire au pic au lieu de 0,87 : le service n'en construit qu'une à la
  fois au-delà de 1 000 m (`Cache.GRANDES_ZONES_ENSEMBLE`), les autres
  attendent leur tour. Le nuage LiDAR HD n'y est lu que sur le kilomètre
  central (`nuage.NUAGE_COTE_MAX_M`) : sur la zone entière, la Géoplateforme
  répondait 429 en 7 s, et quatre fois les 2,7 Go de mémoire mesurés à
  1 000 m n'auraient pas tenu. Les exports pèsent 250 Mo en IFC et 1,1 Go
  en CityGML. Le sélecteur **Zone** ne la propose pas : en ligne, la vue
  y rame (81 875 houppiers à Gordes, quatre fois ceux de 1 000 m) ; il
  l'affiche quand l'URL la demande.
- **Une visionneuse IFC de contrôle**, `outils/visionneuse-ifc.html` : un
  fichier exporté (⬇ IFC 4), glissé sur la page, relu par web-ifc (That Open
  Company, MPL-2.0) comme un autre logiciel le lirait — chaque volume tel que
  tiré du fichier, son repère (IfcMapConversion), le compte par classe, et
  au clic la classe et les propriétés d'un objet. À Notre-Dame de Paris, en
  zone de 1 000 m : 24,4 Mo, 979 bâtiments, 3 679 arbres, lus en 0,8 s. Elle
  sert au film `export` de la série de démos (`node outils/demo-video.mjs
  export carre|paysage`) : les deux exports cliqués, puis l'IFC rouvert,
  la cathédrale et un arbre du square Jean-XXIII sélectionnés.
- **L'onglet porte l'adresse postale du point** : « 1 Place du Château,
  84220 Gordes · Vue 3D IGN ». La plus proche selon le géocodage inverse de
  l'IGN, qui n'en rend pas au-delà de 200 à 300 m : sur quinze lieux publics,
  elle est à 2 à 126 m du point. Le nom choisi dans la recherche la précède
  — « Arc de Triomphe — 9 Place Charles de Gaulle, 75116 Paris » —, sauf
  s'il y est déjà (une adresse, une commune). En forêt ou sur l'eau, sans
  adresse, l'onglet prend le nom du panneau, ou reste « Vue 3D IGN ».
- **Les bornes de recharge pour véhicules électriques**, au clic sur leur
  bouton, comme les DPE : une borne par station, et au-dessus une pastille à
  éclair teinte de sa puissance la plus haute (jusqu'à 22 kW, 23 à 149 kW,
  150 kW et plus). Survol ou toucher : opérateur, points de charge,
  puissances, prises, accès, horaires ; le clic l'épingle avec « Recentrer
  la scène sur cette station » et « Y aller ».
  - Source : la Base nationale des IRVE, consolidée chaque jour par
    data.gouv.fr (Licence Ouverte 2.0), lue sur l'emprise par l'API
    tabulaire, sans télécharger le fichier de 101 Mo : 0,7 s pour les 108
    points de charge de 7 stations autour de l'Opéra, à Paris. Datée,
    gardée avec la scène, relue par « Reconstruire la scène » ; une lecture
    incomplète n'écrit rien.
  - La pastille garde sa taille à l'écran : une borne de 1,6 m n'est qu'un
    pixel vue de 900 m, et le doigt doit la trouver. Une station sous un
    toit (parking souterrain, adresse prise au milieu d'un îlot : la
    première des sept de l'Opéra) a sa pastille 4 m au-dessus du toit.
- **« Y aller »** sur un bâtiment (infobulle épinglée et fiche) et sur une
  station de recharge : l'itinéraire dans Plans sur iPhone et iPad, dans
  Google Maps ailleurs. Une page ne peut pas guider une voiture : sur l'écran
  d'une Tesla, l'itinéraire s'ouvre dans Google Maps ; depuis le téléphone,
  le partage vers l'application Tesla l'envoie à la voiture.
- **La recherche trouve « borne de recharge aubagne »** : un mot tapé de
  quatre lettres ou plus couvre aussi les mots qui commencent par lui
  (« recharge », « Borne de rechargement électrique »), et la borne de l'IGN
  passe devant celles d'autres communes.
- **Chercher un lieu nommé, une entreprise ou un commerce**, en plus d'une
  adresse : « mairie bouc bel air », « pharmacie bouc bel air », « notaire
  aix en provence ». Les lieux nommés de l'IGN étaient déjà demandés, mais
  avec les adresses, sur un seul score où toute rue de la commune passait
  devant : sans le « de », la mairie de Bouc-Bel-Air (0,39) restait hors des
  quinze rues (0,42 à 0,54). Les deux index sont lus séparément, et ce qui
  porte tous les mots tapés passe en tête, au pluriel près (« notaire » :
  « Aix Mistral Notaires »).
  - Les entreprises viennent de l'API Recherche d'entreprises de l'État
    (SIRENE), sans clé : en activité seulement, et seulement si leur nom ou
    leur enseigne porte les mots tapés — sinon « gordes » rendait des
    sociétés « Gord » de Moulins. Trois au plus, l'enseigne la plus proche
    de la recherche d'abord ; une entreprise du même lieu qu'un lieu nommé
    proposé (les sociétés du musée d'Orsay, à 97 à 122 m ; les associations
    d'Airbus Helicopters, jusqu'à 662 m de l'usine) ou de la même adresse
    qu'une autre (0 à 26 m) n'est pas proposée deux fois.
  - Un entrepreneur individuel porte le nom d'une personne : il n'est
    trouvé que par son enseigne.
  - `verifier-recherche.mjs` rejoue ces cas sur des réponses enregistrées
    (`outils/recherche-exemples.json`, collectivités, établissements publics
    et grandes sociétés seulement), et un exemple fictif pour les
    entrepreneurs individuels.
- **Recentrer la scène sur un arbre, un véhicule, un bateau ou une
  piscine**, comme sur un bâtiment. Un clic (ou un toucher) épingle leur
  infobulle avec « Recentrer la scène sur ce véhicule », qui recharge la
  page centrée sur l'objet, à la même zone. Au doigt, sans survol, c'est
  ce toucher qui montre l'infobulle. Essayé au port de Monaco, souris et
  doigt : le lien tombe au centre de l'objet (moins de 0,5 m).
- **Un guide de prise en main.** Il s'ouvre de lui-même à la première
  visite, pendant que la scène se construit, puis par le bouton « ? » sous
  les commandes de la vue : tourner, zoomer, se déplacer, la fiche d'un
  bâtiment, changer de lieu, ce qui s'affiche, le drone, ma position. Les
  gestes suivent l'appareil — au doigt dès que l'écran est tactile, comme
  celui d'une Tesla qui annonce pourtant un pointeur fin —, avec une
  bascule vers la souris. Un navigateur piloté (essais, démos filmées) ne
  le voit pas s'ouvrir seul ; `essai-navigateur.mjs` l'ouvre, bascule les
  gestes et le referme.

- **Le nuage LiDAR HD se lit en deux temps.** En zone de 800 m et plus, la
  page demande d'abord un carré de 400 m autour du point (`/api/nuage?…&proche=1`),
  l'affiche dès qu'il est lu, puis la zone entière, qui le remplace. Le carré
  coûte le quart des octets de la zone (44 Mo sur 159 à Gordes, 27 sur 107 à
  la tour Eiffel, en zone de 1 000 m) : l'ouvrage visé, presque toujours au
  centre, apparaît bien avant le reste. La zone entière relit ce carré : la
  couche complète arrive un peu plus tard qu'avant.
  - Le carré est calé sur les mailles de la zone entière, et n'y sont jugés
    que les bâtiments qu'il contient entiers : ses ouvrages ajourés sont
    aussi ceux de la zone entière, rien n'apparaît pour disparaître ensuite.
  - La couche entière ne change pas, et celles déjà en cache restent
    valables : déjà lue, elle répond seule à la demande du carré.
- **Les toits dessinés sont vérifiés contre le nuage LiDAR HD**, à la fin de
  chacune de ses deux lectures (le carré proche, puis la zone entière) et à
  chaque bouton des toits. Les toits sont tirés du MNH à 0,5 m ; les points
  « bâtiment » bruts du nuage en sont un contrôle indépendant. Pour chaque
  toit, le point le plus haut de chaque mètre carré, à plus de 1 m du
  contour, est comparé au toit à sa verticale :
  - la fiche du bâtiment dit son **décalage** (l'écart médian) et la part de
    ses points **hors de sa forme**, à plus de 0,5 m du toit une fois le
    décalage ôté ; au-delà de 40 %, le toit est « en écart » ;
  - le panneau compte les toits vérifiés et ceux en écart ;
  - avec « Nuage LiDAR » allumé, ces points sont colorés : bleus sous le
    toit, rouges au-dessus, gris pâle à ±0,25 m.
  - Mesuré en zone de 1 000 m, en médiane : les pans mesurés ont 11 % de
    leurs points hors de leur forme à Gordes, 13 % à la tour Eiffel (aucun
    toit en écart à Gordes, un sur 17 à la tour), les toits plats aucun ; les
    toits résumés en deux pans, de 21 à 55 %. Sur le coteau provençal des
    toits-terrasses, les huit villas passées en pans ont de 2 à 20 % de leurs
    points hors de leur forme, de 9 à 85 % quand on éteint « Toits mesurés ».
  - `outils/mesure-ecarts-toits.mjs` relève ces chiffres dans la vraie page.
- **Les tuiles refusées par l'IGN sont relues et gardées par le serveur.**
  La Géoplateforme refuse par épisodes une tuile d'orthophoto ou de Plan IGN
  qui existe : 253 refus en une visite le 15 octobre vers 17 h 15, aucun
  ensuite. La page réessayait une fois après 1,5 s ; au second refus, un trou
  ou une tuile floue restait, à l'horizon surtout. Elle demande désormais
  chaque tuile au serveur (`/api/tuile/<couche>/<z>/<x>/<y>`), qui sert celles
  qu'il a en stock et redirige les autres vers l'IGN, où le navigateur les lit
  comme avant. Une tuile refusée, la page la fait relire au serveur
  (`?relire=1`) : il la lit avec reprises, la garde et la rend — à tous les
  visiteurs ensuite.
  - Ce n'est pas le débit : 576 tuiles lues 12 à la fois, 576 une à une
    toutes les 100 ms, aucun refus de part et d'autre. La page n'espace donc
    pas ses demandes.
  - Rien de ce qu'envoie un navigateur n'entre au stock : l'IGN ne donnant
    ni ETag ni date de modification, une image reçue ne se vérifie pas.
  - Une tuile gardée est effacée au bout de 90 jours, l'IGN renouvelant
    l'orthophoto ; une purge passe une fois par jour.
  - Deux relectures à la fois pour tout le service, refusées aussitôt
    au-delà (503) : elles prennent des places à la Géoplateforme et des fils
    au serveur. Avec `VUE3D_QUOTA`, 1 000 relectures par heure et par
    adresse IP. Une tuile vraiment absente (la mer au large, l'étranger) est
    retenue une journée, en mémoire, sans être redemandée.
  - Essayé dans un navigateur sous refus simulés (une tuile sur cinq) : 81
    refusées, 81 relues ; à la visite suivante, 82 servies du stock.
  - `outils/essai-navigateur.mjs` ne compte plus comme erreur un refus de
    l'IGN que le serveur a rattrapé, et dit combien de tuiles viennent du
    stock.
- **Une fenêtre d'export, et dedans les emprises et les réseaux de la BD
  TOPO.** « Couches et dossier… », au panneau, ouvre une fenêtre où l'on coche
  les onze couches (relief, bâtiments, arbres, masses de sursol, routes et
  chemins, hydrographie, lignes HT, cimetières, aérodromes et pistes, postes
  de transformation, haies), où l'on choisit le format, et — sur Chromium —
  l'emplacement du fichier par la fenêtre du système (`showSaveFilePicker`,
  ouverte **avant** le calcul : sans activation utilisateur, Chromium la
  refuse) ; « Télécharger » va au dossier du navigateur, seul chemin de
  Firefox et Safari. Un navigateur embarqué — l'aperçu d'un éditeur, une
  WebView — ouvre cette fenêtre puis refuse `createWritable` : le fichier
  part alors au téléchargement, la note et l'infobulle du bouton le disent. Une couche que la scène ne porte pas s'éteint d'elle-même
  dans la fenêtre, et la note finale ne compte que ce qui a été écrit.
  - **Les emprises** : un aplat drapé pour un cimetière, un aérodrome, une
    piste ou un poste de transformation, un volume fermé pour une haie, dont
    la hauteur et l'épaisseur, que la donnée tait, sont celles de la
    convention de la vue — 2,0 m sur 1,5 m — et le disent (`SourceHauteur`,
    `SourceLargeur`).
  - **Les routes et chemins, l'hydrographie, les lignes HT** : un objet par
    tronçon de route, chemin ou sentier — 1 298 tronçons dans la zone de
    2 000 m de Neuhof, 62 à la Meinau —, par étendue et par cours d'eau, et,
    pour les réseaux électriques, un pylône par support (232 et 54) et un
    objet par ligne (33 et 8), ses trois phases tendues en tubes de 20 cm de
    rayon entre ses supports. La vue dessine un câble d'un trait d'un pixel
    qu'aucun modeleur ne reprend ; la flèche des conducteurs, 3 % de la
    portée, est la convention de la vue et le fichier le dit.
  - **La géométrie part de la vue** : les triangles d'un ruban ou d'un aplat
    sont gardés entité par entité à la construction (`routesPosees`,
    `eauPosee`), et l'export les relit drapés sans exagération du relief ; les
    pylônes sont lus dans la scène, fût et traverse, tels qu'elle les a posés.
  - Un tronçon de route nommé, un cours d'eau, un pylône et une ligne sortent
    en `IfcGeographicElement` sous leur type d'objet, avec leurs propriétés
    (nature, importance, nombre de voies, sens de circulation, nom de voie ;
    tension, gestionnaire, hauteur et son origine) ; en CityGML, la branche
    générique les prend sans changement de schéma.
  - L'IFC de la seule zone de 2 000 m de Neuhof passe de 107,8 à 116,4 Mo
    ; les réseaux seuls de la Meinau, en zone de 800 m, en font 2,8 Mo.
    Vérifié par `outils/verifier-export.mjs` (tubes de câbles, genres, styles
    et propriétés des réseaux, 31 GlobalId distincts) et, géométrie comprise,
    par `outils/valider_citygml.py` — qui juge désormais l'orientation
    cohérente de tout objet générique et ne demande le volume tourné vers
    l'extérieur qu'aux surfaces fermées, un aplat ou un câble n'enfermant
    rien.

### Modifié

- **La page s'ouvre là où l'on est.** Sans point dans l'URL, elle propose
  de se géolocaliser : position déjà autorisée, ou autorisée à la demande,
  la scène se construit autour d'elle, repère de « Ma position » suivi.
  Sinon — refus, demande restée sans réponse 10 s, position hors de France
  métropolitaine ou indisponible —, elle s'ouvre sur la tour Eiffel, nuage
  LiDAR allumé, la tour entière dans le cadre ; une autorisation donnée
  après coup y emmène quand même. Le village de Gordes n'est plus le lieu
  par défaut. Un lien avec `?lat=…&lon=…` ne demande jamais la position.
- **Le bouton du nuage LiDAR aussi sur la vue**, au-dessus du drone, accordé
  à celui du panneau.
- **« Ma position » est une icône sur la vue**, sous le bouton plein écran,
  et non plus un bouton du panneau : sur téléphone, le panneau est replié.
  Ses messages (localisation en cours, refus, https exigé) s'affichent aussi
  sur la vue ; le détail reste dans le panneau.
- **Les toits-terrasses ne sont plus dessinés en pente.** Le toit résumé —
  deux pans, un toit par faîtage, pyramide — met une pente dès que le haut
  du toit dépasse le bas de 0,5 m : la marche entre deux terrasses, ou la
  pente du terrain sous un toit plat, suffisait. Et les pans mesurés n'en
  prenaient la place qu'à plus de 0,7 m d'écart au LiDAR, qu'un toit de 1 m
  de dénivelé posé sur des terrasses n'atteint pas. Un toit dont les pans à
  moins de 3° portent 80 % des cellules reçoit désormais ses pans, quel que
  soit l'écart : chaque terrasse à sa hauteur, un mur à chaque marche.
  - Signalé sur un coteau provençal de villas récentes à toits-terrasses
    étagés : sept villas sur 369 bâtiments y passent en pans, toutes grises
    sur l'orthophoto. Aucun toit ne change à Gordes (672 bâtiments) ni à
    Strasbourg (1 374) ; tous les autres toits sont identiques à l'octet.
  - Un pan plat ne compte que s'il s'étend sur environ 3,5 m de large : sur
    une annexe étroite, la pente en travers ne se lit pas, et un appentis de
    cour à Strasbourg passait pour plat.
  - Les toitures d'une scène coûtent un peu plus : 5,4 s → 5,8 s à
    Strasbourg en zone de 1 000 m, sur un seul processus.

### Corrigé

- **Les conducteurs sortaient du repère.** `tubeCable` rendait ses triangles
  dans le repère de la scène — x vers l'est, y vers le haut, z vers le sud — au
  lieu de passer par `versIfc` : dans l'IFC, le sud de la scène partait à
  l'altitude, et les câbles traversaient le modèle sur 14 km, à ±7 km
  d'altitude. Un lecteur qui cadre sur l'ensemble ne voyait plus qu'un ruban
  vide, et la maquette semblait absente. Le repère d'écriture est maintenant un
  paramètre obligatoire, comme pour `trianglesTronc`, et le harnais vérifie
  qu'il est appliqué : l'IFC de Mantes-la-Jolie garde ses 4 334 bâtiments dans
  les 2,5 km de la zone, et ses 67 lignes retrouvent leur altitude, de 8 à
  180 m au-dessus du sol, au lieu de plonger à 7 km sous terre.
- **L'export d'une scène avec lignes HT ne perd plus le fichier, et les
  couches ne ferment plus la fenêtre.** Le tube d'un conducteur — 62 208
  valeurs pour une soixantaine de portées — était passé en arguments à
  `push`, qui dépasse la pile au-delà de quelques dizaines de milliers : la
  fenêtre disait « Maximum call stack size exceeded » et rien ne sortait.
  `etendre()` ajoute les valeurs une à une, et le harnais le vérifie sur ces
  62 208 valeurs. Les onze boutons de couches de la fenêtre, dans un
  `<form method="dialog">`, étaient des boutons de soumission sans
  `type="button"` : chaque clic fermait la fenêtre ; ils portent maintenant
  leur type, et cocher une couche la bascule sur place.
  - Vérifié en page réelle, sur la scène de Mantes-la-Jolie à 2 000 m : un
    IFC de 37,4 Mo (4 334 bâtiments, 930 tronçons, 482 pylônes, 67 lignes)
    et un CityGML de 210,5 Mo s'écrivent, là où le premier échouait avant
    même d'atteindre les lignes.
- **« Ma position » recentre la scène quand on en est sorti.** Rappuyer sur
  le bouton pendant le suivi l'arrêtait, et la scène restait où elle était :
  dans une Tesla en marche, on ne se retrouvait plus. Hors de la scène, le
  bouton la recentre désormais sur la position, et la vue annonce la
  sortie ; dans la scène, il arrête le suivi comme avant. Et une page déjà
  recentrée une fois ne se recentrait plus jamais, même au bouton rallumé :
  seule la reprise automatique qui suit un recentrage s'en abstient.
- **Le pincement à deux doigts zoome de nouveau, sur téléphone comme sur
  l'écran d'une Tesla.** Pour remplacer la molette d'OrbitControls (un
  facteur fixe par événement, qu'un pavé tactile compose jusqu'à faire
  plonger la caméra), la page coupait son zoom : dans three.js, cela coupe
  aussi le pincement, et deux doigts ne faisaient plus que déplacer la vue.
  Le zoom d'OrbitControls reste désormais actif pour le tactile ; la molette
  est interceptée avant lui, au même facteur qu'avant (×1,1618 pour 100 px,
  vérifié dans le navigateur, sans le ×0,95 d'OrbitControls en plus).
- **Des murs de 96 km autour de la scène, au port de Monaco.** Au bord de
  la mer, le WMS du RGE ALTI mêle son −99 999 aux altitudes voisines : 372
  pixels de −99 955 à −82 158 m, à côté de 827 vrais trous (0,3 %, relief
  accepté). Le serveur ne comptait comme trous que les −99 999 : le plus bas
  de ces mélanges devenait le zéro de la grille, et tout le reste saturait
  les entiers 16 bits, à −96 678 m. L'anneau et l'horizon, justes, montaient
  d'autant au-dessus de la scène, cousue à l'anneau par des murs.
  - Une altitude sous −20 m est un trou, élargi de 6 m (mesuré à Monaco,
    Menton, Nice : le mélange déborde de ~6 m quelle que soit la maille) ;
    l'anneau suivait déjà le même seuil. Un relief de plus de 3 276,7 m
    d'étendue n'est plus plafonné : son pas grandit.
  - La page bouche les trous de proche en proche depuis leur bord, plus par
    la moyenne de la grille, qui aurait posé le coin de mer de Monaco à 30 m
    (rivage entre 0,5 et 6,8 m). Son propre repli sur le WMS suit la même
    règle que le serveur, et elle écarte un relief déjà en cache sous −20 m.
  - `SCENE_VERSION` inchangée : seul un relief à trous change, et des 155
    scènes des deux caches, une seule en avait — Monaco, purgée en prod.

### Limites connues

- Un toit-terrasse que l'orthophoto voit vert (toit végétalisé, sans doute)
  reste « sous les arbres », en volume pâle : la planéité ne suffit pas à le
  distinguer d'un houppier, que la segmentation trouve plat aussi.
- Avec « Toits mesurés » éteint, le toit résumé reste en pente.
- Le pied des toits mesurés (pans, surfaces) est posé sur le point bas du
  RGE ALTI sous le contour, quand le serveur les mesure depuis celui du sol
  LiDAR : leur décalage au nuage est de −0,4 à −0,6 m en médiane, contre
  +0,1 à +0,4 m pour les toits plats.
- En ville dense, la couche du nuage, allégée à 250 000 points hors des
  ouvrages ajourés, garde un point pour 1,5 à 2 m de bâti en zone de
  1 000 m : à Strasbourg, les pans mesurés y paraissent à 47 % hors de leur
  forme, à 35 % dans le carré proche, plus dense.

## Scène v14 — 1er octobre 2026

### Ajouté

- **Les bateaux, à flot.** Avec un détecteur (`VUE3D_VEHICULES`), les
  bateaux que l'orthophoto montre sur l'eau sont posés en volume : bassins
  des ports, lacs, rivières, et la mer, que la BD TOPO ne dessine pas. Les
  mêmes réseaux, classe « ship », sur l'orthophoto déjà lue : une seconde
  de plus en zone de 1 000 m sur CoreML. 433 bateaux au port Hercule de
  Monaco, 283 en rade de Villefranche, 211 à Saint-Tropez, 195 sur le lac
  d'Annecy, six péniches sous Notre-Dame ; aucun à Gordes, Carcassonne ou
  Lyon. Bouton « Bateaux », infobulle, route `/api/navires`.
  - Seulement sur l'eau : les voitures des quais que `rtmdet` prend pour des
    navires sous 0,3, les voiliers à terre sur leur aire (Annecy), les
    véhicules d'un pont de la Seine restent dehors.
  - La mer est ce qui n'est dans aucune commune, là où le RGE ALTI est au
    niveau de la mer ou troué ; un bateau y doit être clair : les
    brise-lames immergés de la Croisette, que `yolo` annonce à 0,6-0,8, ne
    passent pas.
  - Coque effilée aux deux bouts et superstructures de convention, en quatre
    gabarits selon la longueur : la boîte ne dit pas où est l'étrave, et
    trois façons de la deviner, jugées sur 112 bateaux, n'en donnaient le
    bon sens que deux fois sur trois.
  - Limite : en mer, un ponton de plage passe parfois pour un yacht (un sur
    dix à Cannes).

- **Un quota de scènes neuves par visiteur, pour un service public.**
  `VUE3D_QUOTA=20` limite chaque adresse IP à vingt lieux construits par
  heure glissante ; au-delà, l'API répond 429 avec `Retry-After`, et la page
  affiche le message. Une scène neuve coûte une trentaine de requêtes à la
  Géoplateforme, qui limite l'adresse du serveur : un seul visiteur ne fait
  plus attendre tous les autres. Ce sont les scènes qui comptent, pas les
  requêtes : la page qui ouvre un lieu neuf en lance plusieurs sur le même
  point. Les scènes en cache, et leurs couches, restent ouvertes. Derrière
  un proxy, `VUE3D_PROXY=1` lit l'adresse dans `X-Forwarded-For`. Rien par
  défaut.

- **L'export CityGML 2.0, pour les SIG.** À côté de l'IFC, le bouton
  « CityGML 2.0 » écrit le même contexte pour FME, 3DCityDB, FZKViewer :
  bâtiments en LOD2 (une surface de toit, de mur ou de sol par face plane,
  les cours en trous), une partie (`bldg:BuildingPart`) par emprise quand un
  bâtiment en a plusieurs, arbres en objets de végétation avec hauteur et
  diamètre du houppier, masses en objets génériques, relief en TIN.
  Coordonnées absolues en Lambert-93, altitudes NGF, au millimètre.
  - Les triangles des maillages sont réunis en polygones plans : un mur
    extrudé devient un rectangle, un toit-terrasse son emprise trouée de ses
    cours ; un triangle plat rejoint son voisin.
  - Les toits en pans et les surfaces mesurées n'ont pas de plancher : leur
    sol est retrouvé au pied des murs (38 bâtiments sur 247 à Gordes).
  - Les 428 parties OSM de la cathédrale de Strasbourg sortent en 311
    parties ; fondues en un seul volume, elles se recoupaient, et leurs sols
    tombaient en 1 132 triangles.
  - Lourd : 47 Mo à Gordes, dont 28 pour les arbres, 172 Mo en zone de
    1 000 m avec les masses ; en géométrie explicite, que tous les logiciels
    lisent.
  - Valide contre les schémas de CityGML 2.0 (`citygml-tools validate`) et,
    géométrie comprise, par `outils/valider_citygml.py` : anneaux, planéité à
    1 cm, cours, orientation des toits et des sols, arbres fermés et tournés
    vers l'extérieur, à Gordes, Strasbourg et en zone de 1 000 m.

- **L'export BIM, en IFC 4.** Le bouton « Télécharger l'IFC 4 » du panneau
  écrit le contexte du lieu pour un logiciel de conception (Revit, ArchiCAD,
  Vectorworks, Allplan, Bonsai) : le relief de l'emprise, les bâtiments tels
  qu'affichés (toits en pente ou plats, mesurés ou résumés, parties OSM),
  les arbres et, sur demande, les masses de sursol. Le fichier est écrit
  dans le navigateur, sans requête au serveur, en une à quelques secondes :
  8,7 Mo à Gordes, 24 Mo en zone de 1 000 m, 35 Mo avec les masses.
  - Maillages triangulés (IfcTriangulatedFaceSet, vue de référence), un
    élément par bâtiment BD TOPO avec ses propriétés (identifiant, usage,
    étages, hauteur et sa source, forme du toit) ; arbres en forme simple,
    houppier et tronc fermés ; relief à 2 m, 4 m en zone de 1 000 m.
  - Le houppier exporté descend à la verticale à son bord, comme la forme
    détaillée : sans cela, la forme simple se retournait sur un profil
    mesuré qui remonte vers le bord, 1 848 houppiers et masses sur 418 839
    des scènes en cache (0,44 %). La vue garde sa forme simple, qu'elle ne
    montre qu'en mouvement.
  - Géoréférencé en Lambert-93, altitudes NGF-IGN69 (IGN78 en Corse) :
    origine entière au point (IfcMapConversion), nord vrai (−1,6° à Gordes,
    +5,4° à Brest). Les emprises BD TOPO y tombent à 0,4 mm près en médiane,
    3 cm au plus sur les toits en pans, quantifiés au dixième de maille.
  - Bâtiments et arbres ont leur hauteur mesurée : la vue les enfonce de
    0,5 m dans le terrain, sommet compris, sauf les toits mesurés ; l'export
    les relève, le pied toujours enfoncé.
  - Les GlobalId sont tirés de l'identifiant BD TOPO : un bâtiment garde le
    sien d'un export à l'autre.
  - Vérifié par `node outils/verifier-export.mjs` (Lambert-93 au millimètre
    de pyproj, maillages fermés et orientés, fichier cohérent) et
    `python outils/valider_ifc.py` (schéma, règles EXPRESS et géométrie, avec
    ifcopenshell) ; l'essai du navigateur télécharge le fichier.
  - Pas encore exportés : réservoirs, mâts et tours de refroidissement, murs,
    ponts et voies ferrées, eau, routes et lignes électriques, ni les
    ouvrages ajourés que la vue dessine en points (la tour Eiffel).

- **L'horizon : le paysage jusqu'à 60 km.** Au-delà de l'anneau,
  l'orthophoto de l'IGN en tuiles, du zoom 9 au zoom 17, d'autant plus
  grossières qu'elles sont loin de la caméra ou hors de son champ, drapée
  sur le RGE ALTI, sous un ciel et une brume qui suivent l'heure. De Gordes,
  on voit le Ventoux ; du Mont-Saint-Michel, la baie jusqu'à la mer. Le
  bouton « Horizon », allumé à l'ouverture, rend le fond sombre d'avant.
  - Le relief vient des tuiles natives de la pyramide RGE ALTI (WMTS), pas
    du WMS : à ces échelles, celui-ci répète une ligne sur quatre (le relief
    sortait en gradins) et refuse au-delà de 40 requêtes par seconde.
  - L'ouverture de Gordes lit 4,8 Mo d'orthophoto et 2,3 Mo d'altitudes,
    puis 0,9 Mo par tour d'orbite ; la première version en lisait 36 Mo.
  - En mer et à l'étranger, où le RGE ALTI n'a pas d'altitude, AWS Terrain
    Tiles comble les trous : Kehl ne tombe plus 140 m sous le Rhin. La photo
    de l'IGN, elle, s'arrête à la frontière.
  - Avec l'horizon, l'anneau prend sa photo au zoom 16 au lieu de 15 : plus
    de brouillard proche pour la cacher.

- **Un drone, au clavier.** Le bouton « Drone » pilote un quadricoptère vu
  de derrière : flèches pour avancer et tourner, Q et D pour glisser, espace
  et Maj pour monter et descendre, molette pour le recul de la caméra, Échap
  pour rendre la main à la souris. Il quitte la scène et survole l'horizon,
  se pose sur ce qu'il survole — terrain, anneau, horizon ou toit — sans
  jamais passer dessous, et la caméra monte sur les toits plutôt que de les
  traverser. Le curseur « vitesse » règle sa vitesse de pointe, 3 m/s par
  cran, jusqu'à 216 km/h.

- **Les Tabagn's des Gadz'Arts, en démo.** `node outils/demo-video.mjs
  gadzarts` filme en 73 s les huit campus Arts et Métiers dans l'ordre de
  leur fondation (Châlons 1806, Angers 1815, Aix 1843, Cluny 1891, Lille
  1900, Paris 1912, Bordeaux-Talence 1963, Metz 1997), le soleil allant de
  8 h 30 à 18 h 30 d'un campus à l'autre. Un mouvement de caméra par campus,
  le nuage LiDAR HD allumé en cours de plan, l'année en intertitre, et des
  photos de Wikimedia Commons à comparer (gravure de 1879 à Châlons, carte
  postale de 1907 à Aix, autochrome de 1916 du clocher de Cluny…), lues au
  tournage avec leur licence vérifiée. `MUSIQUE` pose un morceau sous un film
  sans voix, après un carton qui prévient du chant. L'outil gagne des
  intertitres, des tirages photo, le soleil réglé image par image, le
  bâtiment principal d'un campus et le sommet de son nuage.

- **Une démo des sites industriels, au carré.** `node outils/demo-video.mjs
  industrie` filme en 58 s, en zone de 1 000 m et en zooms, la raffinerie
  TotalEnergies de Gonfreville-l'Orcher, l'usine Arkema de Pierre-Bénite et
  la centrale EDF de Cordemais : les volumes de la BD TOPO, puis le nuage
  LiDAR HD, allumé de près. Il y voit 173, 302 et 144 structures que la BD
  TOPO ne modélise pas (îlots d'au moins 10 m² de points bâtis à plus de 2 m
  du sol, hors de ses bâtiments, réservoirs, constructions ponctuelles,
  ponts et murs) : unités de procédé, racks de tuyauteries, convoyeurs. Les
  trois orthophotos ont été vérifiées non floutées, aussi nettes que celles
  de Honfleur ou de Gordes.

- **Une démo des DPE et des ventes, au carré.** `node outils/demo-video.mjs
  foncier` tourne à Honfleur, en zone de 1 000 m autour du Vieux Bassin, un
  film muet de 51 s en 1080 × 1080 pour LinkedIn, tout en zooms, sans
  orbite : un clic sur « DPE », la répartition des étiquettes d'un immeuble
  de la vieille ville, un clic sur « Ventes DVF », puis les deux ensemble. Un cartouche y tient la légende des couleurs, et les médianes
  des ventes. Rien d'une vente ni d'une adresse n'y figure, seulement des
  couleurs et des chiffres réunis.

- **DPE et ventes immobilières, au clic.** Deux boutons du panneau,
  éteints à l'ouverture, et deux couches à part (`/api/dpe`, `/api/dvf`) :
  rien n'est demandé à l'ADEME ni à DVF tant qu'on ne clique pas.
  « DPE » lit les diagnostics de performance énergétique de l'ADEME
  (logements existants et neufs, depuis juillet 2021) et colore chaque
  bâtiment selon son étiquette énergie médiane, de A à G ; la fiche d'une
  maison liste ses DPE, celle d'un immeuble n'en donne que la répartition.
  Le bâtiment est désigné par l'identifiant RNB du DPE, sinon par son point
  d'adresse à 5 m près : sur 1 715 DPE de huit lieux dont le RNB fait foi,
  la règle de l'adresse trouve le bon bâtiment 93 % du temps quand le point
  tombe dedans, 75 % entre 2 et 5 m, et se trompe une fois sur trois
  au-delà. « Ventes DVF » lit les ventes de 2021 à 2025 (fichiers DVF
  géolocalisées d'Etalab, parcelles du cadastre IGN) : parcelles vendues
  teintées par leur prix au m² médian, bâtiment posé dessus de la même
  couleur et cerné de cyan, ventes au survol et au clic, prix médian des
  maisons et des appartements dans le panneau. Le contour est un trait de
  2,5 px sur une carte graphique, d'un pixel sur un rendu logiciel
  (SwiftShader, llvmpipe), où compiler son shader gelait la page une
  quarantaine de secondes. Pas de DVF en
  Alsace-Moselle : la page le dit. Les deux couches sont datées, gardées
  avec la scène, et relues par « Reconstruire la scène ». Sans clé : API de
  l'ADEME et fichiers d'Etalab, sous Licence Ouverte 2.0, cités dans les
  crédits dès que leur couche est affichée.

- **Un décalage ne redétecte que la bande nouvelle.** Ce que les réseaux
  voient sur l'orthophoto (véhicules et piscines) est désormais gardé par
  rectangle de terrain, dans `cache/releves/`, et non plus seulement dans la
  couche d'un point : la couche d'un point se réunit des relevés qui
  couvrent son emprise, et seul ce qu'aucun ne couvre est détecté. Après une
  flèche (un quart de zone), les détections passent de 9,2 à 4,2 s à Gordes
  sur l'emprise par défaut, et de 64 à 23 s en zone de 1 000 m (CoreML, Mac
  M4) ; un point entre deux lieux déjà vus ne détecte plus rien, et une
  nouvelle version de la scène réutilise les relevés. Pour voir entier ce
  qui chevauche la limite de deux relevés, chacun détecte sur une image
  élargie d'une marge (12,8 m pour les véhicules, 25,6 m pour les
  piscines) : la première ouverture d'un lieu coûte 10 à 20 % de plus. Sur
  24 décalages autour de six centres de villes, la limite n'est pas plus mal
  vue que le reste. « Reconstruire la scène » efface aussi les relevés de
  l'emprise. Les couches déjà en cache restent servies telles quelles.

- **Décaler la scène d'un clic.** Quatre flèches, N, E, S et O, au bord de la
  vue, là où chaque point cardinal se trouve à l'écran ; elles tournent avec
  la vue, comme la boussole. Une flèche décale le point d'un quart du côté de
  la zone (89 m du nord au sud et 64 m d'est en ouest à Gordes, pour la zone
  par défaut) : un point pris à quelques dizaines de mètres près se rattrape
  sans retaper de coordonnées. La nouvelle scène s'ouvre avec la caméra au
  même endroit par rapport au point, et l'orbite arrêtée le reste. Le nouveau
  point est arrondi comme la clé du cache : un aller-retour retombe sur la
  scène de départ.

- **Une démo filmée.** `outils/demo-video.mjs` tourne la démo de la page
  dans un Chrome sans écran — la tour Eiffel en points LiDAR d'abord, puis
  orbite, toits mesurés, végétation, course du soleil et saisons, véhicules
  et piscines, l'abbaye du Mont-Saint-Michel — en trois formats : YouTube (1080p, panneau
  visible), LinkedIn (1080×1350, vue seule, texte court) et un
  GIF de quatorze secondes dans le README. Chaque image est
  capturée à horloge figée (requestAnimationFrame et performance.now repris
  à la page), si bien que l'orbite et l'ombre figée en mouvement sont celles
  de la page, à la cadence exacte de la vidéo. Muette : une voix off, la
  vôtre ou de synthèse, se monte sur demande, une phrase par séquence.

- **Le nuage de points LiDAR HD, et les ouvrages ajourés tels qu'ils sont
  mesurés.** Une nouvelle couche (`/api/nuage`) lit, après la scène, les
  points du bâti dans les dalles LiDAR HD de l'IGN — bâtiments, tabliers,
  sursol pérenne —, par plages d'octets, sans télécharger les dalles
  entières. La tour Eiffel, que la BD TOPO extrude en cubes de 99 m de côté
  et que le MNH perd au-dessus de 199 m, y est entière, des arches à
  l'antenne (321 m). Un bâtiment dont le LiDAR voit le sol à travers
  l'emprise, et une structure dedans, est un ouvrage ajouré : il est dessiné
  en points à la place de son volume — la tour Eiffel, l'Arc de Triomphe sous
  ses arches, la Grande Arche de La Défense, les verrières du Grand Palais et
  de Saint-Lazare, la Canopée des Halles, une cour que la BD TOPO couvre.
  Seuil mesuré sur 1 356 emprises autour de 21 lieux ; un bâtiment plus
  récent que le relevé LiDAR, qui n'y voit que le sol, garde son volume. Le
  reste du bâti, allégé, s'affiche au bouton « Nuage LiDAR ». La lecture
  prend 10 à 90 s à la première ouverture d'un lieu. Couche en version 2 :
  la fiche d'un bâtiment dessiné en points dit pourquoi — la part de son
  emprise où le LiDAR voit le sol et une structure, ou l'ouvrage ajouré dont
  il est un étage —, et il se désigne toujours au survol et au clic.

- **Les troncs s'effacent dans le feuillage.** Opaques d'un bout à l'autre,
  ils se lisaient comme des poteaux à travers des houppiers transparents à
  30 % — 2 009 arbres sur 2 160 en ont un à Gordes. Le tronc est désormais
  presque opaque au pied et s'efface en montant : il ancre l'arbre au sol et
  se perd dans le houppier. Comparé sur la même vue à un tronc à 60 %
  d'opacité, affiné ou absent ; son ombre portée reste celle d'un tronc
  plein.

- **La vue en mouvement allégée.** Pendant une orbite, un glisser ou un
  zoom, l'ombre portée n'est plus redessinée à chaque image : elle ne dépend
  que du soleil et de la scène, que la page surveille, et suit aussitôt
  l'heure ou une couche qui arrive. À Gordes en zone de 1 000 m, sur un Mac
  M1, l'orbite passe de 15 à 30 images par seconde, Notre-Dame à 1 000 m de
  30 à 60, sans rien changer à l'image. Si le mouvement rame encore (moins
  de 25 images par seconde), les arbres passent, le temps du mouvement, en
  formes simples de 36 faces au lieu de 200 — même emprise, même hauteur,
  mêmes couleurs —, et la forme détaillée revient à l'arrêt : Gordes à
  1 000 m y tourne à 60 images par seconde. La page le dit d'un message. Le
  conseil de masquer la végétation ne vient plus qu'ensuite, si la vue rame
  toujours.

- **Un conseil quand l'orbite rame.** Si l'orbite tombe sous 25 images par
  seconde (image médiane de plus de 40 ms sur 4 s), la vue propose de masquer
  la végétation, d'un clic. C'est elle qui pèse : sur un Mac M1, Gordes en
  zone de 1 000 m (19 312 arbres) tourne à 20 images par seconde avec elle,
  à 60 sans ; Notre-Dame à 1 000 m, à 30 avec elle, ne déclenche pas le
  conseil. Il n'est donné qu'une fois par page.

- **Chercher un lieu par son adresse ou son nom.** Un seul champ remplace
  la latitude et la longitude : il suggère, dès le troisième caractère, les
  adresses de la Base Adresse Nationale et les lieux nommés de l'IGN
  (« château de Chambord »), par le géocodage de la Géoplateforme, sans clé.
  Flèches et Entrée choisissent ; des coordonnées collées, dans un ordre ou
  dans l'autre, sont reconnues telles quelles. L'outre-mer, que les scènes
  ne couvrent pas, est écarté. Au-dessus des coordonnées, le panneau affiche
  le nom du lieu choisi, sinon la commune du point. Ce nom n'entre jamais
  dans l'URL : un lien partagé ne porte pas d'adresse lisible.

- **Les tours de refroidissement.** La BD TOPO n'en donne qu'un bâtiment
  rond et une hauteur, et le LiDAR ne voit pas leur coque : à Gardanne, la
  tour de 139 m sortait en bâtiment d'un étage « sous les arbres », avec une
  aiguille de 135 m en son centre. Un bâtiment rond de plus de 60 m que le
  LiDAR ne voit pas est désormais dessiné en coque hyperbolique, au galbe de
  convention (col à 0,58 fois le pied, aux quatre cinquièmes de la hauteur).
  Les centrales nucléaires restent absentes : la BD TOPO n'en contient rien.
- **Les détecteurs sur CoreML, hors conteneur.** Lancé sans Docker sur un
  Mac, le serveur fait tourner les réseaux des véhicules et des piscines sur
  CoreML : à Gordes, 0,8 s au lieu de 2,8 pour `rtmdet`, 5 s au
  lieu de 16 pour `yolo`, et des couches identiques à l'octet. Sur une zone
  de 1 000 m, piscines et véhicules sont prêts avec la scène (114 s) ; dans
  le conteneur, sur un autre lieu, `yolo` arrivait dix minutes après elle.
  `VUE3D_MOTEUR=processeur` s'en passe ; le conteneur, qui n'a pas CoreML, ne
  change pas.
- **Deux scripts de lancement** : `run_docker.sh` repart de zéro dans
  Docker avec les deux détecteurs ; `run_macOS_CoreML.sh` lance le
  service sans Docker, détecteurs sur CoreML, et refuse de démarrer si le
  conteneur tient déjà le port.
- **Un bouton « ↻ Reconstruire la scène »** dans le panneau. Il relit à
  l'IGN la scène et toutes ses couches (monuments, ouvrages, véhicules,
  piscines, panneaux), d'après ses données du moment : le dossier est mis
  de côté, la page rechargée le reconstruit avec sa barre d'attente, et si
  l'IGN ne répond pas, l'ancienne scène revient, complète. Pour ne pas
  charger la Géoplateforme, une même scène ne se reconstruit qu'une fois
  toutes les 10 minutes, et pas pendant qu'elle ou une de ses couches se
  calcule ; le refus dit pourquoi. Route : `POST /api/reconstruire`.

### Modifié

- **Sur téléphone et sur l'écran d'une voiture, la vue prend tout l'écran.**
  Sous 780 px de large ou 520 px de haut, le panneau passait au-dessus de la
  vue et lui prenait près de la moitié de l'écran (380 px sur 844 sur un
  iPhone) ; c'est désormais un tiroir, ouvert par ☰ et refermé par ×, Échap
  ou un toucher à côté. Un bâtiment touché ouvre sa fiche par « Voir la
  fiche », une parcelle vendue ses ventes. Au doigt, l'aide parle de pincer
  plutôt que de molette, et boutons et champs grandissent.
  - Un bouton plein écran, sur la vue sous la boussole ; en plein écran, le
    panneau passe aussi en tiroir. Absent sur l'iPhone, qui n'a pas l'API :
    la page ajoutée à l'écran d'accueil s'y ouvre sans barre.
  - Le drone quitte les boutons d'affichage pour la vue, sous le plein
    écran : il est de la navigation. Sur un écran tactile, deux croix de
    touches à l'écran le pilotent comme le clavier.
  - Corrigé : sur un téléphone en paysage, la vue gardait la largeur de son
    canvas et débordait de l'écran, boussole et crédits coupés. Les
    infobulles ne sortent plus de la vue.

- **La page s'ouvre en zone de 1 000 m.** Sans `zone=` dans l'URL, elle
  demande la plus grande zone plutôt que l'emprise de 356 m du serveur : la
  première construction y prend 4 s à Gordes et 6 s à Strasbourg sur un Mac
  M4. Les liens déjà partagés sans zone s'ouvrent donc en 1 000 m. Le
  sélecteur propose 350, 500, 700 et 1 000 m ; l'API, sans `zone=`, garde son
  emprise de 356 m et ses scènes en cache. Les fichiers exportés portent
  toujours leur zone dans leur nom (`-z1000`).

- **L'essai dans le navigateur fait voler le drone.**
  `outils/essai-navigateur.mjs` le fait décoller, avancer deux secondes, lit
  sa vitesse, puis vérifie qu'Échap rend la main à la souris.

- **Une tuile refusée se redemande une fois.** La Géoplateforme oppose de
  loin en loin un 404 à une tuile d'orthophoto qui existe (au zoom 16 à
  Gordes, servie cinq fois de suite ensuite) : le trou restait dans la photo
  de l'anneau. L'horizon fait de même avant de tenir une tuile pour absente.

- **L'essai dans le navigateur clique « DPE » et « Ventes DVF ».**
  `outils/essai-navigateur.mjs` les allume, attend leur section du panneau
  et relève la fiche du bâtiment visé, puis les éteint avant le décalage :
  il lit désormais aussi l'ADEME, le cadastre et les fichiers DVF.

- **L'orbite tourne à 60 images par seconde dans une forêt.** À
  Porquerolles en zone de 1 000 m (17 613 houppiers), sous Metal, fenêtre de
  1 728 × 1 080 en Retina, orbite en marche, deux essais alternés, vue par
  défaut et vue rapprochée : 47-50 et 35-37 images par seconde avant, 60 et
  60 après. Deux changements :
  - Les houppiers forment un maillage indexé : chaque sommet d'anneau est
    écrit une fois, et non une fois par face qui le touche, et les triangles
    dégénérés contre le sommet et le centre du dessous disparaissent (180
    faces par houppier au lieu de 200) ; les troncs perdent leurs couvercles,
    l'un dans le feuillage, l'autre sous le sol. À lui seul : 56-59 et 50-53
    images par seconde. La page s'affiche en 0,8 à 0,9 s au lieu de 1,2 à
    1,7, ses tâches longues tombent de 1,3-1,6 s à 0,6-0,8 s, les tableaux
    de la végétation de 400 à 100 Mo, le tas JavaScript de 560 à 180 Mo.
  - La végétation est découpée en tuiles de 125 m. En mouvement, une tuile à
    plus de 200 m de la caméra passe en forme simple ; à l'arrêt, tout
    redevient détaillé. Une tuile hors du champ n'est plus dessinée. Toute la
    végétation ne passe en forme simple, comme avant, que si la vue rame
    encore.
  À l'arrêt, rien ne change à l'œil, à deux détails près, mesurés à caméra
  et soleil fixes : 4 % des pixels bougent d'au plus 8 niveaux sur 255 (le
  décalage de l'ombre reçue suit des normales lissées), et une route ou un
  cours d'eau sous les arbres se voit plus souvent par transparence, les
  tuiles se dessinant de la plus lointaine à la plus proche.
- **Toitures et houppiers se calculent dix fois plus vite.** Chaque
  bâtiment relisait la grille MNH entière, en Python, et la segmentation des
  arbres la parcourait toute à chaque passe. Sur Gordes en
  zone de 1 000 m (672 bâtiments, 19 312 houppiers), le calcul passe de 100 s
  à 8,5 s, et la scène entière, lectures comprises, de 114 s à 17 s. La
  scène est la même à l'octet : son format et son cache ne changent pas.
- **Une scène se construit quatre à quinze fois plus vite.** De la demande à
  la scène servie, cache vide, au calme, médianes de trois essais alternés
  sur un Mac M4 hors conteneur : Gordes 5,7 s → 0,84 s ; Gordes en zone de
  1 000 m 16,7 s → 3,9 s ; Strasbourg en zone de 1 000 m 42,3 s → 6,3 s.
  Dans le conteneur, mêmes conditions : Gordes 7,8 s → 1,0 s ; Gordes en zone
  de 1 000 m 24,6 s → 3,9 s ; Strasbourg en zone de 1 000 m 67,5 s → 4,5 s.
  La scène est la même à l'octet (horodatage des réponses WFS mis à part) :
  ni son format ni le cache ne changent.
  - Les seize lectures de la Géoplateforme partent ensemble, huit requêtes
    au plus en cours pour tout le service : en zone de 1 000 m, environ 3 s
    au lieu de 11 à 14 s. Pendant l'attente, la page nomme celles qu'on
    attend encore (« étape 14 sur 18 : hauteurs du sursol, orthophoto et
    1 autre »).
  - Les toitures se calculent sur un bassin de processus, un par cœur et
    seize au plus (`VUE3D_TOITS_PROCESSUS`, 1 pour aucun), qui naît au
    démarrage du service ; sur un cœur, chaque toit se calcule déjà cinq
    fois plus vite. Strasbourg en zone de 1 000 m : 28 s de toitures avant,
    environ 1 s au bassin. La scène arrive toujours d'un seul tenant : une
    couche des toits à part, calculée du centre vers le bord, a été évaluée
    puis écartée (1 à 3 s à gagner, au prix de deux invariants).
  - Les houppiers se calculent trois à cinq fois plus vite, et pendant les
    toitures du bassin, qu'ils ne lisent pas.
  - Tout le calcul (toitures, houppiers et le reste), bassin chaud, au
    calme : Strasbourg en zone de 1 000 m 30 s → 1,25 s ; Gordes en zone de
    1 000 m 5,5 s → 0,69 s.
- **Véhicules et piscines arrivent jusqu'à six fois plus tôt.** L'orthophoto
  à 0,2 m, que chaque détection relisait, est lue une seule fois, ses tuiles
  ensemble, et chaque réseau reçoit plusieurs tuiles à la fois (au
  processeur, jamais plus d'appels que la moitié des cœurs). Hors conteneur
  sur CoreML, au calme, depuis la demande de la scène, médianes de trois :

  | | piscines | `rtmdet` | `yolo` |
  |---|---|---|---|
  | Gordes | 5,7 → 1,8 s | 5,7 → 2,4 s | 9,8 → 6,4 s |
  | Gordes, zone de 1 000 m | 16,8 → 5,2 s | 25,9 → 9,1 s | 73 → 41 s |
  | Strasbourg, zone de 1 000 m | 42,6 → 6,5 s | 42,7 → 9,7 s | 73 → 39 s |

  Dans le conteneur, au processeur, mêmes conditions :

  | | piscines | `rtmdet` | `yolo` |
  |---|---|---|---|
  | Gordes | 7,9 → 3,2 s | 11,4 → 7,0 s | 46 → 28 s |
  | Gordes, zone de 1 000 m | 27,7 → 12,5 s | 73 → 36 s | 5 min 37 → 3 min 21 |
  | Strasbourg, zone de 1 000 m | 68 → 13 s | 82 → 35 s | 5 min 30 → 3 min 08 |

  Les couches sont les mêmes à l'octet. Au processeur, donc dans le
  conteneur, les détections s'interrompent tant qu'une scène se construit,
  30 s au plus par tuile, pour lui laisser les cœurs ; deux orthophotos lues
  d'avance au plus restent en mémoire. Le service en demande davantage avec `tous` : dans le
  conteneur, 1,2 Go au pic sur l'emprise par défaut au lieu de 0,8 ; 1,9 à
  2,0 Go en zone de 1 000 m au lieu de 1,4.
- **La page affiche une scène deux à trois fois plus vite.** De la réponse
  du serveur à la première image complète, scène en cache, Chrome sur un Mac
  M4, médianes de trois essais alternés : Gordes 0,51 s → 0,20 s ; Gordes en
  zone de 1 000 m 1,8 s → 0,56 s ; Strasbourg en zone de 1 000 m 2,4 s →
  0,88 s. La végétation s'écrit dans des tableaux typés, normales et sphères
  englobantes se calculent sans les objets intermédiaires de three.js, une
  surface de toit mesurée ne recoupe plus l'emprise entière à chaque maille,
  et les programmes du GPU se compilent pendant que le serveur répond. À
  l'arrivée des ouvrages et des monuments, l'image ne se fige plus que 0,07 s
  à Gordes en zone de 1 000 m au lieu de 1,7 s, et 0,2 s à Strasbourg au
  lieu de 1,4 s. Les géométries affichées sont les mêmes à l'octet.
- **La page demande sa scène en même temps que three.js**, et l'orthophoto
  et les couches à part dès la scène reçue, avant de construire ses
  maillages. Le gain se limite à un aller-retour par couche en local ; sur un
  lien lent, les couches ne prennent plus de bande passante à la scène.
- **La barre d'attente avance au rythme réel de la construction** :
  lectures 50 %, toitures 30 %, houppiers 20 %, d'après les durées mesurées
  à Gordes et à Strasbourg en zone de 1 000 m. Les lectures finissant
  désormais en 3 s environ, elle restait à 89 % pendant tout le calcul.
- **Le navigateur revalide la scène et ses couches à chaque visite**, au
  lieu de les garder un jour : une scène reconstruite apparaît aussitôt.
  Tant que le fichier n'a pas été réécrit, la réponse est un 304 sans
  corps, un aller-retour.

### Corrigé

- **Une cour n'est plus un ouvrage ajouré.** À Châlons-en-Champagne, un
  immeuble de 95 logements était dessiné en points : sa seule emprise BD TOPO
  couvre ses ailes et la cour qu'elles entourent, où le LiDAR voit le sol
  (33 %). Un bâtiment n'est plus ajouré que si le LiDAR voit le sol SOUS une
  structure — treillis, verrière, arche : 21 à 99 % pour la tour Eiffel,
  l'Arc de Triomphe, la Grande Arche, les verrières du Grand Palais et de
  Saint-Lazare, la Canopée des Halles ; 5 à 12 % pour les cours ouvertes,
  16 % au plus pour un bâtiment ordinaire, sur 1 009 emprises autour de
  quinze lieux. Une emprise de moins de 50 m², une fois son pourtour retiré,
  n'est plus jugée. Couche du nuage en version 3.

- **La page réessaie seule quand la scène n'est pas disponible.** Après un
  503 (un service de l'IGN n'a pas répondu) ou une connexion coupée (le
  serveur relancé pendant l'attente, que Firefox annonçait par « NetworkError
  when attempting to fetch resource »), elle affiche la cause et redemande
  la scène après 30 s, 1 min, 2 min puis 5 min, huit fois au plus : il
  n'est plus besoin de la recharger. Le 2 octobre 2026, la Géoplateforme a
  mis plus de dix minutes à se remettre. Un point invalide ou hors de France
  n'est pas réessayé.
- **`run_macOS_CoreML.sh` démarre sur un clone neuf.** Lancé avec les deux
  détecteurs par défaut, il s'arrêtait aussitôt : les réseaux ne sont pas
  dans le dépôt, seule l'image Docker les fabriquait. Au premier lancement,
  il les exporte désormais lui-même (`outils/preparer_modeles.sh`, une
  minute environ sur un Mac M4), avec les versions de l'image : RTMDet-R
  identique à l'octet, YOLO à la date d'export près. Il crée aussi le
  `.venv` en Python 3.12 et y installe les dépendances, et refuse un
  `.venv` dans une autre version (en 3.14, 0 houppier) : seul prérequis,
  uv ou python3.12. L'erreur, pour qui lance le serveur autrement, donne la
  commande d'export.
- **Une scène en échec ne lance plus de requête.** Quand une lecture
  échoue, celles qui attendent leur place ne partent plus et celles en cours
  ne réessaient plus : dans un scénario rejoué hors réseau, 16 requêtes
  partaient, dont 7 après l'échec, contre 8 et aucune depuis. Le message
  d'erreur nomme la lecture en panne. Il en va de même des tuiles de
  l'orthophoto des détections.
- **La suite de tests n'appelle plus la Géoplateforme.** Une application de
  test lançait la vraie lecture des ouvrages.
- **Une cheminée posée sur un bâtiment n'est plus effacée.** Un point de la
  BD TOPO dans une emprise bâtie était laissé au toit du bâtiment, quelle que
  soit sa hauteur : la cheminée de 295 m de la centrale de Provence, à
  Gardanne, disparaissait dans son socle de 32,8 m. Elle n'est plus écartée
  que si elle ne dépasse pas le bâtiment (de 15 %) ou si la hauteur du
  bâtiment est inconnue. Sur 17 points en bâtiment de hauteur déclarée autour
  de quatorze sites industriels, un seul tenait vraiment sous son toit.
- **Les très hautes cheminées gardent leur largeur.** Le LiDAR en perd le
  sommet (Gardanne culmine à 155 m dans le MNH, Porcheville à 92 m pour
  220 m) : leur rayon mesuré était jeté, et la page les dessinait en aiguille
  de 4 m de rayon au plus. Le fût, isolé, donne désormais sa largeur —
  environ 9 m de rayon à Gardanne.

## Scène v13 — 30 septembre 2026

### Ajouté

- **Une zone plus grande, au choix.** Le sélecteur « Zone » du panneau, ou
  `zone=` dans l'URL, fixe le côté nord-sud de la scène, de 150 à 1 000 m
  (arrondi à 50 m). L'emprise par défaut (~356 m) ne change pas et garde son
  cache. Autour d'un site de la vallée de la chimie à Lyon, 1 000 m donnent 301
  bâtiments, 17 réservoirs et 4 constructions élevées contre 50, 7 et 2 ; la
  construction prend environ cinq minutes. L'anneau de relief, le brouillard,
  le recul de la caméra et les ombres suivent la taille de la zone.

### Corrigé

- **Une lecture WFS n'est plus tronquée à 5 000 objets.** Le service s'arrête
  là sans erreur (5 000 bâtiments rendus sur 9 948 au centre de Paris).
  L'emprise est désormais coupée en quatre jusqu'à ce que chaque morceau
  tienne en une réponse.
- **Les véhicules d'une zone élargie sont détectés à 0,2 m.** L'orthophoto
  des détections était plafonnée à 2 048 px : à 1 000 m elle revenait à
  0,49 m, les voitures y étaient 2,5 fois trop petites et presque toutes
  écartées (une dizaine). Lue en tuiles, elle garde sa résolution : 301
  véhicules au même endroit.
- **La mosaïque d'orthophoto garde ses proportions au-delà de 2 048 px.** Ses
  deux côtés étaient plafonnés chacun de son côté, ce qui l'aurait étirée.

- **Le château de Chambord n'est plus réduit à ses terrasses.** Son donjon et
  ses tours, un tiers de l'emprise, étaient pris pour « un arbre au-dessus du
  toit » et écartés. Là où l'orthophoto ne voit pas de vert, ce niveau haut
  est le bâtiment : il reçoit sa forme mesurée au LiDAR. 26 bâtiments sur
  1 516 y gagnent, dont un immeuble d'Annecy de 22,5 m dessiné à 3,7 m.
- **Un toit résumé ne dépasse plus de son bâtiment.** Posé sur sa boîte
  entière, il débordait de 31 % de l'emprise en médiane (391 toits, huit
  lieux) : vu du ciel, un rectangle de photo aérienne plus grand que la
  maison. Il est découpé sur l'emprise, pignons compris — une tour ronde
  d'OpenStreetMap porte un toit rond.
- **Les toits plats portent la photo aérienne**, comme ce que les corps de
  toit laissent à découvert, au lieu de la couleur des murs.
- Les marches d'une surface mesurée prennent la teinte du toit, plus celle
  des murs : les tours coniques ne se mouchettent plus d'orange.
- **Chaque détection s'affiche dès qu'elle est prête.** La page attendait
  la couche entière — véhicules des deux détecteurs et piscines, jusqu'à
  quarante secondes dans le conteneur avec `tous` — avant de rien montrer.
  Les piscines ont maintenant leur fichier et leur route (`/api/piscines`),
  chaque détecteur de véhicules le sien (`/api/vehicules?detecteur=…`), et
  la page les demande l'un après l'autre, du rapide au lent, en dessinant
  chaque couche à son arrivée ; `/api/sante` lui dit les détecteurs du
  service. La couche des véhicules passe en version 3.
- **La couche des véhicules et des piscines n'est plus gardée un jour par le
  navigateur.** À la même adresse, elle change avec le détecteur du service
  et avec sa version : après une reconstruction de l'image, un lieu déjà
  visité montrait encore ses véhicules sans ses piscines. Elle est
  maintenant revalidée à chaque demande, le serveur répondant 304 tant que
  rien n'a changé.

### Ajouté

- **Un lien « Recentrer la scène sur ce bâtiment »** : la scène est
  toujours cadrée sur son point, et un bâtiment coupé par le bord se lit
  mieux au centre de la sienne. Un clic sur un bâtiment épingle son
  infobulle, qui ne suit plus la souris et porte ce lien et celui de Street
  View, jusqu'au prochain clic sur la scène ; la fiche du panneau les a
  aussi.
- **Les véhicules de l'orthophoto, en option.** Lancé avec
  `VUE3D_VEHICULES=rtmdet`, `yolo` ou `tous`, le service lit les véhicules
  sur l'orthophoto à 0,2 m avec un réseau à boîtes orientées, et la vue les
  pose en volume, à leur couleur, sur la pente. Une couche à part
  (`/api/vehicules`), calculée après la scène et gardée dans un fichier au nom
  du détecteur ; la scène ne change pas, son cache non plus. Par défaut
  (`aucun`), rien ne change : ni dépendance, ni poids, même image. Mesuré sur
  Gordes et Carcassonne : 91 et 178 véhicules pour `rtmdet` en 3 à 6 s, 146
  et 140 pour `yolo` en 14 à 35 s, 169 et 188 pour les deux ensemble. Le
  LiDAR, lui, ne voit pas les véhicules (0,0 m sur un parking plein), et
  l'analyse d'image classique en retrouvait 8 sur 61.
- **Les panneaux solaires, en option** (`VUE3D_PANNEAUX=oui`). Pas un
  réseau de plus : le registre OpenPVMapper (G. Kasmi, CC-BY 4.0), où
  DeepPVMapper a relevé 471 449 installations en toiture sur la BD ORTHO de
  toute la France, est téléchargé à la construction de l'image et rangé
  dans une base SQLite à index spatial (119 Mo). Chaque installation est
  posée sur le toit tel que la vue le dessine, avec sa surface, sa puissance
  et l'année de la photo. Les poids publiés du réseau lui-même ont été
  essayés d'abord : 79 % d'exactitude sur leur propre jeu de test, rien de
  trouvé sur Gordes ni Carcassonne — on lit le résultat des auteurs.
- **Les piscines avec.** La même option lit aussi les piscines de
  l'orthophoto — la BD TOPO n'a pas celles des particuliers — et la vue les
  pose en bassins, à la couleur de leur eau : 13 à Gordes et 9 à Carcassonne
  pour `rtmdet`, 8 et 8 pour `yolo`, 14 et 9 pour les deux, en une
  demi-seconde de plus. Des 21 taches bleues des deux orthophotos, toutes
  des piscines, `rtmdet` en couvre 20. La couche passe en version 2 : elle
  est recalculée à la première ouverture de chaque lieu, les scènes non.
- `outils/exporter_vehicules.py` convertit les réseaux en ONNX à la
  construction de l'image — leurs poids ne sont pas dans le dépôt —, et
  `outils/mesure_vehicules.py` rejoue la mesure sur des lieux réels.
- `outils/verifier-geometrie.mjs` : exécute sous Node les fonctions
  géométriques de la page et vérifie orientation, fermeture et volumes ; il
  couvre aussi les volumes des véhicules et leur pose sur une pente.

## Scène v12 — 30 septembre 2026

### Corrigé

- **Plus de végétation plus haute que les monuments.** À Notre-Dame de Paris,
  les flèches des grues du chantier, au-dessus des arbres des quais, sortaient
  en houppiers de 52 à 88 m — plus hauts que les tours (69 m) —, et le débord
  des tours sur leur emprise en houppiers et en masses de 60 à 66 m. Hors des
  forêts BD TOPO, où les vrais arbres montent à 43 m (sapins des Vosges), le
  sursol de plus de 40 m n'est plus dessiné. Seuil fixé sur 22 lieux, dont six
  forêts.
- **Plus d'arbres dans l'eau.** Le laser ne revient pas de l'eau : entre deux
  quais, le modèle de hauteur lit leur hauteur en pleine rivière. 438 des
  1 175 houppiers de la scène de Notre-Dame étaient plantés dans la Seine,
  verte à l'orthophoto ; il en reste 807, sur les quais et dans les squares.
  Les étendues d'eau permanentes sortent du sursol, en retrait de 3 m sur la
  rive pour garder le feuillage qui la surplombe. Même effet à Strasbourg, à
  Lyon, au Pont du Gard.

### Limites connues

- En forêt, où rien n'est plafonné, un arbre accroché à une falaise garde une
  hauteur comptée depuis le pied de la paroi : 7 houppiers de 42 à 60 m à
  Rocamadour.
- Le plafond efface aussi ce qui dépasse d'un bâtiment hors de son emprise,
  comme le toit du Stade de France, qui n'était qu'une couronne de masses.

## Scène v11 — 30 septembre 2026

### Ajouté

- **Réservoirs et constructions ponctuelles** de la BD TOPO, dans la scène
  (`vue3d/constructions.py`) : citernes et châteaux d'eau montés à leur
  hauteur, torchères, cheminées, antennes et mâts d'éclairage. Hauteur BD
  TOPO, à défaut LiDAR ; l'infobulle dit laquelle. Bouton **Réservoirs, mâts**.
- **Les citernes sortent du sursol.** Sur quatre parcs de stockage, 2 426
  houppiers et masses sur 5 400 étaient posés sur l'un des 156 réservoirs ; à
  Feyzin, il en reste 82 sur 545.
- **Couche des ouvrages**, chargée après la scène (`vue3d/ouvrages.py`,
  `GET /api/ouvrages`) : murs, ponts, voies ferrées et terrains de sport. La
  hauteur d'un mur ou d'un pont est l'altitude de ses sommets BD TOPO moins le
  relief : 30 murs de rempart de 3 à 25 m à Carcassonne, l'aqueduc du Pont du
  Gard à 47,8 m du Gardon. Les masses de sursol qu'un mur ou un tablier
  explique lui laissent la place. Bouton **Murs, ponts, rails**.
- La couche des ouvrages a sa propre version (`OUVRAGES_VERSION`), dans le nom
  de son fichier de cache : la changer ne reconstruit aucune scène.
- Deux lieux d'exemple : le Pont du Gard et le parc de stockage de la
  raffinerie de Feyzin.
- `outils/mesure_constructions.py`, pour refaire les mesures qui ont fixé les
  seuils.

### Modifié

- La construction d'une scène compte 18 étapes au lieu de 16.
- Le cache sert les couches chargées après la scène — monuments OSM, ouvrages
  — par un même chemin, avec un bassin de fils par source.
- Extrait OpenStreetMap des lieux d'exemple rafraîchi au 30 septembre : le
  Mont-Saint-Michel y passe de 37 à 31 parties, OSM ayant retiré la Porte du
  Roi et cinq parties sans nom. Les règles de remplacement tiennent.

### Limites connues

- Un pont n'est que son tablier : la BD TOPO ne décrit ni piles ni arches.
- Éoliennes, croix, calvaires et murs de soutènement ne sont pas dessinés.

## Scène v10 — 30 septembre 2026

### Modifié

- **Bâtiments coupés au bord de la scène** (`vue3d/batiments.py`). Le WFS rend
  un bâtiment entier dès qu'il touche l'emprise, mais la grille des hauteurs
  s'arrête à son bord : le château de Versailles, une emprise plus grande que
  la scène, n'était qu'une dalle sous la photo aérienne. Coupé à 1,25 m du
  bord, il est mesuré comme les autres ; sa fiche le dit.
- Les cours intérieures restent ouvertes, murs compris.
- Le lieu par défaut devient le village de Gordes.
- Le bouton « Monuments OSM » n'apparaît que si la vue en dessine des parties.

## Scène v9 — 28 septembre 2026

### Modifié

- **Les monuments OSM deviennent une couche à part** (`GET /api/monuments`),
  demandée une fois la scène affichée : OpenStreetMap répond de 0,6 s à plus
  de 100 s et tombe parfois, la scène ne l'attend plus et n'échoue plus avec
  lui.
- Extrait OSM embarqué pour les lieux d'exemple du README : ils n'attendent
  jamais Overpass.

### Corrigé

- L'orbite démarre avec la scène, et non avec la page.

## Scène v8 — 28 septembre 2026

### Ajouté

- **Toits en pans** (`vue3d/pans.py`) : là où le toit résumé s'écarte du LiDAR
  de plus de 0,7 m, des plans ajustés au modèle de hauteur, fermés par leurs
  murs. Un volume est vérifié fermé ou n'est pas publié. 87 % des toits
  proposés à Gordes, 55 % à Strasbourg, à 8-12 cm du LiDAR.
- Suivi de la construction d'une scène, étape par étape
  (`GET /api/avancement`).
- Guide du contributeur (`CONTRIBUTING.md`) et outils de mesure du prototype
  LoD2 des toitures.

### Modifié

- Le bouton « Toits mesurés » est allumé au départ.

### Corrigé

- « Ma position » recentre la scène quand on en est sorti.
- Chemin de cache absolu : en local, l'orthophoto répondait 404.

## Scène v7 — 28 septembre 2026

### Corrigé

- Profil minimal publié pour les bâtiments illisibles : une cabane sous les
  arbres retombait sur des hauteurs BD TOPO contaminées par la canopée (8,1 m
  de murs pour 3 m).
- Les hauteurs BD TOPO ne sont plus relevées du terrain médian : la pente
  était comptée deux fois.

## Scènes v1 à v6 — 27 septembre 2026

### Ajouté

- **Première version** : bâtiments BD TOPO et toits mesurés au LiDAR HD,
  houppiers segmentés arbre par arbre sur le modèle de hauteur à 0,5 m, relief
  RGE ALTI drapé de la photo aérienne, course du soleil et ombres portées.
  Cache disque par point : une scène est complète ou n'existe pas.
- v2 : anneau de relief grossier sur 2 km de côté autour de la scène.
- v3 : surface mesurée du toit, là où le toit résumé s'écarte du LiDAR.
- v4 : étendues et cours d'eau de la BD TOPO.
- v5 : lignes à haute tension et hauteur de leurs pylônes.
- v6 : monuments en 3D d'OpenStreetMap (`building:part`), là où le LiDAR
  manque — l'abbaye du Mont-Saint-Michel, flèche comprise.
- Routes en rubans sur le relief, fond Plan IGN, crédits selon les sources
  affichées, lieux à essayer.
