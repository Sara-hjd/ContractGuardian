// Tableau de bord administrateur (D-036) : cinq sections. Rempli à l'étape 5.
import { LayoutDashboard } from 'lucide-react'
import { EtatVide } from '../../components/ui'

export default function TableauDeBord() {
  return (
    <main className="flex-1 overflow-y-auto px-8 py-6">
      <EtatVide icone={LayoutDashboard} titre="Tableau de bord">Les cinq sections arrivent à l’étape suivante.</EtatVide>
    </main>
  )
}
