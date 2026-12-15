-- Comptes, sessions et droits (D-036) : sessions par profil d'utilisateur.
-- Exécuté automatiquement à la création d'un nouveau volume ; sur une base existante, il s'applique avec psql
-- (idempotent : « IF NOT EXISTS »). Aucun modèle ni seuil n'est concerné (gel D-031).
--
-- Données minimales : un compte n'a qu'un nom, un rôle et des dates (pas d'adresse e-mail).
-- Aucun mot de passe en clair : seulement son empreinte argon2id.

CREATE TABLE IF NOT EXISTS utilisateurs (
    id                  BIGSERIAL PRIMARY KEY,
    nom                 TEXT NOT NULL UNIQUE CHECK (nom ~ '^[a-z0-9._-]{3,40}$'),
    role                TEXT NOT NULL CHECK (role IN ('analyste', 'relecteur', 'administrateur')),
    mot_de_passe        TEXT NOT NULL,                 -- empreinte argon2id, jamais le mot de passe
    actif               BOOLEAN NOT NULL DEFAULT true, -- un compte n'est jamais supprimé : il est désactivé
    cree_le             TIMESTAMPTZ NOT NULL DEFAULT now(),
    derniere_connexion  TIMESTAMPTZ,
    derniere_activite   TIMESTAMPTZ
);

-- Sessions côté serveur : la base ne garde que l'empreinte SHA-256 du jeton envoyé dans le cookie.
-- Une session est valide si elle n'est ni révoquée, ni au-delà de expire_le (8 h), ni inactive depuis 30 min.
CREATE TABLE IF NOT EXISTS sessions (
    jeton_empreinte     TEXT PRIMARY KEY,
    utilisateur_id      BIGINT NOT NULL REFERENCES utilisateurs (id) ON DELETE CASCADE,
    cree_le             TIMESTAMPTZ NOT NULL DEFAULT now(),
    expire_le           TIMESTAMPTZ NOT NULL,
    derniere_activite   TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoquee_le         TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS sessions_utilisateur_idx ON sessions (utilisateur_id);

-- Tentatives de connexion : limite de 5 échecs en 15 min par nom (20 par adresse).
CREATE TABLE IF NOT EXISTS tentatives_connexion (
    id          BIGSERIAL PRIMARY KEY,
    nom         TEXT NOT NULL,
    adresse     TEXT NOT NULL,
    reussie     BOOLEAN NOT NULL,
    quand       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS tentatives_nom_idx ON tentatives_connexion (nom, quand);
CREATE INDEX IF NOT EXISTS tentatives_adresse_idx ON tentatives_connexion (adresse, quand);

-- Propriétaire d'un contrat importé (l'analyste ne voit que les siens). Les contrats CUAD n'en ont pas.
ALTER TABLE contrats ADD COLUMN IF NOT EXISTS proprietaire_id BIGINT REFERENCES utilisateurs (id);
CREATE INDEX IF NOT EXISTS contrats_proprietaire_idx ON contrats (proprietaire_id);

-- Qui a lancé une exécution (question, hypothèse, alertes, export…) : traces par compte (F7).
ALTER TABLE executions ADD COLUMN IF NOT EXISTS utilisateur_id BIGINT REFERENCES utilisateurs (id);

-- Statut courant d'une revue : qui l'a changé en dernier.
ALTER TABLE revues ADD COLUMN IF NOT EXISTS maj_par BIGINT REFERENCES utilisateurs (id);

-- Historique des revues (cahier des charges F6, D-036) : chaque changement de statut, en ajout seul.
CREATE TABLE IF NOT EXISTS decisions_revue (
    id              BIGSERIAL PRIMARY KEY,
    contrat_id      BIGINT NOT NULL REFERENCES contrats (id) ON DELETE CASCADE,
    cible           TEXT NOT NULL CHECK (cible IN ('clause', 'alerte', 'reponse')),
    cle             TEXT NOT NULL,
    ancien_statut   TEXT CHECK (ancien_statut IN ('a_verifier', 'verifie', 'rejete')),  -- vide si première revue
    nouveau_statut  TEXT NOT NULL CHECK (nouveau_statut IN ('a_verifier', 'verifie', 'rejete')),
    note            TEXT,
    utilisateur_id  BIGINT NOT NULL REFERENCES utilisateurs (id),
    quand           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS decisions_revue_contrat_idx ON decisions_revue (contrat_id, quand);
