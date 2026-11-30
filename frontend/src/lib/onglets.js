// Onglets de la vue d'un contrat.
import { BarChart3, FileText, GitCompareArrows, History, ListChecks, MessagesSquare, Scale, TriangleAlert } from 'lucide-react'

export const ONGLETS = [
  { cle: 'synthese', nom: 'Synthèse', icone: BarChart3 },
  { cle: 'document', nom: 'Document', icone: FileText },
  { cle: 'clauses', nom: 'Clauses', icone: ListChecks },
  { cle: 'alertes', nom: 'Alertes', icone: TriangleAlert },
  { cle: 'questions', nom: 'Questions', icone: MessagesSquare },
  { cle: 'hypothese', nom: 'Hypothèse', icone: Scale },
  { cle: 'comparer', nom: 'Comparer', icone: GitCompareArrows },
  { cle: 'historique', nom: 'Historique', icone: History },
]
