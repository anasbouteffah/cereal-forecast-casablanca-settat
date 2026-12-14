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

Le script est un client "poli" avec le serveur de CHIRPS :
- pause entre deux téléchargements,
- nouveaux essais avec une attente qui double à chaque fois (backoff),
- arrêt complet si le serveur échoue plusieurs fois d'affilée (circuit breaker).

À lancer depuis la racine du projet :
    python src/ingestion/chirps.py
"""

import os
import time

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

# Politesse envers le serveur
PAUSE_ENTRE_MOIS = 5            # secondes entre deux téléchargements réels
NB_ESSAIS = 3                   # nombre de tentatives par mois
ATTENTE_INITIALE = 30           # secondes avant le 2e essai, puis doublée
MAX_ERREURS_CONSECUTIVES = 5    # au-delà, on arrête tout


# --- Téléchargement avec nouveaux essais -----------------------------------

def telecharger_avec_essais(url, etiquette):
    """Télécharge une URL en réessayant si besoin. Renvoie la réponse (code 200) ou None."""
    attente = ATTENTE_INITIALE

    for essai in range(1, NB_ESSAIS + 1):
        try:
            reponse = requests.get(url, timeout=120)
            if reponse.status_code == 200:
                return reponse
            if reponse.status_code == 404:
                # Le fichier n'existe pas (mois pas encore publié) : réessayer ne servirait à rien
                print(f"{etiquette} : fichier introuvable (404), pas encore publié ?")
                return None
            motif = f"code {reponse.status_code}"
        except requests.RequestException as erreur:
            motif = f"connexion impossible ({type(erreur).__name__})"

        if essai < NB_ESSAIS:
            print(f"{etiquette} : essai {essai}/{NB_ESSAIS} échoué ({motif}), nouvel essai dans {attente} s")
            time.sleep(attente)
            attente *= 2  # backoff : 30 s, puis 60 s, puis 120 s...
        else:
            print(f"{etiquette} : abandon après {NB_ESSAIS} essais ({motif})")

    return None


# --- Un mois -----------------------------------------------------------------

def telecharger_mois(annee, mois):
    """Télécharge et découpe un mois de CHIRPS. Renvoie "telecharge", "deja_present" ou "erreur"."""
    etiquette = f"{annee}-{mois:02d}"
    chemin_final = os.path.join(DOSSIER_SORTIE, f"chirps_{annee}_{mois:02d}_casa_settat.tif")

    # 1. Idempotence : si le fichier existe déjà, on ne fait rien
    if os.path.exists(chemin_final):
        print(f"{etiquette} : déjà présent")
        return "deja_present"

    os.makedirs(DOSSIER_SORTIE, exist_ok=True)
    os.makedirs(DOSSIER_TEMP, exist_ok=True)

    # 2. Téléchargement (avec nouveaux essais)
    url = URL_MODELE.format(annee=annee, mois=mois)
    reponse = telecharger_avec_essais(url, etiquette)
    if reponse is None:
        return "erreur"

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
            return "erreur"

        # 6. Enregistrer le morceau
        with rasterio.open(chemin_final, "w", **profil) as sortie:
            sortie.write(donnees, 1)

    finally:
        # 7. Toujours supprimer le fichier mondial, même en cas d'erreur
        if os.path.exists(chemin_temp):
            os.remove(chemin_temp)

    taille_ko = os.path.getsize(chemin_final) / 1024
    print(f"{etiquette} : téléchargé ({taille_ko:.0f} Ko)")
    return "telecharge"


# --- Une période ---------------------------------------------------------------

def ingerer_periode(annee_debut, annee_fin):
    """Télécharge tous les mois d'une période. S'arrête si le serveur échoue trop souvent d'affilée."""
    compteur = {"telecharge": 0, "deja_present": 0, "erreur": 0}
    erreurs_consecutives = 0

    for annee in range(annee_debut, annee_fin + 1):
        for mois in range(1, 13):
            statut = telecharger_mois(annee, mois)
            compteur[statut] += 1

            # Circuit breaker
            if statut == "erreur":
                erreurs_consecutives += 1
                if erreurs_consecutives >= MAX_ERREURS_CONSECUTIVES:
                    print(f"ARRÊT : {erreurs_consecutives} erreurs d'affilée, "
                          "le serveur semble indisponible. Relancer plus tard.")
                    return compteur  # sort des deux boucles d'un coup
            else:
                erreurs_consecutives = 0

            # Pause seulement après un vrai téléchargement
            if statut != "deja_present":
                time.sleep(PAUSE_ENTRE_MOIS)

    return compteur


if __name__ == "__main__":
    resultat = ingerer_periode(1981, 2026)

    print("--- Résumé ---")
    print("Téléchargés   :", resultat["telecharge"])
    print("Déjà présents :", resultat["deja_present"])
    print("Erreurs       :", resultat["erreur"])