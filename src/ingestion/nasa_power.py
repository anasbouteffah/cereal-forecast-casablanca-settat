"""
Ingestion NASA POWER (météo quotidienne par point).

Pour chaque point et chaque année :
1. décide s'il faut télécharger (année passée déjà présente → on saute),
2. interroge l'API (avec nouveaux essais si le serveur a un problème),
3. vérifie que la réponse contient bien les données,
4. enregistre le JSON tel quel dans data/raw/nasa_power/.

L'année en cours est retéléchargée à chaque exécution, pour récupérer les nouveaux jours.

À lancer depuis la racine du projet :
    python src/ingestion/nasa_power.py
"""

import json
import os
import time
from datetime import date

import requests

# --- Paramètres -------------------------------------------------------------

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETRES = "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR"
DOSSIER_SORTIE = os.path.join("data", "raw", "nasa_power")

# Les points à télécharger. Pour ajouter une province, il suffit d'ajouter une ligne.
POINTS = [
    {"nom": "settat", "lon": -7.62, "lat": 33.00},
]

ANNEE_DEBUT = 1981

CODES_A_REESSAYER = {429, 500, 502, 503, 504}
NB_ESSAIS = 3
ATTENTE_INITIALE = 30          # secondes avant le 2e essai, puis doublée
PAUSE_ENTRE_REQUETES = 2       # secondes entre deux téléchargements réels
MAX_ERREURS_CONSECUTIVES = 5


# --- Tes fonctions (écrites dans le notebook 04) ------------------------------

def periode(annee):
    """Dates de début et de fin à demander, au format AAAAMMJJ."""
    debut = f"{annee}0101"
    if annee == date.today().year:
        fin = date.today().strftime("%Y%m%d")
    else:
        fin = f"{annee}1231"
    return debut, fin


def doit_sauter(fichier_existe, annee):
    """On saute seulement si le fichier existe ET que l'année est terminée."""
    annee_terminee = annee < date.today().year
    return fichier_existe and annee_terminee


def action(code):
    """Que faire selon le code de réponse HTTP."""
    if code == 200:
        return "ok"
    elif code in CODES_A_REESSAYER:
        return "reessayer"
    else:
        return "abandonner"


def reponse_valide(donnees):
    """Vérifie que les températures sont bien à l'endroit prévu dans le JSON."""
    if "properties" not in donnees:
        return False
    if "parameter" not in donnees["properties"]:
        return False
    if "T2M" not in donnees["properties"]["parameter"]:
        return False
    return True


# --- Une année pour un point --------------------------------------------------

def telecharger_annee(point, annee):
    """Télécharge une année pour un point. Renvoie "telecharge", "deja_present" ou "erreur"."""
    etiquette = f"{point['nom']} {annee}"
    chemin = os.path.join(DOSSIER_SORTIE, f"{point['nom']}_{annee}.json")

    # 1. Faut-il sauter cette année ?
    if os.path.exists(chemin) and doit_sauter(True, annee):   # TROU 1 : appeler doit_sauter (indice : os.path.exists(chemin) dit si le fichier existe)
        print(f"{etiquette} : déjà présent")
        return "deja_present"

    os.makedirs(DOSSIER_SORTIE, exist_ok=True)

    # 2. Construire la requête
    debut, fin = periode(annee)   # TROU 2 : appeler periode
    params = {
        "parameters": PARAMETRES,
        "community": "AG",
        "longitude": point["lon"],
        "latitude": point["lat"],
        "start": debut,
        "end": fin,
        "format": "JSON",
    }

    # 3. Envoyer la requête, avec nouveaux essais si besoin
    reponse = None
    attente = ATTENTE_INITIALE
    for essai in range(1, NB_ESSAIS + 1):
        try:
            r = requests.get(URL, params=params, timeout=60)
            decision = action(r.status_code)   # TROU 3 : appeler action (indice : le code de réponse est r.status_code)
            motif = f"code {r.status_code}"
        except requests.RequestException as erreur:
            decision = "reessayer"
            motif = f"connexion impossible ({type(erreur).__name__})"

        if decision == "ok":
            reponse = r
            break
        if decision == "abandonner":
            print(f"{etiquette} : abandon ({motif}), réessayer ne servirait à rien")
            return "erreur"

        if essai < NB_ESSAIS:
            print(f"{etiquette} : essai {essai}/{NB_ESSAIS} échoué ({motif}), nouvel essai dans {attente} s")
            time.sleep(attente)
            attente *= 2

    if reponse is None:
        print(f"{etiquette} : abandon après {NB_ESSAIS} essais")
        return "erreur"

    # 4. Lire le JSON et vérifier son contenu
    try:
        donnees = reponse.json()
    except ValueError:
        print(f"{etiquette} : la réponse n'est pas du JSON")
        return "erreur"

    if not reponse_valide(donnees):   # TROU 4 : appeler reponse_valide
        print(f"{etiquette} : réponse sans données de température")
        return "erreur"

    # 5. Enregistrer le JSON tel quel (règle de data/raw)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f)

    nb_jours = len(donnees["properties"]["parameter"]["T2M"])
    print(f"{etiquette} : téléchargé ({nb_jours} jours)")
    return "telecharge"


# --- Tous les points, toutes les années ---------------------------------------

def ingerer():
    """Télécharge toutes les années pour tous les points. S'arrête si le serveur échoue trop souvent."""
    compteur = {"telecharge": 0, "deja_present": 0, "erreur": 0}
    erreurs_consecutives = 0

    for point in POINTS:
        for annee in range(ANNEE_DEBUT, date.today().year + 1):
            statut = telecharger_annee(point, annee)
            compteur[statut] += 1

            if statut == "erreur":
                erreurs_consecutives += 1
                if erreurs_consecutives >= MAX_ERREURS_CONSECUTIVES:
                    print(f"ARRÊT : {erreurs_consecutives} erreurs d'affilée. Relancer plus tard.")
                    return compteur
            else:
                erreurs_consecutives = 0

            if statut != "deja_present":
                time.sleep(PAUSE_ENTRE_REQUETES)

    return compteur


if __name__ == "__main__":
    resultat = ingerer()
    print("--- Résumé ---")
    print("Téléchargés   :", resultat["telecharge"])
    print("Déjà présents :", resultat["deja_present"])
    print("Erreurs       :", resultat["erreur"])