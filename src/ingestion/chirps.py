"""
Ingestion CHIRPS v3 (pluie mensuelle).

Pour un mois donné :
1. télécharge la carte mondiale dans un fichier temporaire,
2. découpe la région Casablanca-Settat,
3. enregistre le morceau dans data/raw/chirps/,
4. supprime le fichier temporaire.

Les données brutes ne sont pas modifiées : la valeur -9999 (mer) est gardée
et seulement déclarée comme "nodata". Le remplacement par NaN se fait à
l'étape de transformation.

À lancer depuis la racine du projet :
    python src/ingestion/chirps.py
"""

import os

import rasterio
import requests
from rasterio.windows import from_bounds

# --- Paramètres -------------------------------------------------------------

URL_MODELE = (
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/tifs/"
    "chirps-v3.0.{annee}.{mois:02d}.tif"
)

DOSSIER_SORTIE = os.path.join("data", "raw", "chirps")
DOSSIER_TEMP = os.path.join("data", "raw", "tmp")

# Emprise approximative de la région : (ouest, sud, est, nord), en degrés.
# Elle sera remplacée par les vrais contours des provinces plus tard.
EMPRISE = (-9.3, 32.0, -6.3, 34.0)

NODATA = -9999
TAILLE_ATTENDUE = (40, 60)  # (lignes, colonnes) pour l'emprise ci-dessus


# --- Fonction principale ----------------------------------------------------

def telecharger_mois(annee, mois):
    """Télécharge et découpe un mois de CHIRPS. Renvoie le chemin du fichier, ou None en cas d'erreur."""
    etiquette = f"{annee}-{mois:02d}"
    chemin_final = os.path.join(DOSSIER_SORTIE, f"chirps_{annee}_{mois:02d}_casa_settat.tif")

    # 1. Idempotence : si le fichier existe déjà, on ne fait rien
    if os.path.exists(chemin_final):
        print(f"{etiquette} : déjà présent")
        return chemin_final

    os.makedirs(DOSSIER_SORTIE, exist_ok=True)
    os.makedirs(DOSSIER_TEMP, exist_ok=True)

    # 2. Téléchargement
    url = URL_MODELE.format(annee=annee, mois=mois)
    try:
        reponse = requests.get(url, timeout=120)
    except requests.RequestException as erreur:
        print(f"{etiquette} : serveur injoignable ({erreur})")
        return None

    if reponse.status_code != 200:
        print(f"{etiquette} : erreur {reponse.status_code}")
        return None

    # 3. Fichier mondial temporaire
    chemin_temp = os.path.join(DOSSIER_TEMP, f"chirps_{annee}_{mois:02d}_global.tif")
    with open(chemin_temp, "wb") as f:
        f.write(reponse.content)

    try:
        # 4. Lire seulement la fenêtre de la région
        with rasterio.open(chemin_temp) as carte:
            fenetre = from_bounds(*EMPRISE, transform=carte.transform)
            donnees = carte.read(1, window=fenetre)
            profil = carte.profile.copy()
            profil.update(
                height=donnees.shape[0],
                width=donnees.shape[1],
                transform=carte.window_transform(fenetre),
                nodata=NODATA,
            )

        # 5. Vérifier AVANT d'écrire : un mauvais fichier bloquerait les prochaines exécutions
        if donnees.shape != TAILLE_ATTENDUE:
            print(f"{etiquette} : taille inattendue {donnees.shape}, fichier non enregistré")
            return None

        # 6. Enregistrer le morceau
        with rasterio.open(chemin_final, "w", **profil) as sortie:
            sortie.write(donnees, 1)

    finally:
        # 7. Toujours supprimer le fichier mondial, même en cas d'erreur
        if os.path.exists(chemin_temp):
            os.remove(chemin_temp)

    taille_ko = os.path.getsize(chemin_final) / 1024
    print(f"{etiquette} : téléchargé ({taille_ko:.0f} Ko)")
    return chemin_final


if __name__ == "__main__":
    telecharger_mois(2024, 1)
    telecharger_mois(2024, 2)