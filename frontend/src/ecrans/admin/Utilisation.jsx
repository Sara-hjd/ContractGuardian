// Section « Utilisation » (D-036) : indicateurs d'USAGE, non scientifiques (ils ne mesurent pas la qualité des modèles).
import { Activity, Info } from 'lucide-react'
import { Carte, TitreSection } from '../../components/ui'
import { BarreSegmentee, ColonnesJours, VueTableau } from './graphiques'
import { nombre } from './palette'

// Palette validée (scripts/validate_palette.js) : vérifié, à vérifier, rejeté — toutes les vérifications passent.
const STATUTS = [
  { cle: 'verifie', nom: 'Validées (vérifié)', couleur: '#227B50' },
  { cle: 'a_verifier', nom: 'À vérifier', couleur: '#B8862B' },
  { cle: 'rejete', nom: 'Rejetées', couleur: '#A4473F' },
]
const TYPES = { question_extractif: 'Question — réponse rapide', question_rag: 'Question — réponse rédigée', explication: 'Explication d’un terme',
  nli: 'Hypothèse (NLI)', alertes: 'Calcul des alertes', comparaison: 'Comparaison de versions', export: 'Export du rapport' }

function Tuile({ libelle, valeur, detail }) {
  return (
    <Carte className="p-4">
      <p className="text-[12px] text-encre-doux">{libelle}</p>
      <p className="mt-1 text-[28px] font-semibold leading-none text-nuit">{valeur}</p>
      {detail && <p className="mt-1.5 text-[11.5px] text-encre-pale">{detail}</p>}
    </Carte>
  )
}

export default function Utilisation({ donnees }) {
  const pc = (x) => (x == null ? '—' : `${nombre(x * 100, 1)} %`)
  return (
    <div className="space-y-5">
      <p className="inline-flex items-center gap-2 rounded border border-or/40 bg-or-100 px-3 py-2 text-[12.5px] text-or-600"><Info size={14} aria-hidden /><b className="font-semibold">Indicateurs d’usage, non scientifiques.</b> {donnees.mention.split(' : ')[1]}</p>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Tuile libelle="Contrats importés" valeur={donnees.contrats_importes} />
        <Tuile libelle="Questions posées" valeur={donnees.questions} />
        <Tuile libelle="Exports de rapport" valeur={donnees.exports} />
        <Tuile libelle="Taux d’abstention" valeur={pc(donnees.taux_abstention)} detail="part des questions sans réponse fiable" />
        <Tuile libelle="Temps de réponse moyen" valeur={donnees.temps_reponse_moyen_s == null ? '—' : `${nombre(donnees.temps_reponse_moyen_s, 1)} s`} detail="questions, tous modes" />
      </div>

      <Carte className="p-5">
        <TitreSection icone={Activity}>Activité par jour ({donnees.fenetre_jours} derniers jours)</TitreSection>
        <ColonnesJours jours={donnees.activite} titre="Nombre d'actions par jour : imports, questions, exports et autres" />
        <p className="mt-1 text-[11.5px] text-encre-pale">Actions : imports, questions, exports, hypothèses, calculs d’alertes, comparaisons. Survolez une colonne pour le détail.</p>
        <VueTableau libelle="Activité par jour" entetes={['Jour', 'Imports', 'Questions', 'Exports', 'Autres']}
          lignes={donnees.activite.filter((j) => j.imports + j.questions + j.exports + j.autres > 0).map((j) => [j.jour, j.imports, j.questions, j.exports, j.autres])} />
      </Carte>

      <div className="grid gap-5 lg:grid-cols-2">
        <Carte className="p-5">
          <TitreSection icone={Activity}>Retours des relecteurs</TitreSection>
          {['clause', 'alerte'].map((cible) => {
            const r = donnees.revues[cible] || { verifie: 0, a_verifier: 0, rejete: 0, part_validees: null }
            return (
              <div key={cible} className="mb-4">
                <p className="mb-1.5 text-[12.5px] font-semibold text-nuit">{cible === 'clause' ? 'Clauses détectées' : 'Alertes'}
                  <span className="ml-2 font-normal text-encre-doux">{r.part_validees == null ? 'aucune décision tranchée' : `${pc(r.part_validees)} validées parmi les décisions tranchées`}</span></p>
                <BarreSegmentee libelle={`Statuts de revue des ${cible}s`} parts={STATUTS.map((s) => ({ nom: s.nom, couleur: s.couleur, valeur: r[s.cle] || 0 }))} />
              </div>
            )
          })}
        </Carte>
        <Carte className="p-5">
          <TitreSection icone={Activity}>Par type d’action</TitreSection>
          <table className="w-full text-left text-[12.5px]">
            <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1 font-medium">Type</th><th className="text-right font-medium">Nombre</th><th className="text-right font-medium">Durée moyenne</th><th className="text-right font-medium">Abstention</th></tr></thead>
            <tbody className="tabular-nums">{Object.entries(donnees.par_type).map(([t, v]) => (
              <tr key={t} className="border-t border-trait"><td className="py-1.5">{TYPES[t] || t}</td><td className="text-right">{v.nombre}</td>
                <td className="text-right">{v.duree_moyenne_s == null ? '—' : `${nombre(v.duree_moyenne_s, 2)} s`}</td>
                <td className="text-right">{donnees.abstention_par_mode[t] ? pc(donnees.abstention_par_mode[t].taux) : '—'}</td></tr>
            ))}</tbody>
          </table>
        </Carte>
      </div>
    </div>
  )
}
