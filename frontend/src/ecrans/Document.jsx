// Écran Document : PDF page par page, surlignage par famille dessiné par l'interface (rectangles D-028),
// miniatures, zoom, liste des clauses ; clic sur une clause ou sur un surlignage = sélection et bonne page.
import { useEffect, useMemo, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, FileWarning, Minus, Plus } from 'lucide-react'
import { API, appeler } from '../lib/api'
import { FAMILLE, FAMILLES } from '../lib/familles'
import { EtatVide, Erreur, Squelette } from '../components/ui'
import ListeClauses from '../components/ListeClauses'
import { defilerDans } from '../lib/defiler'

const imagePage = (id, n) => `${API}/contrats/${id}/pages/${n}/image?familles=`
const ZOOMS = [0.75, 1, 1.25, 1.5]

export default function Document({ contrat, cible }) {
  const [clauses, setClauses] = useState(null)
  const [pages, setPages] = useState(null)
  const [erreur, setErreur] = useState('')
  const [page, setPage] = useState(cible?.page || 1)
  const [zoom, setZoom] = useState(1)
  const [actives, setActives] = useState(FAMILLES.map((f) => f.cle))
  const [tri, setTri] = useState('page')
  const [selection, setSelection] = useState(null)
  const [survol, setSurvol] = useState(null)
  const [imageOk, setImageOk] = useState(true)
  const [passageCite, setPassageCite] = useState(null) // segment cité qui n'est pas une clause détectée
  const miniatures = useRef({})
  const colonneMiniatures = useRef(null)

  useEffect(() => {
    Promise.all([appeler(`/contrats/${contrat.id}/clauses`), appeler(`/contrats/${contrat.id}/pages`)])
      .then(([c, p]) => { setClauses(c.clauses); setPages(p) })
      .catch((e) => setErreur(e.message))
  }, [contrat.id])

  // Ouverture demandée depuis un autre écran (citation, clause) : bonne page et passage sélectionné.
  useEffect(() => {
    if (!cible || !clauses) return
    setPage(cible.page)
    const c = clauses.find((x) => x.segment_id === cible.segment)
    setSelection(c ? c.resultat_id : null)
    setPassageCite(null)
    if (!c && cible.segment) appeler(`/contrats/${contrat.id}/segments/${cible.segment}`).then(setPassageCite).catch(() => {})
  }, [cible, clauses, contrat.id])
  useEffect(() => { defilerDans(colonneMiniatures.current, miniatures.current[page]) }, [page, pages])

  useEffect(() => { setImageOk(true) }, [page])
  useEffect(() => {
    const touche = (e) => {
      if (e.target.closest('input,select,textarea')) return
      if (e.key === 'ArrowRight') setPage((p) => Math.min(p + 1, contrat.nb_pages))
      if (e.key === 'ArrowLeft') setPage((p) => Math.max(p - 1, 1))
    }
    window.addEventListener('keydown', touche)
    return () => window.removeEventListener('keydown', touche)
  }, [contrat.nb_pages])

  const infoPage = pages?.pages.find((p) => p.numero === page)
  const echelle = zoom * 1.0
  const largeur = (infoPage?.largeur || 595) * echelle
  const hauteur = (infoPage?.hauteur || 842) * echelle
  const calques = useMemo(() => (clauses || [])
    .filter((c) => actives.includes(c.famille))
    .flatMap((c) => (c.rectangles || []).filter((r) => r[0] === page).map((r, i) => ({ c, r, cle: `${c.resultat_id}-${i}` }))), [clauses, actives, page])

  if (erreur) return <Erreur>Impossible de charger le document : {erreur}</Erreur>
  if (!clauses || !pages) return <div className="grid grid-cols-[90px_1fr_340px] gap-5"><Squelette lignes={6} /><div className="squelette h-[700px]" /><Squelette lignes={8} /></div>
  if (!pages.contrat.pdf_disponible) {
    return <EtatVide icone={FileWarning} titre="PDF d’origine indisponible">Ce contrat a été importé avant la conservation des PDF (séance 4) : réimportez-le pour afficher les pages surlignées.</EtatVide>
  }

  const choisir = (c) => { setSelection(c.resultat_id); setPage(c.page) }
  const basculer = (f) => setActives((a) => (a.includes(f) ? a.filter((x) => x !== f) : [...a, f]))

  return (
    <div className="grid grid-cols-[88px_minmax(0,1fr)_340px] gap-5">
      <nav ref={colonneMiniatures} aria-label="Miniatures des pages" className="relative max-h-[calc(100vh-230px)] space-y-2.5 overflow-y-auto pr-1">
        {pages.pages.map((p) => {
          const familles = [...new Set(clauses.filter((c) => c.page === p.numero).map((c) => c.famille))]
          return (
            <button key={p.numero} ref={(el) => { miniatures.current[p.numero] = el }} type="button" onClick={() => setPage(p.numero)} aria-label={`Page ${p.numero}`} aria-current={p.numero === page ? 'page' : undefined}
              className={`relative block w-full overflow-hidden rounded border bg-white transition ${p.numero === page ? 'border-or ring-2 ring-or' : 'border-trait opacity-75 hover:opacity-100'}`}>
              <img src={imagePage(contrat.id, p.numero)} alt="" loading="lazy" className="block w-full" />
              <span className="absolute bottom-1 right-1 rounded bg-white/90 px-1 text-[10px] tabular-nums">{p.numero}</span>
              <span className="absolute left-1 top-1 flex gap-0.5">{familles.map((f) => <span key={f} className="h-1.5 w-1.5 rounded-full" style={{ background: FAMILLE[f].couleur }} />)}</span>
              {p.statut_extraction === 'sans_texte' && <span className="absolute inset-x-0 top-1/2 bg-resiliation/80 text-[9px] text-white">sans texte</span>}
            </button>
          )
        })}
      </nav>

      <div className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <button type="button" className="bouton px-2" aria-label="Page précédente" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={15} /></button>
          <span className="text-[13px] font-semibold tabular-nums">Page {page} / {contrat.nb_pages}</span>
          <button type="button" className="bouton px-2" aria-label="Page suivante" disabled={page >= contrat.nb_pages} onClick={() => setPage(page + 1)}><ChevronRight size={15} /></button>
          <div className="ml-2 inline-flex items-center rounded border border-trait bg-white">
            <button type="button" className="px-2 py-1.5" aria-label="Réduire" disabled={zoom === ZOOMS[0]} onClick={() => setZoom(ZOOMS[ZOOMS.indexOf(zoom) - 1])}><Minus size={13} /></button>
            <span className="w-12 text-center text-[12px] tabular-nums">{Math.round(zoom * 100)} %</span>
            <button type="button" className="px-2 py-1.5" aria-label="Agrandir" disabled={zoom === ZOOMS.at(-1)} onClick={() => setZoom(ZOOMS[ZOOMS.indexOf(zoom) + 1])}><Plus size={13} /></button>
          </div>
          <span className="ml-auto text-[12px] text-encre-pale">Survolez un passage surligné ; cliquez pour le sélectionner. Flèches ← → pour changer de page.</span>
        </div>
        {infoPage?.statut_extraction === 'sans_texte' && <div className="mb-3 rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[12px] text-resiliation">Page sans texte (scan) : elle n’est pas analysée.</div>}
        <div className="overflow-auto rounded bg-parchemin-200/60 p-4" style={{ maxHeight: 'calc(100vh - 270px)' }}>
          <div className="relative mx-auto bg-white shadow-md" style={{ width: largeur, height: hauteur }}>
            {imageOk ? <img src={imagePage(contrat.id, page)} alt={`Page ${page} du contrat`} className="absolute inset-0 h-full w-full" onError={() => setImageOk(false)} />
              : <p className="p-6 text-[13px] text-resiliation">Image de la page indisponible.</p>}
            {calques.map(({ c, r, cle }) => {
              const f = FAMILLE[c.famille]
              const choisi = selection === c.resultat_id
              const vise = survol === c.resultat_id
              return (
                <button key={cle} type="button" onClick={() => setSelection(c.resultat_id)} onMouseEnter={() => setSurvol(c.resultat_id)} onMouseLeave={() => setSurvol(null)}
                  aria-label={`${f.nom}, page ${c.page}${c.section ? `, ${c.section}` : ''}`}
                  className="absolute rounded-sm transition-colors"
                  style={{ left: r[1] * echelle - 2, top: r[2] * echelle - 2, width: (r[3] - r[1]) * echelle + 4, height: (r[4] - r[2]) * echelle + 4,
                    background: `${f.couleur}${vise || choisi ? '33' : '17'}`, borderLeft: `3px solid ${f.couleur}`,
                    outline: choisi ? '3px solid #B08D57' : vise ? `1.5px solid ${f.couleur}` : 'none', outlineOffset: choisi ? 2 : 0 }} />
              )
            })}
            {passageCite?.rectangles?.filter((r) => r[0] === page).map((r, i) => (
              <span key={`cite-${i}`} aria-label="Passage cité" className="pointer-events-none absolute rounded-sm"
                style={{ left: r[1] * echelle - 3, top: r[2] * echelle - 3, width: (r[3] - r[1]) * echelle + 6, height: (r[4] - r[2]) * echelle + 6,
                  outline: '3px solid #B08D57', outlineOffset: 2, background: '#B08D5714' }} />
            ))}
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-4 text-[12px] text-encre-doux" aria-label="Légende">
          {FAMILLES.map((f) => <span key={f.cle} className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded-sm" style={{ background: `${f.couleur}33`, borderLeft: `3px solid ${f.couleur}` }} />{f.nom}</span>)}
          <span className="inline-flex items-center gap-1.5"><span className="h-3 w-3 rounded-sm" style={{ outline: '2px solid #B08D57' }} />clause sélectionnée</span>
        </div>
      </div>

      <ListeClauses clauses={clauses} actives={actives} basculer={basculer} tri={tri} setTri={setTri} selection={selection} onChoisir={choisir} />
    </div>
  )
}
