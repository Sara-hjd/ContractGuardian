"""Registre des modèles et seuils figés (D-031) : la version exacte de chaque composant.

Place dans le projet : une seule description, en code, de ce que D-031 fige. Elle sert à la
**traçabilité** (F7 : chaque réponse et chaque alerte enregistre les versions utilisées), aux
**rapports exportés**, et à un test qui vérifie que les seuils appliqués par le code sont bien ceux
de D-031. Les empreintes SHA-256 (tronquées à 16 caractères) identifient les fichiers de ``models/``
(jamais commités).
"""

import hashlib
from pathlib import Path

from cg import config

RACINE = Path(__file__).resolve().parents[2]
VERSION_GEL: str = "D-031 (déclaré le 2026-11-30)"

# Fichier de poids de chaque modèle entraîné, et son empreinte SHA-256 tronquée (D-031).
MODELES: dict[str, dict[str, str]] = {
    "f2-cuad": {"fichier": "models/f2-cuad-legal-bert-small-poids-racine/model.safetensors",
                "empreinte": "73343da024345072", "role": "F2 durée et responsabilité (Legal-BERT small, poids atténué)"},
    "f2-resiliation": {"fichier": "models/f2-resiliation-tfidf.joblib", "empreinte": "a5d709420946dc19",
                       "role": "F2 résiliation (TF-IDF bigrammes + régression logistique, C = 10)"},
    "f2-confidentialite": {"fichier": "models/f2-confidentialite-legal-bert-small/model.safetensors",
                           "empreinte": "a756618c664935a0", "role": "F2 confidentialité (Legal-BERT small)"},
    "f4-nli": {"fichier": "models/f4-nli-legal-bert-small/model.safetensors", "empreinte": "dc9ae866d5793e52",
               "role": "F4 NLI et vérification du RAG (Legal-BERT small, paires)"},
    "calibration": {"fichier": "models/calibration.json", "empreinte": "04b1b305aef1c14d",
                    "role": "Certitude affichée (Platt, D-030)"},
}

# Seuils figés (D-031) ; le test tests/test_gel.py vérifie que le code applique exactement ceux-ci.
SEUILS: dict[str, float] = {
    "F2 durée": 0.27, "F2 résiliation": 0.54, "F2 responsabilité": 0.34, "F2 confidentialité": 0.95,
    "F4 seuil document": 0.85, "F4 seuil évidence": 0.95,
    "F5 extractif (similarité)": 0.71, "F5 vérification NLI": 0.85, "F5 citation minimale (caractères)": 15,
    # D-032 : paramètre fixé à la main, non évalué (limite affichée) ; figé lui aussi à la déclaration du gel.
    "Comparaison V1/V2 (similarité « modifié »)": 0.6,
}

PARAMETRES_RAG: dict[str, object] = {
    "llm": "qwen3-vl:8b-instruct", "llm_identifiant_ollama": "70e58e37beb1", "recherche": "hybride BM25 + embeddings (RRF k = 60)",
    "embeddings": "BAAI/bge-small-en-v1.5", "bm25": {"k1": 1.2, "b": 0.75}, "passages_contrat": 5,
    "passages_explicatifs": 3,
}


def empreinte(chemin: Path) -> str:
    """Empreinte SHA-256 tronquée (16 caractères) d'un fichier."""
    sha = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            sha.update(bloc)
    return sha.hexdigest()[:16]


def verifier_modeles() -> dict[str, str]:
    """Compare les fichiers présents dans ``models/`` aux empreintes figées.

    Returns:
        ``nom -> "conforme" | "absent" | "DIFFÉRENT"``.
    """
    etat = {}
    for nom, m in MODELES.items():
        chemin = RACINE / m["fichier"]
        etat[nom] = "absent" if not chemin.exists() else ("conforme" if empreinte(chemin) == m["empreinte"] else "DIFFÉRENT")
    return etat


def description() -> dict:
    """Ce qui est figé, pour la traçabilité et les rapports (LLM effectivement configuré compris)."""
    return {"gel": VERSION_GEL, "modeles": {n: {"role": m["role"], "empreinte": m["empreinte"]} for n, m in MODELES.items()},
            "seuils": SEUILS, "rag": {**PARAMETRES_RAG, "llm_configure": config.LLM_MODELE,
                                      "temperature": config.LLM_TEMPERATURE, "top_p": config.LLM_TOP_P,
                                      "top_k": config.LLM_TOP_K, "graine": 0}}
