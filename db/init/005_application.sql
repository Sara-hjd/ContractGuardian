-- Application (F6, F7) : PDF d'origine, revues humaines (« à vérifier »), traçabilité des exécutions.
-- Exécuté automatiquement à la création d'un nouveau volume ; sur une base existante, il s'applique
-- avec psql (idempotent : « IF NOT EXISTS »). Aucun modèle ni seuil n'est concerné (gel, D-031).

-- Chemin du PDF d'origine (relatif à la racine du projet), pour l'afficher et le surligner.
-- CUAD : data/raw/cuad/… ; import : data/imports/<empreinte>.pdf (jamais commités).
ALTER TABLE contrats ADD COLUMN IF NOT EXISTS chemin_pdf TEXT;

-- Revue humaine d'un élément (clause, alerte ou réponse) : statut conservé (F6, cahier des charges 15).
CREATE TABLE IF NOT EXISTS revues (
    id          BIGSERIAL PRIMARY KEY,
    contrat_id  BIGINT REFERENCES contrats (id) ON DELETE CASCADE,
    cible       TEXT NOT NULL CHECK (cible IN ('clause', 'alerte', 'reponse')),
    cle         TEXT NOT NULL,             -- clause : id du résultat ; alerte : « segA-segB » ; réponse : id d'exécution
    statut      TEXT NOT NULL CHECK (statut IN ('a_verifier', 'verifie', 'rejete')),
    note        TEXT,                      -- remarque libre de l'utilisateur (base locale, jamais commitée)
    maj_le      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (cible, cle)
);

-- Traçabilité (F7) : chaque question, explication, hypothèse NLI ou calcul d'alertes, avec les versions
-- des modèles, les paramètres, les passages récupérés et le résultat.
CREATE TABLE IF NOT EXISTS executions (
    id          BIGSERIAL PRIMARY KEY,
    contrat_id  BIGINT REFERENCES contrats (id) ON DELETE CASCADE,
    type        TEXT NOT NULL,             -- 'question_extractif', 'question_rag', 'explication', 'nli', 'alertes'
    entree      JSONB NOT NULL,            -- question ou hypothèse
    versions    JSONB NOT NULL,            -- modèles et seuils figés (cg.gel.description())
    passages    JSONB NOT NULL,            -- passages récupérés (segment, page, positions, scores)
    resultat    JSONB NOT NULL,            -- réponse, citations, abstention…
    duree_s     REAL,
    cree_le     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS executions_contrat_idx ON executions (contrat_id);
