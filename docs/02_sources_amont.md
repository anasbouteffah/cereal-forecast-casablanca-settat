# Étape 2 — Sources en amont (upstream)

Projet : prévision précoce de la production céréalière en zone bour, région Casablanca-Settat.
Objectif de l'étape : pour chaque donnée dont le système a besoin (exigences F1 et F2), choisir une source réelle et répondre aux cinq questions du cours : volume, fréquence, format, sécurité, conformité.

## 1. Principe retenu : une source de vérité par indicateur

Chaque indicateur est calculé à partir d'une seule source. Les autres sources servent de secours ou de contrôle qualité, mais ne sont jamais mélangées dans le calcul.
Raison : un écart à la normale n'a de sens que si la campagne en cours et la normale viennent de la même source. Mélanger deux sources de résolutions différentes (5 km et 55 km) créerait de fausses anomalies.

| Indicateur | Source de vérité | Rôle des autres sources |
|---|---|---|
| Pluie (Q2) | CHIRPS v3 | NASA POWER : contrôle qualité et secours |
| Température | NASA POWER | — |
| Végétation (Q3) | MODIS MOD13Q1 (NDVI) | VIIRS ou Sentinel-2 : remplaçant si MODIS s'arrête |
| Superficie, production, rendement (Q1, Q4) | HCP (annuaires et monographies) | DSS : si les données deviennent accessibles |
| Limites des provinces | geoBoundaries ou GADM (à choisir) | — |

## 2. Les cinq questions, source par source

### 2.1 CHIRPS v3 — pluie
| Question | Réponse |
|---|---|
| Volume | Petit : environ 800 pixels de 5 km sur la région, quelques millions de valeurs sur 30 ans |
| Fréquence | Quotidienne ou par pentade (5 jours). Version « prelim » environ 2 jours après, version finale environ 3 semaines après |
| Format | Raster (GeoTIFF ou NetCDF) |
| Sécurité | Aucun compte nécessaire |
| Conformité | Domaine public |

Conséquence pour le pipeline : les valeurs « prelim » de la campagne en cours doivent être remplacées par les valeurs finales quand elles sont publiées (mise à jour des données déjà chargées).

### 2.2 NASA POWER — température (et contrôle de la pluie)
| Question | Réponse |
|---|---|
| Volume | Très petit : quelques points par province, une valeur par jour |
| Fréquence | Quotidienne, latence de 2 à 7 jours |
| Format | JSON ou CSV via une API REST |
| Sécurité | Aucune clé d'API |
| Conformité | Données ouvertes, citation de la NASA demandée |

Usage du contrôle qualité : si la pluie CHIRPS d'une semaine s'écarte fortement de celle de NASA POWER, le pipeline le signale.

### 2.3 MODIS MOD13Q1 — NDVI
| Question | Réponse |
|---|---|
| Volume | Gros si on télécharge les tuiles complètes. Petit si on télécharge seulement l'emprise de la région et la bande NDVI |
| Fréquence | Une image composite tous les 16 jours, depuis 2000 |
| Format | Raster (GeoTIFF via AppEEARS) |
| Sécurité | Compte NASA Earthdata gratuit. Les identifiants ne doivent jamais être écrits dans le code ni dans GitHub (variables d'environnement) |
| Conformité | Aucune restriction d'utilisation ni de redistribution |

Choix : téléchargement de l'emprise de la région via l'API AppEEARS, puis agrégation par province réalisée par le pipeline (statistiques zonales). Le pipeline doit aussi :
- utiliser la bande de qualité pour écarter les pixels nuageux ;
- idéalement, ne garder que les pixels de terres cultivées (masque d'occupation du sol), pour que les forêts et les villes ne faussent pas la moyenne.

### 2.4 HCP — superficie, production et rendement des céréales
| Question | Réponse |
|---|---|
| Volume | Très petit : une ligne par campagne (et par province quand c'est disponible) |
| Fréquence | Annuelle, publiée avec un ou deux ans de retard |
| Format | PDF bilingue (français et arabe), tableaux à extraire |
| Sécurité | Aucune |
| Conformité | Données publiques, citer le HCP. Aucune donnée personnelle, donc la loi 09-08 ne s'applique pas |

Points de qualité à traiter :
- Unités : une même ligne peut être étiquetée « Qx » en français et « tonnes » en arabe. Le pipeline doit vérifier et harmoniser (1 tonne = 10 quintaux).
- Découpage administratif : la région Casablanca-Settat existe depuis 2015. Avant, les données sont publiées pour les anciennes régions et provinces. La série régionale doit être reconstruite en additionnant les provinces qui forment la région actuelle (liste à vérifier).

### 2.5 Limites des provinces
| Question | Réponse |
|---|---|
| Volume | Un seul fichier, quelques Mo |
| Fréquence | Statique (à mettre à jour seulement en cas de nouveau découpage) |
| Format | Shapefile ou GeoJSON |
| Sécurité | Aucune |
| Conformité | À vérifier selon la source choisie (licence de geoBoundaries ou de GADM) |

## 3. Décision sur les rendements : série régionale d'abord

1. On construit d'abord la série régionale (superficie, production, rendement), dont la disponibilité est la plus sûre.
2. On fait fonctionner tout le pipeline et la prévision au niveau régional.
3. On ajoute les provinces seulement si les monographies donnent une série suffisante.

Raison : c'est la réponse directe au risque principal de l'étape 1. Si les données provinciales manquent, le projet reste terminé et utile.

## 4. Points ouverts pour les étapes suivantes
- Vérifier les dates de couverture de MODIS (satellite Terra en fin de mission) et préparer le remplaçant.
- Choisir la source des limites des provinces et vérifier sa licence.
- Lister les provinces qui composent la région depuis 2015 et les anciennes régions correspondantes.
- Mesurer le volume réel de l'extraction AppEEARS pour la région.
