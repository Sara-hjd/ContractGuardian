// Écran Questions (F5) : conversation ; réponse rapide (extractif), réponse rédigée et vérifiée (LLM), ou « Expliquer un terme ».
// Chaque réponse cite le texte (page cliquable) ou s'abstient en disant pourquoi.
import { useEffect, useRef, useState } from 'react'
import { BookOpen, Bot, CircleSlash, FileText, Loader2, Quote, Send, User, Zap } from 'lucide-react'
import { envoyerJson } from '../lib/api'
import { useRevues } from '../lib/useRevues'
import Revue from '../components/Revue'
import Trace from '../components/Trace'

const MODES = [
  { cle: 'extractif', nom: 'Réponse rapide', aide: 'Cite le passage le plus proche, ou s’abstient (immédiat).', icone: Zap },
  { cle: 'rag', nom: 'Réponse rédigée', aide: 'Un LLM local rédige une réponse ; chaque citation est vérifiée mot pour mot puis par le modèle NLI (quelques secondes, jusqu’à environ 1 minute).', icone: Bot },
  { cle: 'explication', nom: 'Expliquer un terme', aide: 'Répond à partir des documents explicatifs (glossaires, guides publics) : information générale, pas une lecture du contrat.', icone: BookOpen },
]
const EXEMPLES = ['What is the term of the agreement and when does it expire?', 'Can either party terminate for convenience?', 'Is there a cap on liability?']
const ETAPES_LLM = ['Recherche des passages', 'Rédaction par le LLM local', 'Vérification des citations']

function Progression({ debut }) {
  const [secondes, setSecondes] = useState(0)
  useEffect(() => { const t = setInterval(() => setSecondes(Math.round((Date.now() - debut) / 1000)), 500); return () => clearInterval(t) }, [debut])
  const etape = secondes < 2 ? 0 : secondes < 8 ? 1 : 2
  return (
    <div className="rounded border border-trait bg-white p-3 text-[12px]" aria-live="polite">
      <div className="mb-2 flex items-center gap-2 text-nuit"><Loader2 size={14} className="animate-spin text-or" aria-hidden /> Réponse en préparation… <span className="ml-auto tabular-nums text-encre-pale">{secondes} s</span></div>
      <ol className="flex gap-4">{ETAPES_LLM.map((e, i) => <li key={e} className={i <= etape ? 'text-encre' : 'text-encre-pale'}>{i + 1}. {e}</li>)}</ol>
      <div className="mt-2 h-1 overflow-hidden rounded-full bg-parchemin-200"><div className="h-full bg-or transition-[width] duration-500" style={{ width: `${Math.min(95, (secondes / 60) * 100)}%` }} /></div>
    </div>
  )
}

function Citation({ c, voir }) {
  return (
    <blockquote className="rounded border-l-[3px] border-or bg-parchemin/60 px-3 py-2 text-[12.5px] leading-snug">
      <div className="mb-1 flex items-center gap-2 text-[11px] text-encre-doux"><Quote size={11} aria-hidden /> Passage cité
        <button type="button" onClick={() => voir(c.page, c.segment_id)} className="ml-auto inline-flex items-center gap-1 rounded border border-trait bg-white px-2 py-0.5 tabular-nums hover:border-or hover:text-or-600">
          <FileText size={11} aria-hidden /> p. {c.page} · {c.debut}–{c.fin}</button>
      </div>
      « {c.extrait} »
    </blockquote>
  )
}

function Explication({ e }) {
  const ou = e.page ? `page ${e.page}` : e.section ? `section « ${e.section} »` : 'introduction'
  return (
    <blockquote className="rounded border-l-[3px] border-nuit/40 bg-nuit-50 px-3 py-2 text-[12.5px] leading-snug">
      <p className="mb-1 text-[11px] font-medium text-encre-doux">Document explicatif — {e.source} · {ou}</p>
      « {e.extrait} »
      <p className="mt-1.5 text-[10.5px] text-encre-pale">Source : {e.attribution}</p>
    </blockquote>
  )
}

function Reponse({ m, contrat, voir, revues, rechargerRevues }) {
  const r = m.reponse
  if (m.erreur) return <p className="text-[13px] text-resiliation">Erreur : {m.erreur}</p>
  if (r.abstention) {
    return (
      <div className="rounded border border-trait bg-parchemin/50 p-3">
        <p className="flex items-center gap-2 font-semibold text-nuit"><CircleSlash size={15} className="text-or" aria-hidden />
          {m.mode === 'explication' ? 'Pas d’explication fiable dans les documents explicatifs' : 'Pas de réponse fiable dans ce contrat'}</p>
        <p className="mt-1 text-[12px] text-encre-doux">Raison : {r.raison}. L’outil préfère s’abstenir plutôt que d’affirmer sans preuve.</p>
        <Trace id={r.trace_id} />
      </div>
    )
  }
  return (
    <div className="space-y-2">
      {r.mention && <p className="etiquette border border-nuit/30 bg-nuit-50 text-nuit">{r.mention}</p>}
      {r.a_verifier && <p className="etiquette border border-or/50 bg-or-100 text-or-600">Réponse générée par un LLM local : à vérifier dans le texte cité</p>}
      {r.reponse && <p className="text-[14px] leading-relaxed text-encre">{r.reponse}</p>}
      {(r.citations || []).map((c, i) => <Citation key={i} c={c} voir={voir} />)}
      {(r.explications || []).map((e, i) => <Explication key={`e${i}`} e={e} />)}
      <div className="flex flex-wrap items-center gap-3">
        {m.mode !== 'explication' && r.trace_id && <Revue contratId={contrat.id} cible="reponse" cle={r.trace_id} revues={revues} onChange={rechargerRevues} />}
      </div>
      <Trace id={r.trace_id} />
    </div>
  )
}

export default function Questions({ contrat, voir }) {
  const [mode, setMode] = useState('extractif')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [attente, setAttente] = useState(null)
  const [revues, rechargerRevues] = useRevues(contrat.id)
  const fin = useRef(null)
  useEffect(() => { fin.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [messages, attente])

  async function envoyer(texte = question) {
    if (texte.trim().length < 3 || attente) return
    const m = { question: texte, mode }
    setMessages((l) => [...l, m]); setQuestion(''); setAttente({ debut: Date.now(), mode })
    try {
      m.reponse = mode === 'explication' ? await envoyerJson('/explications', { question: texte })
        : await envoyerJson(`/contrats/${contrat.id}/questions`, { question: texte, mode })
    } catch (err) { m.erreur = err.message }
    setAttente(null); setMessages((l) => [...l])
  }
  const modeChoisi = MODES.find((x) => x.cle === mode)

  return (
    <div className="mx-auto flex max-w-4xl flex-col">
      <div className="mb-4 grid gap-2 sm:grid-cols-3" role="radiogroup" aria-label="Type de réponse">
        {MODES.map(({ cle, nom, aide, icone: Icone }) => (
          <button key={cle} type="button" role="radio" aria-checked={mode === cle} onClick={() => setMode(cle)}
            className={`rounded border p-3 text-left transition-colors ${mode === cle ? 'border-nuit bg-white shadow-[0_0_0_2px_rgba(20,33,61,.1)]' : 'border-trait bg-white/60 hover:border-or/60'}`}>
            <p className="flex items-center gap-2 text-[13px] font-semibold text-nuit"><Icone size={15} className="text-or" aria-hidden />{nom}</p>
            <p className="mt-1 text-[11.5px] leading-snug text-encre-doux">{aide}</p>
          </button>
        ))}
      </div>

      <div className="carte min-h-[360px] space-y-5 p-5">
        {messages.length === 0 && !attente && (
          <div className="py-8 text-center">
            <Quote size={26} className="mx-auto text-or" aria-hidden />
            <p className="mt-2 font-titre text-[18px] font-semibold text-nuit">Posez une question en anglais</p>
            <p className="mt-1 text-[12.5px] text-encre-doux">La réponse cite le texte exact du contrat, avec sa page, ou s’abstient.</p>
            <div className="mt-4 flex flex-wrap justify-center gap-2">
              {EXEMPLES.map((e) => <button key={e} type="button" className="bouton text-[12px]" onClick={() => envoyer(e)}>{e}</button>)}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className="space-y-3">
            <div className="flex justify-end gap-2">
              <div className="max-w-[80%] rounded-lg rounded-tr-sm bg-nuit px-4 py-2 text-[13.5px] text-parchemin">{m.question}
                <p className="mt-0.5 text-[10.5px] text-parchemin/60">{MODES.find((x) => x.cle === m.mode).nom}</p></div>
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-parchemin-200 text-encre-doux" aria-hidden><User size={14} /></span>
            </div>
            {(m.reponse || m.erreur) && (
              <div className="flex gap-2">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-or text-white" aria-hidden><Bot size={14} /></span>
                <div className="min-w-0 flex-1"><Reponse m={m} contrat={contrat} voir={voir} revues={revues} rechargerRevues={rechargerRevues} /></div>
              </div>
            )}
          </div>
        ))}
        {attente && (attente.mode === 'extractif'
          ? <p className="flex items-center gap-2 text-[12px] text-encre-doux"><Loader2 size={13} className="animate-spin text-or" aria-hidden /> Recherche du passage…</p>
          : <Progression debut={attente.debut} />)}
        <div ref={fin} />
      </div>

      <form className="sticky bottom-0 mt-3 flex gap-2 bg-parchemin py-2" onSubmit={(e) => { e.preventDefault(); envoyer() }}>
        <label className="flex-1"><span className="sr-only">Votre question</span>
          <input className="champ py-2.5" value={question} onChange={(e) => setQuestion(e.target.value)} disabled={!!attente}
            placeholder={mode === 'explication' ? 'Terme à expliquer, par ex. What is a liability cap?' : 'Question en anglais, par ex. What is the notice period to terminate?'} />
        </label>
        <button className="bouton-principal px-4" disabled={!!attente || question.trim().length < 3}><Send size={14} aria-hidden /> Demander</button>
      </form>
      <p className="text-[11px] text-encre-pale">Mode : {modeChoisi.nom}. Les réponses sont enregistrées dans l’Historique avec leur trace.</p>
    </div>
  )
}
