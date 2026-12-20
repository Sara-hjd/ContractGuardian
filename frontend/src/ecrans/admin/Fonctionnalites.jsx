// Section « Fonctionnalités et métriques » (D-037) : pour chaque fonctionnalité F1 à F7, la ligne du référentiel
// d'évaluation de l'encadrant, les métriques choisies et pourquoi, les résultats (baseline face au modèle retenu,
// validation face au test), les essais d'entraînement, la conformité au référentiel, la lecture et les limites.
// Tout est LU dans les résultats enregistrés (API /admin/fonctionnalites) ; rien n'est recalculé sur le test.
import { useState } from 'react'
import {
  ArrowDown, ArrowUp, BookOpen, Check, CircleSlash, Clock, FlaskConical, Hourglass, Layers, ListChecks, Lock,
  Repeat, Ruler, ScrollText, Target, Trophy, TriangleAlert, X,
} from 'lucide-react'
import { BadgeExperimental, Carte, TitreSection } from '../../components/ui'
import { nombre, STATUTS } from './palette'
import { ResultatsFonctionnalite } from './ResultatsFonctionnalites'

const ICONES_STATUT = { mesuree: Check, apres_coup: Clock, remplacee: Repeat, non_pertinente: CircleSlash, non_mesuree: X, a_faire: Hourglass }
const TABLEAUX = { A: 'Machine Learning', B: 'NLP, LLM, RAG', C: 'Application' }

export function BadgeStatut({ statut, libelles }) {
  const Icone = ICONES_STATUT[statut]
  return (
    <span className={`etiquette whitespace-nowrap border ${STATUTS[statut].classe}`}>
      <Icone size={11} aria-hidden /> {libelles[statut]}
    </span>
  )
}

function Sens({ sens }) {
  if (!sens) return null
  const Icone = sens === 'haut' ? ArrowUp : ArrowDown
  return (
    <span className="inline-flex items-center gap-0.5 text-[11px] text-encre-pale" title={sens === 'haut' ? 'Plus haut = mieux' : 'Plus bas = mieux'}>
      <Icone size={11} aria-hidden />{sens === 'haut' ? 'plus haut = mieux' : 'plus bas = mieux'}
    </span>
  )
}

const valeur = (v) => (typeof v === 'number' ? nombre(v) : v ?? '—')

export default function Fonctionnalites({ donnees }) {
  const [page, setPage] = useState('ensemble')
  if (!donnees.disponible) return <Carte className="p-6 text-[13px] text-encre-doux">{donnees.message}</Carte>
  const fiche = donnees.fiches.find((f) => f.cle === page)
  const pages = [{ cle: 'ensemble', titre: 'Vue d’ensemble' }, ...donnees.fiches.map((f) => ({ cle: f.cle, titre: `${f.cle} · ${f.nom}` }))]
  return (
    <div className="space-y-5">
      <div className="space-y-1.5 rounded border border-nuit/15 bg-nuit-50 px-4 py-3 text-[12.5px] text-nuit">
        <p className="flex flex-wrap items-center gap-2"><Lock size={15} className="text-or-600" aria-hidden />
          <b className="font-semibold">{donnees.mention_test}</b>
          <span className="text-encre-doux">Modèles {donnees.gel} · signature : {donnees.signature_test}</span></p>
        <p className="flex flex-wrap items-center gap-2"><Ruler size={15} className="text-or-600" aria-hidden />
          <span><b className="font-semibold">Règle D-037 :</b> {donnees.regle}</span></p>
        <p className="flex flex-wrap items-center gap-2 text-encre-doux"><BookOpen size={15} className="text-or-600" aria-hidden />Référence : {donnees.referentiel}</p>
      </div>

      <nav className="flex flex-wrap gap-1.5" role="tablist" aria-label="Fonctionnalités">
        {pages.map((p) => (
          <button key={p.cle} type="button" role="tab" aria-selected={page === p.cle} onClick={() => setPage(p.cle)}
            className={`rounded-full border px-3 py-1 text-[12.5px] transition-colors ${page === p.cle ? 'border-nuit bg-nuit font-semibold text-parchemin' : 'border-trait bg-white text-encre-doux hover:border-nuit/40 hover:text-nuit'}`}>
            {p.titre}
          </button>
        ))}
      </nav>

      <div role="tabpanel" aria-label={pages.find((p) => p.cle === page).titre}>
        {page === 'ensemble' ? <VueEnsemble donnees={donnees} ouvrir={setPage} /> : <PageFonctionnalite fiche={fiche} donnees={donnees} />}
      </div>
    </div>
  )
}

function VueEnsemble({ donnees, ouvrir }) {
  const lib = donnees.statuts
  return (
    <div className="space-y-5">
      <Carte className="p-5">
        <TitreSection icone={BookOpen}>Comment lire cette section</TitreSection>
        <ol className="grid gap-3 text-[13px] text-encre md:grid-cols-3">
          {[
            ['1. Le type de tâche', 'Une métrique dépend de la tâche, pas du modèle. Chaque fonctionnalité est d’abord rattachée à une ligne du référentiel (A : Machine Learning, B : NLP et RAG, C : application).'],
            ['2. Les métriques de cette ligne', 'Pour chaque métrique proposée par le référentiel : mesurée, remplacée par une meilleure, non pertinente (avec la raison), non mesurée ou à faire. Rien n’est caché.'],
            ['3. Les résultats', 'Baseline face au modèle retenu, validation face au test (évalué une seule fois). Les essais d’entraînement sont montrés à part : ils sont mesurés sur la validation, jamais sur le test.'],
          ].map(([t, d]) => (
            <li key={t} className="rounded border border-trait bg-parchemin/50 p-3"><p className="font-semibold text-nuit">{t}</p><p className="mt-1 text-encre-doux">{d}</p></li>
          ))}
        </ol>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-[12px] text-encre-doux">
          <span>Statuts :</span>{Object.keys(lib).map((s) => <BadgeStatut key={s} statut={s} libelles={lib} />)}
        </div>
      </Carte>

      <Carte className="overflow-x-auto p-5">
        <TitreSection icone={Target}>Chaque fonctionnalité face au référentiel</TitreSection>
        <table className="w-full min-w-[900px] text-left text-[12.5px]">
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale">
            <tr><th className="py-2 pr-3 font-medium">Fonctionnalité</th><th className="py-2 pr-3 font-medium">Ligne du référentiel</th>
              <th className="py-2 pr-3 font-medium">Métrique principale</th><th className="py-2 pr-3 font-medium">Baseline (test)</th>
              <th className="py-2 pr-3 font-medium">Retenu : validation (ou mesure)</th><th className="py-2 pr-3 font-medium">Retenu : test</th></tr>
          </thead>
          <tbody>
            {donnees.vue_ensemble.map((l, i) => {
              const f = donnees.fiches.find((x) => x.cle === l.cle)
              const premiere = i === 0 || donnees.vue_ensemble[i - 1].cle !== l.cle
              return (
                <tr key={`${l.cle}-${l.mesure}`} className={premiere ? 'border-t border-trait' : ''}>
                  <td className="py-2 pr-3 align-top">{premiere && (
                    <button type="button" onClick={() => ouvrir(l.cle)} className="text-left font-semibold text-nuit hover:text-or-600">
                      {f.cle} · {f.nom}{f.experimental && <span className="ml-1 align-middle"><BadgeExperimental /></span>}
                    </button>)}</td>
                  <td className="py-2 pr-3 align-top text-encre-doux">{premiere && f.referentiel.map((r) => `${r.tableau} · ${r.ligne}`).join(' ; ')}</td>
                  <td className="py-2 pr-3 align-top">{l.mesure}</td>
                  <td className="py-2 pr-3 align-top tabular-nums text-encre-doux">{l.baselines.length ? l.baselines.map((b) => `${b.nom} ${valeur(b.valeur)}`).join(' · ') : '—'}</td>
                  <td className="py-2 pr-3 align-top tabular-nums">{valeur(l.validation)}</td>
                  <td className="py-2 pr-3 align-top font-semibold tabular-nums text-nuit">{valeur(l.test)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <p className="mt-2 text-[11.5px] text-encre-pale">Cliquez sur une fonctionnalité pour ouvrir sa page. « — » : pas de jeu de test pour cette mesure (F1, F3, F6, F7 ne sont pas des modèles évalués sur un test).</p>
      </Carte>

      <Carte className="overflow-x-auto p-5">
        <TitreSection icone={ListChecks}>Bilan des métriques et analyses du référentiel</TitreSection>
        <table className="w-full min-w-[720px] text-left text-[12.5px]">
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale">
            <tr><th className="py-2 pr-3 font-medium">Fonctionnalité</th>{Object.keys(lib).map((s) => <th key={s} className="py-2 pr-3 font-medium">{lib[s]}</th>)}</tr>
          </thead>
          <tbody className="tabular-nums">
            {donnees.fiches.map((f) => (
              <tr key={f.cle} className="border-t border-trait">
                <td className="py-1.5 pr-3"><button type="button" onClick={() => ouvrir(f.cle)} className="font-medium text-nuit hover:text-or-600">{f.cle} · {f.nom}</button></td>
                {Object.keys(lib).map((s) => <td key={s} className={`py-1.5 pr-3 ${f.compte_statuts[s] ? 'text-encre' : 'text-encre-pale'}`}>{f.compte_statuts[s] || '·'}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-2 text-[11.5px] text-encre-pale">Nombre de métriques et d’éléments d’analyse du référentiel par statut. « À faire » : annotations humaines de Sara et d’Ilyas (F3, F5).</p>
      </Carte>
    </div>
  )
}

function PageFonctionnalite({ fiche, donnees }) {
  const lib = donnees.statuts
  return (
    <div className="space-y-5">
      <Carte className="p-5">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-[20px] font-semibold">{fiche.cle} · {fiche.nom}</h2>
          <span className="etiquette bg-nuit text-parchemin">{fiche.etat}</span>
          {fiche.experimental && <BadgeExperimental />}
        </div>
        <p className="mt-2 max-w-4xl text-[13.5px] text-encre">{fiche.role}</p>
        <p className="mt-2 max-w-4xl rounded border-l-2 border-or bg-parchemin/60 px-3 py-2 text-[12.5px] text-encre-doux"><b className="font-semibold text-nuit">Exemple : </b>{fiche.exemple}</p>
        {fiche.avertissement && (
          <p role="note" className="mt-3 flex items-start gap-2 rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[13px] font-medium text-resiliation">
            <TriangleAlert size={16} className="mt-0.5 shrink-0" aria-hidden />{fiche.avertissement}</p>
        )}
      </Carte>

      <Carte className="p-5">
        <TitreSection icone={Layers}>1. Place dans le référentiel de l’encadrant</TitreSection>
        <div className="flex flex-wrap gap-2">
          {fiche.referentiel.map((r) => (
            <span key={r.ligne} className="etiquette border border-nuit/20 bg-nuit-50 text-[12px] text-nuit">
              <b>{r.tableau}</b> · {TABLEAUX[r.tableau]} · {r.ligne}</span>
          ))}
        </div>
        <p className="mt-3 max-w-4xl text-[13px] text-encre"><b className="font-semibold text-nuit">Pourquoi cette ligne (l’analogie) : </b>{fiche.analogie}</p>
        <p className="mt-2 text-[12.5px] text-encre-doux"><b className="font-semibold text-nuit">Unité d’évaluation : </b>{fiche.unite}</p>
      </Carte>

      <Carte className="p-5">
        <TitreSection icone={Ruler}>2. Métriques : lesquelles, et pourquoi</TitreSection>
        <ul className="divide-y divide-trait">
          {fiche.metriques.map((m) => (
            <li key={m.nom} className="grid gap-2 py-3 md:grid-cols-[minmax(220px,1fr)_2fr_1.3fr]">
              <div>
                <p className="font-semibold text-nuit">{m.nom}</p>
                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <BadgeStatut statut={m.statut} libelles={lib} />
                  {m.principale && <span className="etiquette bg-nuit text-parchemin">métrique principale</span>}
                </div>
                <div className="mt-1"><Sens sens={m.sens} /></div>
              </div>
              <div className="text-[12.5px]">
                <p className="text-encre">{m.definition}</p>
                <p className="mt-1 text-encre-doux"><b className="font-semibold text-nuit">Pourquoi : </b>{m.pourquoi}</p>
              </div>
              <p className="text-[12px] text-encre-doux">{m.limite ? <><b className="font-semibold text-nuit">Limite : </b>{m.limite}</> : null}</p>
            </li>
          ))}
        </ul>
      </Carte>

      <section aria-label="Résultats" className="space-y-5">
        <h3 className="flex items-center gap-2 text-[16px] font-semibold"><FlaskConical size={16} className="text-or" aria-hidden />3. Résultats{['F2', 'F4', 'F5'].includes(fiche.cle) ? ' : baseline face au modèle retenu, validation face au test' : ' mesurés (pas de jeu de test : ce n’est pas un modèle évalué)'}</h3>
        <ResultatsFonctionnalite fiche={fiche} donnees={donnees} />
      </section>

      <Carte className="p-5">
        <TitreSection icone={Trophy}>4. Essais d’entraînement et meilleur résultat</TitreSection>
        <p role="note" className="mb-3 flex items-start gap-2 rounded border border-or/50 bg-or-100 px-3 py-2 text-[12.5px] font-medium text-or-600">
          <FlaskConical size={15} className="mt-0.5 shrink-0" aria-hidden />{fiche.essais.mention}</p>
        {fiche.essais.lignes.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-[12.5px]">
              <thead className="text-[11px] uppercase tracking-wide text-encre-pale">
                <tr><th className="py-2 pr-3 font-medium">Jeu</th><th className="py-2 pr-3 font-medium">Essai</th><th className="py-2 pr-3 font-medium">Mesures</th><th className="py-2 pr-3 font-medium">Ce qu’on en retient</th></tr>
              </thead>
              <tbody>
                {fiche.essais.lignes.map((e) => (
                  <tr key={e.nom} className={`border-t border-trait ${e.retenu ? 'bg-nuit-50/60' : ''}`}>
                    <td className="whitespace-nowrap py-2 pr-3 align-top text-encre-doux">{e.jeu}</td>
                    <td className="py-2 pr-3 align-top"><span className={e.retenu ? 'font-semibold text-nuit' : ''}>{e.nom}</span>
                      {e.retenu && <span className="etiquette ml-1.5 bg-nuit text-parchemin">retenu</span>}</td>
                    <td className="py-2 pr-3 align-top tabular-nums">{Object.entries(e.valeurs).map(([k, v]) => <div key={k}><span className="text-encre-doux">{k} </span><b className="font-semibold">{nombre(v)}</b></div>)}</td>
                    <td className="py-2 pr-3 align-top text-encre-doux">{e.commentaire}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="mt-3 text-[13px] text-encre">{fiche.essais.lecture}</p>
        <p className="mt-3 flex items-start gap-2 rounded border border-nuit/20 bg-nuit-50 px-3 py-2 text-[13px] text-nuit">
          <Trophy size={15} className="mt-0.5 shrink-0 text-or-600" aria-hidden /><span><b className="font-semibold">{fiche.essais.lignes.length ? 'Configuration retenue (meilleur résultat sur la validation) : ' : 'Choix retenu : '}</b>{fiche.meilleur}</span></p>
      </Carte>

      <Carte className="p-5">
        <TitreSection icone={ListChecks}>5. Éléments d’analyse attendus par le référentiel</TitreSection>
        <ul className="divide-y divide-trait">
          {fiche.analyses.map((a) => (
            <li key={a.attendu} className="grid gap-2 py-2.5 md:grid-cols-[minmax(220px,1fr)_auto_2.4fr] md:items-start">
              <p className="font-medium text-nuit">{a.attendu}</p>
              <BadgeStatut statut={a.statut} libelles={lib} />
              <p className="text-[12.5px] text-encre-doux">{a.commentaire}</p>
            </li>
          ))}
        </ul>
      </Carte>

      <div className="grid gap-5 lg:grid-cols-2">
        <Carte className="p-5">
          <TitreSection icone={ScrollText}>Ce qu’il faut retenir</TitreSection>
          <ul className="list-disc space-y-1.5 pl-5 text-[13px] text-encre">{fiche.lecture.map((l) => <li key={l}>{l}</li>)}</ul>
        </Carte>
        <Carte className="p-5">
          <TitreSection icone={TriangleAlert}>Limites</TitreSection>
          <ul className="list-disc space-y-1.5 pl-5 text-[13px] text-encre">{fiche.limites.map((l) => <li key={l}>{l}</li>)}</ul>
        </Carte>
      </div>
    </div>
  )
}
