// Écran Hypothèse (F4) : le contrat implique-t-il, contredit-il ou ignore-t-il une phrase ? Verdict, certitude, évidences.
import { useState } from 'react'
import { CircleCheck, CircleHelp, CircleX, FileText, Loader2, Scale } from 'lucide-react'
import { envoyerJson } from '../lib/api'
import { pourcent } from '../lib/format'
import { Carte, Erreur } from '../components/ui'
import Trace from '../components/Trace'

const VERDICTS = {
  Entailment: { nom: 'Le contrat implique l’hypothèse', icone: CircleCheck, classe: 'border-confidentialite/40 bg-confidentialite/5 text-confidentialite' },
  Contradiction: { nom: 'Le contrat contredit l’hypothèse', icone: CircleX, classe: 'border-resiliation/40 bg-resiliation/5 text-resiliation' },
  NotMentioned: { nom: 'Non mentionné : rien de fiable dans le contrat', icone: CircleHelp, classe: 'border-trait bg-parchemin/60 text-encre-doux' },
}
const EXEMPLES = ['Some obligations of Agreement may survive termination of Agreement.',
  'Receiving Party shall destroy or return some Confidential Information upon the termination of Agreement.',
  'Agreement shall not grant Receiving Party any right to Confidential Information.']

export default function Hypothese({ contrat, voir }) {
  const [hypothese, setHypothese] = useState('')
  const [resultat, setResultat] = useState(null)
  const [attente, setAttente] = useState(false)
  async function verifier(texte = hypothese) {
    if (texte.trim().length < 3) return
    setHypothese(texte); setAttente(true); setResultat(null)
    try { setResultat(await envoyerJson(`/contrats/${contrat.id}/nli`, { hypothese: texte })) } catch (err) { setResultat({ erreur: err.message }) }
    setAttente(false)
  }
  const v = resultat && !resultat.erreur ? VERDICTS[resultat.etiquette] : null
  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <Carte className="p-5">
        <p className="flex items-center gap-2 font-titre text-[17px] font-semibold text-nuit"><Scale size={17} className="text-or" aria-hidden />Confronter une hypothèse au contrat</p>
        <p className="mt-1 text-[12.5px] text-encre-doux">Écrivez une phrase en anglais : le modèle NLI dit si le contrat l’<em>implique</em>, la <em>contredit</em> ou ne la mentionne pas, et montre les phrases qui l’appuient. Modèle entraîné sur des accords de confidentialité (ContractNLI) : il est plus fiable sur ce type de clause.</p>
        <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); verifier() }}>
          <label className="flex-1"><span className="sr-only">Hypothèse</span>
            <input className="champ py-2.5" value={hypothese} onChange={(e) => setHypothese(e.target.value)} placeholder="Par ex. Some obligations of Agreement may survive termination of Agreement." /></label>
          <button className="bouton-principal px-4" disabled={attente || hypothese.trim().length < 3}>{attente ? <Loader2 size={14} className="animate-spin" /> : <Scale size={14} />} Vérifier</button>
        </form>
        <div className="mt-3 flex flex-wrap gap-2">{EXEMPLES.map((e) => <button key={e} type="button" className="bouton text-[11.5px]" onClick={() => verifier(e)}>{e}</button>)}</div>
      </Carte>
      {attente && <p className="flex items-center gap-2 text-[12.5px] text-encre-doux"><Loader2 size={13} className="animate-spin text-or" /> Lecture de toutes les phrases du contrat par le modèle NLI…</p>}
      {resultat?.erreur && <Erreur>Impossible de vérifier l’hypothèse : {resultat.erreur}</Erreur>}
      {v && (
        <Carte className="p-5">
          <div className={`flex items-center gap-3 rounded border px-4 py-3 ${v.classe}`}>
            <v.icone size={20} aria-hidden />
            <div><p className="font-titre text-[17px] font-semibold">{v.nom}</p>
              <p className="text-[12px] opacity-80">{resultat.certitude != null ? `certitude estimée ${pourcent(resultat.certitude)} (score brut ${resultat.score})` : 'aucune phrase ne dépasse le seuil de confiance'}</p></div>
          </div>
          {resultat.evidences.length > 0 && (
            <div className="mt-4 space-y-2">
              <p className="text-[12px] font-semibold text-encre-doux">Phrases qui appuient la décision</p>
              {resultat.evidences.map((e) => (
                <blockquote key={e.segment_id} className="rounded border-l-[3px] border-or bg-parchemin/60 px-3 py-2 text-[12.5px] leading-snug">
                  <button type="button" onClick={() => voir(e.page, e.segment_id)} className="float-right ml-2 inline-flex items-center gap-1 rounded border border-trait bg-white px-2 py-0.5 text-[11px] tabular-nums hover:border-or"><FileText size={11} /> p. {e.page}</button>
                  « {e.citation} »
                </blockquote>
              ))}
            </div>
          )}
          <Trace id={resultat.trace_id} />
        </Carte>
      )}
    </div>
  )
}
