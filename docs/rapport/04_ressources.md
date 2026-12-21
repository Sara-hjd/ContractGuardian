# Ressources utilisées

**Statut** : mesures descriptives du 2026-12-21. **Script** : `evaluation/rapport_ressources.py`.
**Fichier** : `04_ressources.csv` (chaque ligne donne sa méthode de mesure).
**Machine** : MacBook Pro Apple M4 Pro (arm64), 24 Gio de mémoire unifiée, GPU Apple (MPS pour PyTorch,
Metal pour Ollama).

## 1. Taille sur disque et nombre de paramètres

| Modèle (rôle) | Fichier de poids | Dossier | Paramètres | Méthode |
|---|---|---|---|---|
| F2 durée et responsabilité (Legal-BERT small, poids racine) | 133,8 Mio | 134,7 Mio | 35 069 955 | en-tête safetensors |
| F2 confidentialité (Legal-BERT small) | 133,8 Mio | 134,7 Mio | 35 068 929 | en-tête safetensors |
| F4 NLI et vérification du RAG (Legal-BERT small) | 133,8 Mio | 134,7 Mio | 35 069 955 | en-tête safetensors |
| F2 résiliation (TF-IDF bigrammes + régression logistique) | 6,2 Mio | — | 182 149 coefficients (182 148 n-grammes + 1 constante) | joblib |
| Calibration (Platt, D-030) | 536 octets | — | — | os.stat |
| Embeddings bge-small-en-v1.5 | — | 256,5 Mio (cache Hugging Face) | 33 360 512 | en-tête safetensors |
| LLM qwen3-vl:8b-instruct (Ollama) | 6,2 GB (`ollama list`) | — | 8,2 B, quantifié Q4_K_M (`ollama show`) | Ollama |

Les trois Legal-BERT ont presque le même nombre de paramètres. Seule la dernière couche (le classifieur)
change : 3 sorties pour F2 CUAD et pour F4, 1 sortie pour la confidentialité.

## 2. Mémoire pendant une question

**Protocole** :
- contrat n° 638 (SomaLogic / Agilent), du **corpus personnel** (D-034), jamais un contrat de test ;
- question « *What is the term of this agreement?* » en mode RAG, posée avec le compte de démonstration
  `analyste` ;
- l'API vient d'être relancée et le LLM est déchargé (`ollama stop`) : la 1re question part donc **à
  froid**, la 2e **à chaud** ;
- la mémoire est relevée en continu pendant la requête.

| Mesure | 1re question (à froid) | 2e question (à chaud) |
|---|---|---|
| API : empreinte mémoire avant → pic | 499 → **1 686 Mio** | 1 612 → **1 616 Mio** |
| Ollama : taille du modèle chargé (`ollama ps`, 100 % GPU) | — | **6,1 GB** |
| Ollama : mémoire résidente (RSS) au pic | 6 796 Mio | 6 251 Mio |
| Durée de la requête (côté client) | 12,2 s | 4,4 s |
| Issue | réponse citée | réponse citée |

**Quelle mesure lire ?** Sur un Mac, la mémoire est partagée entre le processeur et le GPU :
- **API** : on lit l'**empreinte** (`footprint`). Elle compte la mémoire allouée sur le GPU par PyTorch (≈ 1,1 Gio
  pour les modèles Legal-BERT et bge), que le RSS ne voit pas. Le RSS de l'API ne dépasse pas 770 Mio et
  sous-estime donc sa mémoire.
- **Ollama** : on lit la taille donnée par `ollama ps` (6,1 GB). Les poids du LLM sont lus directement depuis
  leur fichier (fichier « mappé ») : le RSS les compte, l'empreinte non (elle ne voit que 2,6 Gio).

**En résumé** : une question RAG occupe environ **1,6 Gio pour l'API** et **6 Gio pour le LLM**, soit à peu près
**8 Gio** sur les 24 Gio de la machine. La première question est plus lente (12 s contre 4 s) parce qu'elle
charge les modèles.

**Effet de bord** : les questions posées pour cette mesure (trois essais de deux questions) ont créé six
traces `question_rag` (n° 293 à 298) dans l'historique du compte `analyste` pour ce contrat. Elles sont
sans incidence sur les modèles ni sur les résultats.

## 3. Durées d'entraînement

MLflow ne contient **pas** ces durées : les runs ont été complétés après coup et leur durée enregistrée vaut 0.
Elles sont donc approchées par les dates des fichiers : création du journal de progression, puis écriture
du modèle. Cette durée inclut le chargement des données et l'évaluation sur la validation.

| Modèle | Début (journal créé) | Fin (modèle écrit) | Durée approchée | Appareil |
|---|---|---|---|---|
| F2 CUAD, poids racine (3 époques, 84 779 segments d'entraînement) | 2026-11-23 03:09:44 | 03:56:12 | **≈ 46,5 min** | GPU Apple (MPS) |
| F4 NLI (2 époques, 22 606 paires), avec l'évaluation de 86 734 paires du dev | 2026-11-23 04:15:40 | 04:21:33 | **≈ 5,9 min** | GPU Apple (MPS) |
| F2 confidentialité | — | — | **non enregistrée** | — |
| F2 résiliation (TF-IDF) | — | — | **non enregistrée** | — |
| Indexation (embeddings de 96 244 segments) | journal `progression_indexation.log` | — | **366 s** (écrit dans le journal) | — |

Pour comparaison, D-012 avait estimé ≈ 45 min pour 3 époques sur CUAD, avant l'entraînement.
