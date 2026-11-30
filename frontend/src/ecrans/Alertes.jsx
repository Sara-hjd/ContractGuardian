// Écran Alertes (F3, expérimental) : deux passages côte à côte, motif en clair, revue « à vérifier / vérifié / rejeté ».
import { useEffect, useState } from 'react'
import { ArrowLeftRight, TriangleAlert } from 'lucide-react'
import { appeler } from '../lib/api'
import { FAMILLE } from '../lib/familles'
import { extrait } from '../lib/format'
import { useRevues } from '../lib/useRevues'
import { BadgeExperimental, BadgeFamille, EtatVide, Erreur, InfoBulle, Squelette } from '../components/ui'
import Revue from '../components/Revue'

// Motifs de la règle d'alerte v1 (D-018), en clair.
const MOTIFS = {
  R1: { nom: 'Contradiction possible', aide: 'Le modèle NLI estime que les deux passages peuvent se contredire (probabilité ≥ 0,5).' },
  R2: { nom: 'Délais différents', aide: 'Les deux passages mentionnent des délais (jours, mois, ans) qui ne sont pas les mêmes.' },
  R3: { nom: 'Exception', aide: 'L’un des passages contient une formule d’exception (« notwithstanding », « except »…) qui peut limiter l’autre.' },
}

function Passage({ titre, clause, voir }) {
  const f = FAMILLE[clause.famille]
  return (
    <div className="flex min-w-0 flex-1 flex-col rounded border border-trait bg-parchemin/40 p-3" style={{ borderLeft: `3px solid ${f.couleur}` }}>
      <div className="mb-1.5 flex items-center gap-2 text-[11px] text-encre-doux">
        <span className="font-semibold uppercase tracking-wide">{titre}</span><BadgeFamille famille={clause.famille} />
        <button type="button" onClick={() => voir(clause.page, clause.segment_id)} className="ml-auto rounded border border-trait bg-white px-2 py-0.5 tabular-nums hover:border-or hover:text-or-600">p. {clause.page}</button>
      </div>
      <p className="text-[12.5px] leading-snug text-encre">{extrait(clause.citation, 420)}</p>
    </div>
  )
}

export default function Alertes({ contrat, voir }) {
  const [donnees, setDonnees] = useState(null)
  const [erreur, setErreur] = useState('')
  const [revues, rechargerRevues] = useRevues(contrat.id)
  useEffect(() => { appeler(`/contrats/${contrat.id}/alertes`).then(setDonnees).catch((e) => setErreur(e.message)) }, [contrat.id])

  if (erreur) return <Erreur>Impossible de calculer les alertes : {erreur}</Erreur>
  if (!donnees) return <div className="space-y-3"><p className="text-[13px] text-encre-doux">Analyse des paires de clauses (modèle NLI)…</p><Squelette lignes={5} /></div>
  const traitees = donnees.alertes.filter((a) => revues[`alerte:${a.cle}`] && revues[`alerte:${a.cle}`].statut !== 'a_verifier').length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-start gap-3 rounded border border-or/40 bg-or-100/60 px-4 py-3 text-[13px]">
        <TriangleAlert size={16} className="mt-0.5 text-or-600" aria-hidden />
        <div className="flex-1">
          <p className="font-semibold text-nuit">Points à vérifier entre clauses <BadgeExperimental /></p>
          <p className="text-encre-doux">{donnees.note}</p>
        </div>
        <span className="text-[12px] text-encre-doux tabular-nums">{traitees}/{donnees.alertes.length} tranchées</span>
      </div>
      {donnees.alertes.length === 0 && <EtatVide icone={TriangleAlert} titre="Aucun point à vérifier signalé">La règle d’alerte n’a trouvé aucune paire de clauses à relire dans ce contrat.</EtatVide>}
      {donnees.alertes.map((a, i) => (
        <article key={a.cle} className="carte p-4" aria-label={`Alerte ${i + 1}`}>
          <header className="mb-3 flex flex-wrap items-center gap-2">
            <span className="font-titre text-[16px] font-semibold text-nuit">Point {i + 1}</span>
            {a.raisons.map((r) => (
              <span key={r} className="etiquette gap-1 border border-trait bg-parchemin text-encre">{MOTIFS[r]?.nom || r}<InfoBulle texte={MOTIFS[r]?.aide || r} libelle={`Motif ${r}`} /></span>
            ))}
            <span className="text-[11px] text-encre-pale">contradiction estimée {Math.round(a.p_contradiction * 100)} %</span>
            <span className="ml-auto"><Revue contratId={contrat.id} cible="alerte" cle={a.cle} revues={revues} onChange={rechargerRevues} /></span>
          </header>
          <div className="flex flex-col gap-3 lg:flex-row lg:items-stretch">
            <Passage titre="Passage A" clause={a.clause_a} voir={voir} />
            <ArrowLeftRight size={16} className="hidden shrink-0 self-center text-encre-pale lg:block" aria-hidden />
            <Passage titre="Passage B" clause={a.clause_b} voir={voir} />
          </div>
        </article>
      ))}
    </div>
  )
}
