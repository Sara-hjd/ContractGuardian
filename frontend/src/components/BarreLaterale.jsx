// Barre latérale : import (glisser-déposer, étapes), recherche, contrats en cartes.
// D-036 : le relecteur voit les contrats de l'équipe (filtre « Équipe » / « Mes contrats », propriétaire affiché).
import { useEffect, useRef, useState } from 'react'
import { Check, FileText, Loader2, Search, UploadCloud } from 'lucide-react'
import { appeler } from '../lib/api'
import { FAMILLES } from '../lib/familles'
import { dateCourte, nomLisible } from '../lib/format'

const ETAPES = ['Lecture du PDF', 'Découpage en passages', 'Détection des clauses']

function Import({ onImporte }) {
  const [survol, setSurvol] = useState(false)
  const [etat, setEtat] = useState(null) // { nom, etape, erreur, resume }
  const champ = useRef(null)
  const minuteur = useRef(null)
  useEffect(() => () => clearInterval(minuteur.current), [])

  async function importer(fichier) {
    if (!fichier) return
    if (!fichier.name.toLowerCase().endsWith('.pdf')) { setEtat({ nom: fichier.name, erreur: 'Seuls les fichiers PDF sont acceptés.' }); return }
    setEtat({ nom: fichier.name, etape: 0 })
    // L'API fait les trois étapes en un appel : l'affichage avance au fil du temps, puis se valide à la réponse.
    minuteur.current = setInterval(() => setEtat((e) => (e && e.etape < ETAPES.length - 1 ? { ...e, etape: e.etape + 1 } : e)), 3500)
    const formulaire = new FormData()
    formulaire.append('fichier', fichier)
    try {
      const resume = await appeler('/contrats', { method: 'POST', body: formulaire })
      setEtat({ nom: fichier.name, etape: ETAPES.length, resume })
      onImporte(resume.id)
    } catch (err) {
      setEtat({ nom: fichier.name, erreur: `Échec de l’import : ${err.message}` })
    } finally { clearInterval(minuteur.current) }
  }

  return (
    <div>
      <div role="button" tabIndex={0} aria-label="Importer un contrat PDF"
        onClick={() => champ.current?.click()} onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && champ.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setSurvol(true) }} onDragLeave={() => setSurvol(false)}
        onDrop={(e) => { e.preventDefault(); setSurvol(false); importer(e.dataTransfer.files[0]) }}
        className={`cursor-pointer rounded border-[1.5px] border-dashed p-4 text-center transition-colors ${survol ? 'border-or bg-or-100' : 'border-or/60 bg-white hover:bg-or-100/50'}`}>
        <UploadCloud size={22} className="mx-auto mb-1 text-or" aria-hidden />
        <p className="text-[13px] font-semibold text-nuit">Importer un contrat</p>
        <p className="text-[12px] text-encre-doux">Glisser-déposer un PDF ou cliquer</p>
        <input ref={champ} type="file" accept="application/pdf" className="hidden" onChange={(e) => importer(e.target.files[0])} />
      </div>
      {etat && (
        <div className="mt-3 rounded border border-trait bg-white p-3 text-[12px]" aria-live="polite">
          <p className="mb-2 truncate font-medium text-nuit" title={etat.nom}>{etat.nom}</p>
          {etat.erreur ? <p className="text-resiliation">{etat.erreur}</p> : (
            <ol className="space-y-1.5">
              {ETAPES.map((nom, i) => (
                <li key={nom} className={`flex items-center gap-2 ${i <= etat.etape ? 'text-encre' : 'text-encre-pale'}`}>
                  {i < etat.etape ? <Check size={13} className="text-confidentialite" /> : i === etat.etape ? <Loader2 size={13} className="animate-spin text-or" /> : <span className="h-[13px] w-[13px] rounded-full border border-trait" />}
                  {nom}
                </li>
              ))}
            </ol>
          )}
          {etat.resume && (
            <p className="mt-2 text-encre-doux">
              {etat.resume.nb_pages} pages · {etat.resume.segments} passages · {etat.resume.clauses_detectees} clauses
              {etat.resume.pages_sans_texte?.length > 0 && <span className="text-resiliation"> · pages sans texte : {etat.resume.pages_sans_texte.join(', ')}</span>}
            </p>
          )}
        </div>
      )}
    </div>
  )
}

export default function BarreLaterale({ contrats, choisi, onChoisir, onImporte, chargement, compte }) {
  const [recherche, setRecherche] = useState('')
  const [portee, setPortee] = useState('equipe')
  const relecteur = compte?.role === 'relecteur'
  const filtres = contrats
    .filter((c) => !relecteur || portee === 'equipe' || c.proprietaire_id === compte.id)
    .filter((c) => `${nomLisible(c.titre)} ${c.titre}`.toLowerCase().includes(recherche.toLowerCase()))
  return (
    <aside className="flex h-full flex-col gap-4 border-r border-trait bg-white/70 p-4">
      <Import onImporte={onImporte} />
      <label className="relative block">
        <span className="sr-only">Rechercher un contrat</span>
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-encre-pale" aria-hidden />
        <input className="champ pl-8" placeholder="Rechercher un contrat…" value={recherche} onChange={(e) => setRecherche(e.target.value)} />
      </label>
      {relecteur && (
        <div className="grid grid-cols-2 rounded border border-trait bg-white p-0.5 text-[12px]" role="radiogroup" aria-label="Contrats affichés">
          {[['equipe', 'Équipe'], ['miens', 'Mes contrats']].map(([cle, nom]) => (
            <button key={cle} type="button" role="radio" aria-checked={portee === cle} onClick={() => setPortee(cle)}
              className={`rounded px-2 py-1 font-medium ${portee === cle ? 'bg-nuit text-parchemin' : 'text-encre-doux hover:text-nuit'}`}>{nom}</button>
          ))}
        </div>
      )}
      <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-encre-pale">
        <span>{relecteur && portee === 'equipe' ? 'Contrats de l’équipe' : 'Mes contrats'}</span><span>{filtres.length}</span>
      </div>
      <ul className="-mr-2 flex-1 space-y-2 overflow-y-auto pr-2">
        {chargement && [0, 1, 2].map((i) => <li key={i} className="squelette h-[78px]" />)}
        {!chargement && filtres.length === 0 && <li className="text-[12px] text-encre-doux">Aucun contrat. Importez un PDF pour commencer.</li>}
        {filtres.map((c) => {
          const total = Object.values(c.clauses || {}).reduce((a, b) => a + b, 0)
          const actif = c.id === choisi
          return (
            <li key={c.id}>
              <button type="button" onClick={() => onChoisir(c.id)} aria-current={actif ? 'true' : undefined}
                className={`w-full rounded border bg-white p-3 text-left transition-shadow ${actif ? 'border-nuit shadow-[0_0_0_2px_rgba(20,33,61,.12)]' : 'border-trait hover:border-or/60'}`}>
                <div className="flex items-start gap-2">
                  <FileText size={15} className="mt-0.5 shrink-0 text-or" aria-hidden />
                  <span className="text-[13px] font-semibold leading-snug text-nuit">{nomLisible(c.titre)}</span>
                </div>
                <p className="mt-1 pl-[23px] text-[11px] text-encre-doux">{c.nb_pages} pages · {dateCourte(c.importe_le)} · {total} clauses</p>
                {relecteur && <p className="pl-[23px] text-[11px] text-encre-pale">importé par {c.proprietaire_id === compte.id ? 'vous' : c.proprietaire}</p>}
                <div className="mt-2 flex gap-1 pl-[23px]" aria-label="Clauses par famille">
                  {FAMILLES.map((f) => (c.clauses?.[f.cle] ? (
                    <span key={f.cle} title={`${f.nom} : ${c.clauses[f.cle]}`} className="h-1.5 rounded-full" style={{ width: Math.max(8, c.clauses[f.cle] * 5), background: f.couleur }} />
                  ) : null))}
                </div>
              </button>
            </li>
          )
        })}
      </ul>
    </aside>
  )
}
