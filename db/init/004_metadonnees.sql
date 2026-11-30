-- Métadonnées de provenance (F1, F6, D-028) : statut d'extraction, section, rectangles pour le surlignage.
-- Exécuté automatiquement à la création d'un nouveau volume ; sur une base existante, il s'applique
-- avec psql (idempotent : « IF NOT EXISTS »), puis `python -m cg.ingestion.completer_metadonnees`
-- remplit les colonnes pour les contrats déjà en base. Le texte et le découpage ne changent pas.

-- Page : statut d'extraction ('texte', 'peu_de_texte', 'sans_texte' = OCR nécessaire) et dimensions (points PDF).
ALTER TABLE pages ADD COLUMN IF NOT EXISTS statut_extraction TEXT
    CHECK (statut_extraction IN ('texte', 'peu_de_texte', 'sans_texte'));
ALTER TABLE pages ADD COLUMN IF NOT EXISTS largeur REAL;
ALTER TABLE pages ADD COLUMN IF NOT EXISTS hauteur REAL;

-- Segment : section (dernier titre repéré avant lui), statut de sa page, rectangles des blocs recouverts
-- (liste de [page, x0, y0, x1, y1], origine en haut à gauche) pour surligner le passage dans le PDF.
ALTER TABLE segments ADD COLUMN IF NOT EXISTS section TEXT;
ALTER TABLE segments ADD COLUMN IF NOT EXISTS statut_extraction TEXT
    CHECK (statut_extraction IN ('texte', 'peu_de_texte', 'sans_texte'));
ALTER TABLE segments ADD COLUMN IF NOT EXISTS rectangles JSONB;
