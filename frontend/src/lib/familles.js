// Les quatre familles de clauses (D-002, D-009) : libellé, couleur fixe, icône, explication.
import { Clock, DoorOpen, ShieldAlert, Lock } from 'lucide-react'

export const FAMILLES = [
  { cle: 'durée', nom: 'Durée', couleur: '#3159A3', icone: Clock, aide: 'Date d’effet, échéance, renouvellement, préavis de non-renouvellement.' },
  { cle: 'résiliation', nom: 'Résiliation', couleur: '#9B2C2C', icone: DoorOpen, aide: 'Fin anticipée du contrat : pour convenance, pour faute, et ses suites.' },
  { cle: 'responsabilité', nom: 'Responsabilité', couleur: '#B7791F', icone: ShieldAlert, aide: 'Plafonds, exclusions de dommages, responsabilité non plafonnée.' },
  { cle: 'confidentialité', nom: 'Confidentialité', couleur: '#227B50', icone: Lock, aide: 'Informations confidentielles, exceptions, durée de l’obligation.' },
]
export const FAMILLE = Object.fromEntries(FAMILLES.map((f) => [f.cle, f]))

// Libellés de la certitude affichée (D-035) : seuils d'AFFICHAGE sur la certitude calibrée (D-030).
// Ils ne changent aucune décision : toute clause montrée a déjà dépassé le seuil figé de sa famille (D-031).
export const SEUILS_LIBELLE = { probable: 0.6, possible: 0.3 }
export function libelleCertitude(certitude) {
  if (certitude == null) return { texte: 'non calibrée', ton: 'neutre' }
  if (certitude >= SEUILS_LIBELLE.probable) return { texte: 'probable', ton: 'fort' }
  if (certitude >= SEUILS_LIBELLE.possible) return { texte: 'possible', ton: 'moyen' }
  return { texte: 'à confirmer', ton: 'faible' }
}

export const AIDE_CERTITUDE =
  'Pourquoi montrer des clauses peu certaines ? Les seuils de détection ont été choisis pour retrouver le plus de clauses possible ' +
  'tout en gardant au moins 50 % de détections justes sur la validation (D-012) : mieux vaut signaler un passage de trop que rater une clause. ' +
  'La certitude est une estimation calibrée (D-030) ; chaque détection reste à vérifier dans le texte.'
