// Couleurs et format des nombres du tableau de bord (D-036), partagés par les graphiques.

// Palette validée (scripts/validate_palette.js, mode clair, surface blanche) : toutes les vérifications passent.
export const SERIES = { validation: { nom: 'Validation', couleur: '#B8862B' }, test: { nom: 'Test', couleur: '#3D5FA8' } }
// Méthodes de F2, de la plus simple à la plus élaborée : une seule teinte, du clair au foncé (ordre porteur de sens).
export const METHODES = {
  'mots-clés': { nom: 'Mots-clés', couleur: '#B9C3D6' }, BM25: { nom: 'BM25', couleur: '#8797B5' },
  'TF-IDF': { nom: 'TF-IDF', couleur: '#566A92' }, 'retenu (D-012)': { nom: 'Modèle retenu', couleur: '#14213D' },
}
export const GRILLE = '#E7E3D9'
export const TEXTE_PALE = '#8A91A0'

export const nombre = (x, chiffres = 3) => (x == null ? '—' : x.toLocaleString('fr-FR', { minimumFractionDigits: 0, maximumFractionDigits: chiffres }))
