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

// Issues du RAG (D-037), dans l'ordre du parcours d'une question ; palette validée (validate_palette.js, mode clair).
export const ISSUES_RAG = [
  { nom: 'Réponse donnée (citation et NLI vérifiées)', couleur: '#227B50' },
  { nom: 'Abstention du LLM', couleur: '#3D5FA8' },
  { nom: 'Refusée par la vérification NLI', couleur: '#B8862B' },
  { nom: 'Refusée : citation invalide', couleur: '#A4473F' },
]

// Statut d'une métrique du référentiel : toujours un libellé et une icône, jamais la couleur seule.
export const STATUTS = {
  mesuree: { classe: 'border-confidentialite/40 bg-confidentialite/10 text-confidentialite' },
  apres_coup: { classe: 'border-[#3D5FA8]/40 bg-[#3D5FA8]/10 text-[#3D5FA8]' },
  remplacee: { classe: 'border-or/50 bg-or-100 text-or-600' },
  non_pertinente: { classe: 'border-trait bg-parchemin-200 text-encre-doux' },
  non_mesuree: { classe: 'border-resiliation/30 bg-resiliation/5 text-resiliation' },
  a_faire: { classe: 'border-nuit/30 bg-nuit-50 text-nuit' },
}
