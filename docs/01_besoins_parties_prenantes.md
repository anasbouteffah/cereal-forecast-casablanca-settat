# Étape 1 — Exigences du projet

Projet : prévision précoce de la production céréalière en zone bour, région Casablanca-Settat.

## 1. Exigences métier (business requirements)

**BR1. Renforcer la souveraineté alimentaire en anticipant le volume de la récolte céréalière.**

- Pourquoi : quand la récolte nationale est faible, l'État doit compléter par des importations et ajuster ses stocks et son budget. Plus l'estimation de la récolte arrive tôt et plus elle est fiable, plus ces décisions peuvent être prises à temps.
- Indicateur de succès : une estimation de la production régionale disponible dès la fin de l'hiver, avant la récolte, avec une marge d'erreur connue.

## 2. Exigences des parties prenantes (stakeholder requirements)

**Partie prenante :** analyste de la Direction Régionale de l'Agriculture (DRA) de Casablanca-Settat, chargé du suivi de la campagne agricole et de la remontée des estimations vers l'administration centrale.

**Son besoin :** disposer tôt dans la campagne d'une estimation fiable de la production céréalière de la région, avec les signaux qui l'expliquent (pluie, végétation).

| # | Question de l'analyste | Livrable attendu | Indicateur |
|---|---|---|---|
| Q1 (principale) | Quelle production céréalière peut-on attendre cette année, par province ? | Prévision par province et pour la région, avec une marge d'incertitude | Production prévue (tonnes) = rendement prévu (q/ha) × superficie semée (ha) |
| Q2 | La pluviométrie de la campagne est-elle au-dessus ou en dessous de la normale ? | Carte et tableau par province | Cumul de pluie depuis le 1er septembre, écart en % à la normale |
| Q3 | La végétation est-elle meilleure ou moins bonne que les années précédentes à la même date ? | Courbe de la campagne en cours comparée aux années passées | Anomalie de NDVI |
| Q4 | Quelles provinces pèsent le plus sur le déficit attendu ? | Classement des provinces | Écart de production prévue par rapport à la moyenne, en tonnes et en % |

Q2 et Q3 servent à la fois d'indicateurs d'alerte et de variables d'entrée pour la prévision de Q1.

## 3. Exigences système (system requirements)

### Exigences fonctionnelles (ce que le système doit faire)

- F1. Collecter automatiquement la pluie, la température et le NDVI par province.
- F2. Intégrer les statistiques historiques de superficie et de rendement des céréales.
- F3. Calculer les indicateurs de Q2 et Q3 (cumul, écart à la normale, anomalie de NDVI).
- F4. Produire une prévision de production par province et pour la région, avec une marge d'incertitude.
- F5. Afficher le tout dans un tableau de bord et signaler les provinces en fort déficit.

### Exigences non fonctionnelles (comment le système le fait)

- NF1. Fréquence : mise à jour hebdomadaire des indicateurs, de novembre à juin ; prévision de production mise à jour chaque mois, de février à mai.
- NF2. Latence : données de 7 jours maximum, donc traitement batch (pas de streaming).
- NF3. Explicabilité : modèle simple (régression) dont les résultats peuvent être expliqués à un décideur.
- NF4. Coût : uniquement des sources et outils gratuits.
- NF5. Reproductibilité : tout le pipeline doit pouvoir être relancé depuis le code (dépôt GitHub).

## 4. Périmètre

- Région : Casablanca-Settat (provinces céréalières en bour)
- Historique : environ 30 ans pour la pluie (calcul de la normale), environ 10 à 20 ans pour le NDVI, les superficies et les rendements
- Hors périmètre (pour l'instant) : autres régions, cultures irriguées, temps réel

## 5. Vérification des sources

### Normale de pluie : VALIDÉ

- CHIRPS : pluie quotidienne depuis 1981, résolution 0,05° (environ 5 km), domaine public, conçu pour le suivi des sécheresses saisonnières.
- NASA POWER : météo quotidienne depuis 1981, API sans clé, résolution environ 55 km, quasi temps réel.
- À vérifier à l'étape 2 : la latence de CHIRPS pour la campagne en cours (exigence : 7 jours). Solution de secours : NASA POWER.

### Superficies et rendements par province : PARTIELLEMENT VALIDÉ

- La DSS du Ministère produit chaque année la superficie et le rendement des céréales par province, mais ces données ne sont pas en accès libre.
- Source publique : annuaires statistiques et monographies du HCP (PDF), avec superficies, productions et rendements.
- Conséquences : extraction de tableaux PDF ; peu de points, donc modèle simple ; plan B : prévision au niveau régional.

## 6. Risque principal

Avec BR1, la prévision de production (Q1) devient le cœur du projet. Elle dépend des données historiques de superficie et de rendement, qui sont rares. Si ces données ne suffisent pas, le projet se recentre sur les indicateurs d'alerte (Q2, Q3) et sur une prévision au niveau régional.
