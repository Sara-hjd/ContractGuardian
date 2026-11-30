// Interface de ContractGuardian (F6) : importer un contrat, lire ses clauses, poser des questions.
// Chaque résultat affiche le passage cité avec sa page et ses positions (traçabilité, règle 1).
// Séance 4 (aucun modèle modifié, D-031) : PDF surligné par famille, revue « à vérifier », traces (F7),
// export JSON et PDF, limites affichées.
import { useCallback, useEffect, useState } from 'react'
import './App.css'

const API = '/api'

async function appeler(chemin, options = {}) {
  const reponse = await fetch(API + chemin, options)
  const donnees = await reponse.json().catch(() => ({}))
  if (!reponse.ok) throw new Error(donnees.detail || `Erreur ${reponse.status}`)
  return donnees
}

function Citation({ page, debut, fin, texte, onVoir }) {
  return (
    <blockquote className="citation">
      <div className="provenance">Page {page} · positions {debut}–{fin}
        {onVoir && <button className="lien" onClick={onVoir}>voir dans le PDF</button>}</div>
      {texte}
    </blockquote>
  )
}

const STATUTS = [['a_verifier', 'À vérifier'], ['verifie', 'Vérifié'], ['rejete', 'Rejeté']]

// Revue humaine (F6) : le statut est enregistré en base et conservé (table revues).
function Revue({ contratId, cible, cle, revues, onChange }) {
  const actuel = revues?.[`${cible}:${cle}`]?.statut
  async function choisir(statut) {
    await appeler(`/contrats/${contratId}/revues`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ cible, cle: String(cle), statut }),
    })
    onChange()
  }
  return (
    <span className="revue">
      {STATUTS.map(([s, nom]) => (
        <button key={s} className={actuel === s ? `actif ${s}` : ''} onClick={() => choisir(s)}>{nom}</button>
      ))}
    </span>
  )
}

function useRevues(contratId) {
  const [revues, setRevues] = useState({})
  const recharger = useCallback(() => appeler(`/contrats/${contratId}/revues`).then((d) => setRevues(d.revues)).catch(() => {}), [contratId])
  useEffect(() => { recharger() }, [recharger])
  return [revues, recharger]
}

// Trace (F7) : versions des modèles, paramètres, passages récupérés, durée.
function Trace({ id }) {
  const [trace, setTrace] = useState(null)
  if (!id) return null
  return (
    <div className="trace">
      <button className="lien" onClick={() => (trace ? setTrace(null) : appeler(`/executions/${id}`).then(setTrace))}>
        {trace ? 'masquer la trace' : `trace n° ${id} (modèles, paramètres, passages)`}
      </button>
      {trace && <pre>{JSON.stringify({ type: trace.type, cree_le: trace.cree_le, duree_s: trace.duree_s,
        versions: trace.versions, passages: trace.passages }, null, 2)}</pre>}
    </div>
  )
}

const rgb = (c) => (c ? `rgb(${c.map((x) => Math.round(x * 255)).join(',')})` : '#999')

// F6 : navigation page par page dans le PDF, clauses surlignées par famille (rendu par l'API).
function Document({ contratId, nbPages, cible, couleurs }) {
  const [page, setPage] = useState(cible?.page || 1)
  const [familles, setFamilles] = useState(Object.keys(couleurs || {}))
  const [erreur, setErreur] = useState(false)
  useEffect(() => { if (cible?.page) setPage(cible.page) }, [cible])
  useEffect(() => { setErreur(false) }, [page, familles])
  const basculer = (f) => setFamilles(familles.includes(f) ? familles.filter((x) => x !== f) : [...familles, f])
  const url = `${API}/contrats/${contratId}/pages/${page}/image?familles=${encodeURIComponent(familles.join(','))}` +
    (cible?.segment ? `&segment=${cible.segment}` : '')
  return (
    <div>
      <div className="outils">
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>◀</button>
        <span>Page {page} / {nbPages}</span>
        <button disabled={page >= nbPages} onClick={() => setPage(page + 1)}>▶</button>
        {Object.entries(couleurs || {}).map(([f, c]) => (
          <label key={f} className="legende"><input type="checkbox" checked={familles.includes(f)} onChange={() => basculer(f)} />
            <span className="pastille" style={{ background: rgb(c) }} /> {f}</label>
        ))}
        {cible?.segment && <span className="legende"><span className="pastille cite" /> passage cité</span>}
      </div>
      {erreur ? <p className="erreur">PDF d’origine indisponible pour ce contrat (importé avant la séance 4 : le réimporter).</p>
        : <img className="page-pdf" src={url} alt={`Page ${page}`} onError={() => setErreur(true)} />}
    </div>
  )
}

// D-023 : un extrait d'un document explicatif (PAS le contrat), toujours avec son attribution.
function Explication({ e }) {
  const ou = e.page ? `page ${e.page}` : (e.section ? `section « ${e.section} »` : 'introduction')
  return (
    <blockquote className="citation explicatif">
      <div className="provenance">Document explicatif (ne fait pas partie du contrat) · {e.source} · {ou}</div>
      {e.extrait}
      <div className="attribution">Source : {e.attribution}</div>
    </blockquote>
  )
}

function Clauses({ contratId, onVoir }) {
  const [clauses, setClauses] = useState(null)
  const [revues, rechargerRevues] = useRevues(contratId)
  useEffect(() => { appeler(`/contrats/${contratId}/clauses`).then((d) => setClauses(d.clauses)) }, [contratId])
  if (!clauses) return <p>Chargement…</p>
  if (clauses.length === 0) return <p>Aucune clause détectée.</p>
  const familles = [...new Set(clauses.map((c) => c.famille))]
  return familles.map((f) => (
    <section key={f}>
      <h3>{f} ({clauses.filter((c) => c.famille === f).length})</h3>
      {clauses.filter((c) => c.famille === f).map((c) => (
        <div key={c.segment_id + f}>
          <small>score {c.score}{c.certitude != null && <> · certitude estimée {Math.round(c.certitude * 100)} %</>}
            {' '}· modèle {c.modele}{c.section && <> · section « {c.section} »</>}
            {c.statut_extraction && c.statut_extraction !== 'texte' && <> · page : {c.statut_extraction}</>}</small>
          <Revue contratId={contratId} cible="clause" cle={c.resultat_id} revues={revues} onChange={rechargerRevues} />
          <Citation page={c.page} debut={c.debut} fin={c.fin} texte={c.citation} onVoir={() => onVoir(c.page, c.segment_id)} />
        </div>
      ))}
    </section>
  ))
}

function Questions({ contratId, onVoir }) {
  const [revues, rechargerRevues] = useRevues(contratId)
  const [question, setQuestion] = useState('')
  const [mode, setMode] = useState('extractif')  // D-022 : extractif par défaut
  const [reponse, setReponse] = useState(null)
  const [attente, setAttente] = useState(false)
  async function envoyer(e) {
    e.preventDefault()
    setAttente(true); setReponse(null)
    try {
      // D-027 : « Expliquer un terme » interroge le corpus explicatif seul (route /explications).
      const route = mode === 'explication' ? '/explications' : `/contrats/${contratId}/questions`
      setReponse(await appeler(route, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(mode === 'explication' ? { question } : { question, mode }),
      }))
    } catch (err) { setReponse({ erreur: err.message }) }
    setAttente(false)
  }
  return (
    <div>
      <form onSubmit={envoyer} className="question">
        <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Question en anglais, par ex. What is the notice period to terminate?" />
        <select value={mode} onChange={(e) => setMode(e.target.value)}>
          <option value="extractif">Extractif (segment cité, immédiat)</option>
          <option value="rag">Question sur le contrat : LLM local + citations vérifiées (≈ 5 s, à vérifier)</option>
          <option value="explication">Expliquer un terme (documents explicatifs, information générale)</option>
        </select>
        <button disabled={attente || question.length < 3}>{attente ? 'Recherche…' : 'Demander'}</button>
      </form>
      {reponse?.erreur && <p className="erreur">{reponse.erreur}</p>}
      {reponse && !reponse.erreur && (reponse.abstention
        ? <p className="abstention">{reponse.mention ? 'Pas d’explication fiable dans les documents explicatifs' : 'Pas de réponse fiable dans ce contrat'} ({reponse.raison}).</p>
        : <div>
            {reponse.a_verifier && <p className="experimental">Réponse générée par un LLM local : à vérifier dans le texte cité.</p>}
            {reponse.mention && <p className="experimental">{reponse.mention}</p>}
            {reponse.reponse && <p><strong>Réponse :</strong> {reponse.reponse}</p>}
            {(reponse.citations || []).map((c, i) => <Citation key={i} page={c.page} debut={c.debut} fin={c.fin} texte={c.extrait}
              onVoir={() => onVoir(c.page, c.segment_id)} />)}
            {(reponse.explications || []).map((e, i) => <Explication key={`e${i}`} e={e} />)}
            {reponse.trace_id && mode !== 'explication' && <Revue contratId={contratId} cible="reponse" cle={reponse.trace_id} revues={revues} onChange={rechargerRevues} />}
          </div>)}
      {reponse && !reponse.erreur && <Trace id={reponse.trace_id} />}
    </div>
  )
}

function Alertes({ contratId, onVoir }) {
  const [revues, rechargerRevues] = useRevues(contratId)
  const [donnees, setDonnees] = useState(null)
  useEffect(() => { appeler(`/contrats/${contratId}/alertes`).then(setDonnees).catch((e) => setDonnees({ erreur: e.message })) }, [contratId])
  if (!donnees) return <p>Analyse des paires de clauses…</p>
  if (donnees.erreur) return <p className="erreur">{donnees.erreur}</p>
  return (
    <div>
      <p className="experimental">Expérimental : {donnees.note}</p>
      {donnees.alertes.length === 0 && <p>Aucun point à vérifier signalé.</p>}
      {donnees.alertes.map((a, i) => (
        <section key={i} className="alerte">
          <h4>Point à vérifier ({a.raisons.join(', ')})</h4>
          <Revue contratId={contratId} cible="alerte" cle={a.cle} revues={revues} onChange={rechargerRevues} />
          <Citation page={a.clause_a.page} debut={a.clause_a.debut} fin={a.clause_a.fin} texte={a.clause_a.citation}
            onVoir={() => onVoir(a.clause_a.page, a.clause_a.segment_id)} />
          <Citation page={a.clause_b.page} debut={a.clause_b.debut} fin={a.clause_b.fin} texte={a.clause_b.citation}
            onVoir={() => onVoir(a.clause_b.page, a.clause_b.segment_id)} />
        </section>
      ))}
    </div>
  )
}

function Nli({ contratId }) {
  const [hypothese, setHypothese] = useState('')
  const [resultat, setResultat] = useState(null)
  async function envoyer(e) {
    e.preventDefault()
    setResultat(await appeler(`/contrats/${contratId}/nli`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ hypothese }),
    }).catch((err) => ({ erreur: err.message })))
  }
  return (
    <div>
      <form onSubmit={envoyer} className="question">
        <input value={hypothese} onChange={(e) => setHypothese(e.target.value)} placeholder="Hypothèse, par ex. Receiving Party shall not reverse engineer any objects." />
        <button disabled={hypothese.length < 3}>Vérifier</button>
      </form>
      {resultat?.erreur && <p className="erreur">{resultat.erreur}</p>}
      {resultat && !resultat.erreur && (
        <div>
          <p><strong>{resultat.etiquette}</strong> (score {resultat.score}
            {resultat.certitude != null && <>, certitude estimée {Math.round(resultat.certitude * 100)} %</>}) — <small>{resultat.note}</small></p>
          {resultat.evidences.map((e) => <Citation key={e.segment_id} page={e.page} debut={e.debut} fin={e.fin} texte={e.citation} />)}
          <Trace id={resultat.trace_id} />
        </div>
      )}
    </div>
  )
}

// Comparaison V1 / V2 (CDC 360, préparée par précaution) : le contrat choisi est la version 2.
function Comparer({ contratId, contrats, onVoir }) {
  const autres = contrats.filter((c) => c.id !== contratId)
  const [v1, setV1] = useState(autres[0]?.id || '')
  const [resultat, setResultat] = useState(null)
  const [famille, setFamille] = useState('')
  async function lancer() {
    setResultat({ attente: true })
    setResultat(await appeler(`/comparaisons?v1=${v1}&v2=${contratId}`).catch((e) => ({ erreur: e.message })))
  }
  if (autres.length === 0) return <p>Importez une autre version du contrat pour la comparer.</p>
  const liste = (resultat?.changements || []).filter((c) => !famille || c.familles.includes(famille))
  return (
    <div>
      <div className="outils">
        Version 1 : <select value={v1} onChange={(e) => setV1(e.target.value)}>
          {autres.map((c) => <option key={c.id} value={c.id}>{c.titre}</option>)}</select>
        → version 2 : <strong>{contrats.find((c) => c.id === contratId)?.titre}</strong>
        <button onClick={lancer}>Comparer</button>
      </div>
      {resultat?.attente && <p>Comparaison…</p>}
      {resultat?.erreur && <p className="erreur">{resultat.erreur}</p>}
      {resultat?.changements && (
        <>
          <p className="experimental">{resultat.note}</p>
          <table className="resume"><thead><tr><th>Famille</th><th>Ajoutés</th><th>Supprimés</th><th>Modifiés</th></tr></thead>
            <tbody>{Object.entries(resultat.resume).map(([f, n]) => (
              <tr key={f} className={famille === f ? 'choisi' : ''} onClick={() => setFamille(famille === f ? '' : f)}>
                <td>{f}</td><td>{n['ajouté']}</td><td>{n['supprimé']}</td><td>{n['modifié']}</td></tr>))}</tbody></table>
          {liste.map((c, i) => (
            <section key={i} className="alerte">
              <h4>{c.type}{c.familles.length ? ` · ${c.familles.join(', ')}` : ''}{c.similarite != null ? ` · similarité ${c.similarite}` : ''}</h4>
              {c.type === 'modifié' && <small>Retiré : {c.mots_retires.join(' ') || '—'} · Ajouté : {c.mots_ajoutes.join(' ') || '—'}</small>}
              {c.v1 && <><div className="provenance">Version 1</div><Citation page={c.v1.page} debut={c.v1.debut} fin={c.v1.fin} texte={c.v1.citation} /></>}
              {c.v2 && <><div className="provenance">Version 2</div><Citation page={c.v2.page} debut={c.v2.debut} fin={c.v2.fin} texte={c.v2.citation}
                onVoir={() => onVoir(c.v2.page, c.v2.segment_id)} /></>}
            </section>))}
          <Trace id={resultat.trace_id} />
        </>)}
    </div>
  )
}

// F7 : historique des questions, hypothèses et alertes du contrat, chacune avec sa trace.
function Historique({ contratId }) {
  const [executions, setExecutions] = useState(null)
  useEffect(() => { appeler(`/contrats/${contratId}/executions`).then((d) => setExecutions(d.executions)) }, [contratId])
  if (!executions) return <p>Chargement…</p>
  if (executions.length === 0) return <p>Aucune question posée pour ce contrat.</p>
  return executions.map((e) => (
    <section key={e.id} className="execution">
      <strong>{e.entree.question || e.entree.hypothese || `alertes (${e.entree.paires_evaluees} paires)`}</strong>
      <small> · {e.type} · {e.cree_le.slice(0, 19).replace('T', ' ')} · {e.duree_s} s</small>
      <div>{e.resultat.abstention ? 'abstention' : (e.resultat.reponse || e.resultat.etiquette || (e.resultat.alertes ? `${e.resultat.alertes.length} alerte(s)` : 'passage cité'))}</div>
      <Trace id={e.id} />
    </section>
  ))
}

export default function App() {
  const [contrats, setContrats] = useState([])
  const [choisi, setChoisi] = useState(null)
  const [onglet, setOnglet] = useState('clauses')
  const [message, setMessage] = useState('')
  const [avertissement, setAvertissement] = useState('')
  const [sante, setSante] = useState(null)
  const [cible, setCible] = useState(null)
  useEffect(() => { appeler('/sante').then(setSante).catch(() => {}) }, [])
  const contrat = contrats.find((c) => c.id === choisi)
  const voir = (page, segment) => { setCible({ page, segment, n: Date.now() }); setOnglet('document') }

  const recharger = () => appeler('/contrats').then((d) => { setContrats(d.contrats); setAvertissement(d.avertissement) })
    .catch((e) => setMessage(`API indisponible : ${e.message}`))
  useEffect(() => { recharger() }, [])

  async function importer(e) {
    const fichier = e.target.files[0]
    if (!fichier) return
    setMessage(`Import de ${fichier.name}… (extraction, segments, clauses)`)
    const formulaire = new FormData()
    formulaire.append('fichier', fichier)
    try {
      const r = await appeler('/contrats', { method: 'POST', body: formulaire })
      setMessage(`${r.titre} : ${r.nb_pages} pages, ${r.segments} segments, ${r.clauses_detectees} clauses détectées` +
        (r.pages_sans_texte.length ? ` ; pages sans texte (scan ?) : ${r.pages_sans_texte.join(', ')}` : ''))
      await recharger(); setChoisi(r.id)
    } catch (err) { setMessage(`Échec de l'import : ${err.message}`) }
  }

  return (
    <div className="page">
      <header>
        <h1>ContractGuardian</h1>
        <p className="avertissement">{avertissement || 'Aide à la lecture : pas un avis juridique.'}</p>
        {sante?.limites && (
          <details className="limites"><summary>Périmètre et limites de l’outil</summary>
            <ul>{sante.limites.map((l) => <li key={l}>{l}</li>)}</ul>
            <small>Modèles figés : {sante.gel}</small></details>)}
      </header>
      <div className="corps">
        <aside>
          <label className="import">Importer un contrat PDF<input type="file" accept="application/pdf" onChange={importer} /></label>
          {message && <p className="message">{message}</p>}
          <ul>
            {contrats.map((c) => (
              <li key={c.id} className={c.id === choisi ? 'choisi' : ''} onClick={() => { setChoisi(c.id); setCible(null) }}>
                {c.titre} <small>({c.nb_pages} p.)</small>
              </li>
            ))}
          </ul>
        </aside>
        <main>
          {!choisi ? <p>Choisissez ou importez un contrat.</p> : (
            <>
              <nav>
                {[['clauses', 'Clauses'], ['document', 'Document'], ['questions', 'Questions'], ['alertes', 'Alertes (expérimental)'],
                  ['nli', 'Hypothèse (NLI)'], ['comparer', 'Comparer V1/V2'], ['historique', 'Historique']].map(([cle, nom]) => (
                  <button key={cle} className={onglet === cle ? 'actif' : ''} onClick={() => setOnglet(cle)}>{nom}</button>
                ))}
                <span className="export">Exporter : <a href={`${API}/contrats/${choisi}/rapport.pdf`}>PDF</a> · <a href={`${API}/contrats/${choisi}/rapport.json`}>JSON</a></span>
              </nav>
              {onglet === 'clauses' && <Clauses contratId={choisi} onVoir={voir} />}
              {onglet === 'document' && <Document key={choisi} contratId={choisi} nbPages={contrat?.nb_pages || 1} cible={cible} couleurs={sante?.couleurs_familles} />}
              {onglet === 'questions' && <Questions contratId={choisi} onVoir={voir} />}
              {onglet === 'alertes' && <Alertes contratId={choisi} onVoir={voir} />}
              {onglet === 'nli' && <Nli contratId={choisi} />}
              {onglet === 'historique' && <Historique contratId={choisi} />}
              {onglet === 'comparer' && <Comparer key={choisi} contratId={choisi} contrats={contrats} onVoir={voir} />}
            </>
          )}
        </main>
      </div>
    </div>
  )
}
