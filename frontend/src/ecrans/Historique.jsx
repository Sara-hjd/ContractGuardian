// Écran Historique (F7) : toutes les questions, explications, hypothèses, alertes et comparaisons, chacune avec sa trace.
// D-036 : qui a lancé chaque exécution, et l'historique des revues (qui, quand, ancien → nouveau statut).
import { useEffect, useState } from 'react'
import { BookOpen, Bot, ClipboardCheck, Download, GitCompareArrows, History, Scale, TriangleAlert, Zap } from 'lucide-react'
import { appeler } from '../lib/api'
import { EtatVide, Erreur, Squelette } from '../components/ui'
import Trace from '../components/Trace'

const TYPES = {
  question_extractif: { nom: 'Réponse rapide', icone: Zap }, question_rag: { nom: 'Réponse rédigée', icone: Bot },
  explication: { nom: 'Explication', icone: BookOpen }, nli: { nom: 'Hypothèse', icone: Scale },
  alertes: { nom: 'Calcul des alertes', icone: TriangleAlert }, comparaison: { nom: 'Comparaison', icone: GitCompareArrows },
  export: { nom: 'Export du rapport', icone: Download },
}
const STATUT = { a_verifier: 'à vérifier', verifie: 'vérifié', rejete: 'rejeté' }
const CIBLE = { clause: 'Clause', alerte: 'Alerte', reponse: 'Réponse' }

function DecisionsRevue({ contratId }) {
  const [liste, setListe] = useState(null)
  useEffect(() => { appeler(`/contrats/${contratId}/revues/historique`).then((d) => setListe(d.historique)).catch(() => setListe([])) }, [contratId])
  if (!liste || liste.length === 0) return null
  return (
    <section className="carte p-4" aria-labelledby="titre-revues">
      <h3 id="titre-revues" className="mb-2 flex items-center gap-2 text-[15px] font-semibold"><ClipboardCheck size={15} className="text-or" aria-hidden />Décisions de revue</h3>
      <table className="w-full text-left text-[12.5px]">
        <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1 font-medium">Quand</th><th className="font-medium">Qui</th><th className="font-medium">Élément</th><th className="font-medium">Statut</th></tr></thead>
        <tbody>{liste.map((d, i) => (
          <tr key={i} className="border-t border-trait">
            <td className="py-1.5 tabular-nums text-encre-doux">{d.quand.slice(0, 16).replace('T', ' ')}</td>
            <td>{d.par} <span className="text-encre-pale">({d.role})</span></td>
            <td>{CIBLE[d.cible]} n° {d.cle}</td>
            <td>{d.ancien_statut ? STATUT[d.ancien_statut] : 'non revu'} → <b className="font-semibold">{STATUT[d.nouveau_statut]}</b></td>
          </tr>))}</tbody>
      </table>
    </section>
  )
}

function resume(e) {
  const r = e.resultat
  if (e.type === 'alertes') return `${(r.alertes || []).length} point(s) à vérifier sur ${e.entree.paires_evaluees} paires`
  if (e.type === 'comparaison') return `${r.changements} changement(s) avec la version ${e.entree.v1}`
  if (e.type === 'export') return `Rapport ${(e.entree.format || '').toUpperCase()} téléchargé`
  if (r.abstention) return `Abstention — ${r.raison}`
  if (e.type === 'nli') return `${{ Entailment: 'Implique l’hypothèse', Contradiction: 'Contredit l’hypothèse', NotMentioned: 'Non mentionné' }[r.etiquette] || r.etiquette}${r.certitude != null ? ` (certitude ${Math.round(r.certitude * 100)} %)` : ''}`
  const pages = [...new Set((r.citations || []).map((c) => c.page))]
  return `${r.reponse || 'Passage cité'}${pages.length ? ` — p. ${pages.join(', ')}` : ''}`
}

export default function Historique({ contrat }) {
  const [executions, setExecutions] = useState(null)
  const [erreur, setErreur] = useState('')
  const [masquerAlertes, setMasquerAlertes] = useState(true)
  useEffect(() => { appeler(`/contrats/${contrat.id}/executions`).then((d) => setExecutions(d.executions)).catch((e) => setErreur(e.message)) }, [contrat.id])
  if (erreur) return <Erreur>Impossible de charger l’historique : {erreur}</Erreur>
  if (!executions) return <Squelette lignes={6} />
  const liste = executions.filter((e) => !(masquerAlertes && e.type === 'alertes'))
  return (
    <div className="mx-auto max-w-4xl space-y-3">
      <DecisionsRevue contratId={contrat.id} />
      <div className="flex items-center gap-3 text-[12.5px] text-encre-doux">
        <span>{liste.length} élément(s)</span>
        <label className="ml-auto flex items-center gap-2"><input type="checkbox" checked={masquerAlertes} onChange={(e) => setMasquerAlertes(e.target.checked)} />Masquer les calculs d’alertes</label>
      </div>
      {liste.length === 0 && <EtatVide icone={History} titre="Aucune question pour ce contrat">Les questions, hypothèses et comparaisons apparaîtront ici, chacune avec sa trace (modèles, paramètres, passages lus).</EtatVide>}
      <ol className="relative space-y-3 border-l border-trait pl-5">
        {liste.map((e) => {
          const t = TYPES[e.type] || { nom: e.type, icone: History }
          return (
            <li key={e.id} className="carte relative p-4">
              <span className="absolute -left-[29px] top-4 grid h-6 w-6 place-items-center rounded-full border border-trait bg-white text-or" aria-hidden><t.icone size={12} /></span>
              <div className="flex flex-wrap items-baseline gap-2">
                <p className="font-semibold text-nuit">{e.entree.question || e.entree.hypothese || t.nom}</p>
                <span className="text-[11px] text-encre-pale">{t.nom} · {e.cree_le.slice(0, 16).replace('T', ' ')} · {e.duree_s} s{e.par ? ` · par ${e.par}` : ''}</span>
              </div>
              <p className="mt-1 text-[12.5px] text-encre-doux">{resume(e)}</p>
              <Trace id={e.id} />
            </li>
          )
        })}
      </ol>
    </div>
  )
}
