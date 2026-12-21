"""Script : ressources utilisées (disque, paramètres, mémoire pendant une question, durées d'entraînement).

Place dans le projet : mesures **descriptives** pour le rapport (section ressources) ; aucun modèle n'est
chargé pour être modifié, aucun seuil ne change. Trois parties :

1. **Statique** : taille sur disque et nombre de paramètres de chaque modèle figé (D-031), lus dans les
   en-têtes des fichiers ``safetensors`` (sans charger les poids), dans le ``joblib`` de TF-IDF, et pour le
   LLM dans ``ollama show`` / ``ollama list``.
2. **Durées d'entraînement** : MLflow ne les a pas enregistrées (runs complétés après coup, durée 0) ; elles
   sont approchées par la date de création du journal de progression et la date d'écriture du modèle,
   seulement quand ces deux fichiers existent.
3. **Mémoire pendant une question** : l'API (déjà lancée) et Ollama sont observés toutes les 0,2 s pendant
   deux questions posées en mode RAG (à froid puis à chaud), avec le compte de démonstration « analyste », sur un contrat du
   **corpus personnel** (D-034), jamais sur le test. Seuls des chiffres sont gardés (pas le texte de la réponse).

Lancement (API, base et Ollama démarrés) : ``PYTHONPATH=src .venv/bin/python evaluation/rapport_ressources.py``

Sortie : ``docs/rapport/04_ressources.csv`` (commité).
"""

import csv
import json
import os
import re
import struct
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import httpx
import joblib
import psutil

from cg import gel

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "docs" / "rapport"
API = "http://127.0.0.1:8000"
CONTRAT_PERSONNEL = 638  # cp02_somalogic_agilent_supply_2022 (corpus personnel, D-034)
QUESTION = "What is the term of this agreement?"
EMBEDDINGS = Path.home() / ".cache" / "huggingface" / "hub" / "models--BAAI--bge-small-en-v1.5"

# (modèle, journal de progression) : seuls deux entraînements ont un journal horodaté par le système de fichiers.
JOURNAUX: dict[str, str] = {
    "f2-cuad": "data/processed/progression_transformer_poids_racine.log",
    "f4-nli": "data/processed/progression_nli.log",
}


def taille_dossier(chemin: Path) -> int:
    """Taille totale (octets) des fichiers d'un dossier, liens symboliques résolus."""
    return sum(f.stat().st_size for f in chemin.rglob("*") if f.is_file())


def parametres_safetensors(chemin: Path) -> int:
    """Nombre de paramètres d'un fichier ``safetensors``, lu dans son en-tête JSON (poids non chargés).

    Args:
        chemin: Fichier ``.safetensors``.

    Returns:
        La somme des tailles de tous les tenseurs.
    """
    with open(chemin, "rb") as f:
        longueur = struct.unpack("<Q", f.read(8))[0]
        entete = json.loads(f.read(longueur))
    total = 0
    for nom, info in entete.items():
        if nom == "__metadata__":
            continue
        n = 1
        for d in info["shape"]:
            n *= d
        total += n
    return total


def processus_api() -> psutil.Process:
    """Processus uvicorn de l'API (lancé avec ``cg.api.app:app``)."""
    for p in psutil.process_iter(["cmdline"]):
        if "cg.api.app:app" in " ".join(p.info["cmdline"] or []):
            return p
    raise SystemExit("API non lancée (uvicorn cg.api.app:app).")


def processus_ollama() -> list[psutil.Process]:
    """Processus d'Ollama (serveur et moteur qui charge le modèle)."""
    return [p for p in psutil.process_iter(["name", "cmdline"]) if "ollama" in " ".join(p.info["cmdline"] or []).lower()
            or "ollama" in (p.info["name"] or "").lower()]


def rss(processus: list[psutil.Process]) -> int:
    """Mémoire résidente totale (octets) d'une liste de processus, enfants compris."""
    total, vus = 0, set()
    for p in processus:
        try:
            for q in [p, *p.children(recursive=True)]:
                if q.pid not in vus:
                    vus.add(q.pid)
                    total += q.memory_info().rss
        except psutil.NoSuchProcess:
            continue
    return total


def footprint(processus: list[psutil.Process]) -> int:
    """Empreinte mémoire macOS (octets) d'une liste de processus, mesurée par l'outil système ``footprint``.

    Contrairement au RSS, elle compte la mémoire compressée et les tampons alloués sur le GPU (Metal,
    catégorie « IOAccelerator »), où PyTorch (MPS) et Ollama placent les poids des modèles.

    Args:
        processus: Processus à mesurer (les processus disparus sont ignorés).

    Returns:
        La somme des empreintes.
    """
    pids = [str(p.pid) for p in processus if p.is_running()]
    if not pids:
        return 0
    sortie = subprocess.run(["footprint", *[a for pid in pids for a in ("-p", pid)]], capture_output=True, text=True).stdout
    unites = {"B": 1, "KB": 2**10, "MB": 2**20, "GB": 2**30}
    total = 0
    for ligne in sortie.splitlines():
        m = re.search(r"\[(\d+)\]: .*Footprint: ([\d.]+) (B|KB|MB|GB)", ligne)
        if m and m.group(1) in pids:
            total += int(float(m.group(2)) * unites[m.group(3)])
    return total


def mot_de_passe_demo() -> str:
    """Mot de passe du compte de démonstration « analyste », lu dans ``.env`` (jamais affiché)."""
    for ligne in (RACINE / ".env").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("CG_DEMO_ANALYSTE_MOT_DE_PASSE="):
            return ligne.split("=", 1)[1].strip()
    raise SystemExit("CG_DEMO_ANALYSTE_MOT_DE_PASSE absent de .env")


def mesurer_question(client: httpx.Client) -> dict[str, float]:
    """Pose la question et relève le pic de mémoire de l'API et d'Ollama pendant son traitement.

    Args:
        client: Client connecté (cookie de session).

    Returns:
        Mémoire avant, pic pendant, durée, et issue (réponse ou abstention).
    """
    api = processus_api()
    avant = {"api": rss([api]), "ollama": rss(processus_ollama()),
             "api_fp": footprint([api]), "ollama_fp": footprint(processus_ollama())}
    pic = dict(avant)
    fini = threading.Event()

    def observer() -> None:
        while not fini.is_set():
            ollama = processus_ollama()
            pic["api"] = max(pic["api"], rss([api]))
            pic["ollama"] = max(pic["ollama"], rss(ollama))
            pic["api_fp"] = max(pic["api_fp"], footprint([api]))
            pic["ollama_fp"] = max(pic["ollama_fp"], footprint(ollama))
            time.sleep(0.2)

    fil = threading.Thread(target=observer)
    fil.start()
    debut = time.perf_counter()
    reponse = client.post(f"{API}/contrats/{CONTRAT_PERSONNEL}/questions", json={"question": QUESTION, "mode": "rag"}, timeout=600)
    duree = time.perf_counter() - debut
    fini.set()
    fil.join()
    reponse.raise_for_status()
    corps = reponse.json()
    return {**{f"{k}_avant": v for k, v in avant.items()}, **{f"{k}_pic": v for k, v in pic.items()},
            "duree_s": duree, "abstention": bool(corps.get("abstention"))}


def main() -> None:
    """Écrit le tableau des ressources."""
    lignes: list[dict] = []

    def ajouter(categorie: str, element: str, mesure: str, valeur, unite: str, methode: str) -> None:
        lignes.append({"categorie": categorie, "element": element, "mesure": mesure, "valeur": valeur, "unite": unite,
                       "methode": methode})

    # 1. Disque et paramètres des modèles figés.
    for nom, m in gel.MODELES.items():
        fichier = RACINE / m["fichier"]
        if nom == "calibration":
            ajouter("disque", nom, "taille du fichier", fichier.stat().st_size, "octets", "os.stat")
            continue
        ajouter("disque", nom, "taille du fichier de poids", round(fichier.stat().st_size / 2**20, 1), "Mio", "os.stat")
        if fichier.suffix == ".safetensors":
            ajouter("disque", nom, "taille du dossier du modèle", round(taille_dossier(fichier.parent) / 2**20, 1), "Mio", "somme des fichiers")
            ajouter("paramètres", nom, "nombre de paramètres", parametres_safetensors(fichier), "paramètres", "en-tête safetensors")
        else:
            tfidf = joblib.load(fichier)
            ajouter("paramètres", nom, "coefficients de la régression logistique",
                    int(tfidf["classifieur"].coef_.size + tfidf["classifieur"].intercept_.size), "paramètres", "joblib (coef_ + intercept_)")
            ajouter("paramètres", nom, "taille du vocabulaire TF-IDF", len(tfidf["vectoriseur"].vocabulary_), "n-grammes", "joblib")
    poids_emb = next(EMBEDDINGS.glob("snapshots/*/model.safetensors"))
    ajouter("disque", "embeddings bge-small-en-v1.5", "taille du cache Hugging Face", round(taille_dossier(EMBEDDINGS) / 2**20, 1), "Mio",
            "somme des fichiers")
    ajouter("paramètres", "embeddings bge-small-en-v1.5", "nombre de paramètres", parametres_safetensors(poids_emb), "paramètres",
            "en-tête safetensors")
    for ligne in subprocess.run(["ollama", "list"], capture_output=True, text=True, check=True).stdout.splitlines():
        if ligne.startswith(gel.PARAMETRES_RAG["llm"] + " "):
            ajouter("disque", gel.PARAMETRES_RAG["llm"], "taille annoncée par ollama list", " ".join(ligne.split()[2:4]), "", "ollama list")
    for ligne in subprocess.run(["ollama", "show", gel.PARAMETRES_RAG["llm"]], capture_output=True, text=True, check=True).stdout.splitlines():
        mots = ligne.split()
        if mots[:1] in (["parameters"], ["quantization"]):
            ajouter("paramètres", gel.PARAMETRES_RAG["llm"], mots[0] + " (premier bloc de ollama show)", mots[1], "", "ollama show")
            if mots[0] == "quantization":
                break

    # 2. Durées d'entraînement (approchées par les dates des fichiers).
    for nom, journal in JOURNAUX.items():
        debut = (RACINE / journal).stat().st_birthtime
        fin = (RACINE / gel.MODELES[nom]["fichier"]).stat().st_mtime
        ajouter("durée d'entraînement", nom, "création du journal → écriture du modèle", round((fin - debut) / 60, 1), "minutes",
                f"{journal} ({datetime.fromtimestamp(debut):%Y-%m-%d %H:%M:%S}) → {gel.MODELES[nom]['fichier']} "
                f"({datetime.fromtimestamp(fin):%H:%M:%S}) ; inclut chargement des données et évaluation")
    for nom in ("f2-confidentialite", "f2-resiliation"):
        ajouter("durée d'entraînement", nom, "durée", "non enregistrée", "", "ni MLflow (durée 0) ni journal horodaté")

    # 3. Mémoire pendant une question (corpus personnel).
    with httpx.Client() as client:
        client.post(f"{API}/auth/connexion", json={"nom": "analyste", "mot_de_passe": mot_de_passe_demo()}).raise_for_status()
        for passage in ("1re question (à froid)", "2e question (à chaud)"):
            m = mesurer_question(client)
            for qui, nom in (("api", "API"), ("ollama", "Ollama")):
                for quand, mot in (("avant", "avant"), ("pic", "pic pendant la question")):
                    ajouter("mémoire pendant une question", passage, f"{nom} : empreinte mémoire {mot}",
                            round(m[f"{qui}_fp_{quand}"] / 2**20), "Mio", "footprint (macOS) : mémoire propre au processus, GPU (Metal) et compressée comprises, pages de fichiers mappés exclues")
                    ajouter("mémoire pendant une question", passage, f"{nom} : mémoire résidente (RSS) {mot}",
                            round(m[f"{qui}_{quand}"] / 2**20), "Mio", "psutil RSS : pages résidentes, fichiers mappés compris (poids du LLM), mémoire GPU allouée et compressée exclues")
            ajouter("mémoire pendant une question", passage, "durée de la requête", round(m["duree_s"], 1), "s", "httpx (côté client)")
            ajouter("mémoire pendant une question", passage, "issue", "abstention" if m["abstention"] else "réponse citée", "", "réponse de l'API")
        client.post(f"{API}/auth/deconnexion")
    sortie_ps = subprocess.run(["ollama", "ps"], capture_output=True, text=True, check=True).stdout.splitlines()
    for ligne in sortie_ps[1:]:
        mots = ligne.split()
        ajouter("mémoire pendant une question", "après les questions", f"ollama ps : taille du modèle chargé ({mots[0]})",
                " ".join(mots[2:4]), "", f"ollama ps ; processeur : {' '.join(mots[4:6])}")
    ajouter("mémoire pendant une question", "machine", "mémoire physique totale", round(psutil.virtual_memory().total / 2**30), "Gio", "psutil")
    ajouter("mémoire pendant une question", "contexte", "contrat et question",
            f"contrat n° {CONTRAT_PERSONNEL} (corpus personnel, D-034) ; « {QUESTION} » ; mode RAG", "", os.uname().machine)

    with open(SORTIE / "04_ressources.csv", "w", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    for ligne in lignes:
        print(ligne)


if __name__ == "__main__":
    main()
