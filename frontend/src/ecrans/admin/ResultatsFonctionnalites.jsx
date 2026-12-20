// Bloc « Résultats » de chaque fonctionnalité (D-037). Les graphiques de l'ancienne section « Qualité des modèles »
// (D-036) sont tous ici, redistribués : validation / test côte à côte (F2, F4, F5), comparaison des méthodes (F2),
// calibration (F2, F4), courbes d'entraînement MLflow (F2, F4). Chaque graphique garde sa vue en tableau.
import { useState } from 'react'
import { Check, Clock, FileText, Gauge, Grid3x3, Hourglass, Search, ShieldCheck, Timer, TriangleAlert, X } from 'lucide-react'
import { Carte, TitreSection } from '../../components/ui'
import { BarreSegmentee, BarresMethodes, BarresSimples, Courbe, Legende, PointsIntervalles, VueTableau } from './graphiques'
import { ISSUES_RAG, METHODES, nombre, SERIES } from './palette'

const ic = (x) => (x ? `${nombre(x[0])} – ${nombre(x[1])}` : '—')
const LEGENDE_JEUX = [{ nom: 'Validation (IC à 95 %)', couleur: SERIES.validation.couleur }, { nom: 'Test (IC à 95 %)', couleur: SERIES.test.couleur }]

function Tuile({ titre, valeur, detail, icone: Icone }) {
  return (
    <div className="rounded border border-trait bg-white p-3">
      <p className="flex items-center gap-1.5 text-[11.5px] uppercase tracking-wide text-encre-pale">{Icone && <Icone size={12} aria-hidden />}{titre}</p>
      <p className="mt-1 font-titre text-[22px] font-semibold tabular-nums text-nuit">{valeur}</p>
      {detail && <p className="text-[11.5px] text-encre-doux">{detail}</p>}
    </div>
  )
}

function Bascule({ valeur, options, onChange, libelle }) {
  return (
    <div className="inline-flex rounded border border-trait bg-white p-0.5" role="radiogroup" aria-label={libelle}>
      {options.map(([cle, nom]) => (
        <button key={cle} type="button" role="radio" aria-checked={valeur === cle} onClick={() => onChange(cle)}
          className={`rounded px-3 py-1 text-[12.5px] font-medium ${valeur === cle ? 'bg-nuit text-parchemin' : 'text-encre-doux'}`}>{nom}</button>
      ))}
    </div>
  )
}

const JEUX = [['validation', 'Validation'], ['test', 'Test']]

// Validation et test côte à côte (ancienne section « Qualité », filtrée par fonctionnalité).
function ValidationTest({ indicateurs, titre = 'Validation et test, côte à côte' }) {
  if (!indicateurs?.length) return null
  return (
    <Carte className="p-5">
      <TitreSection icone={Gauge} droite={<Legende elements={LEGENDE_JEUX} />}>{titre}</TitreSection>
      <PointsIntervalles lignes={indicateurs.map((i) => ({ ...i, sousTitre: `${i.fonction} · ${i.mesure}` }))}
        libelle="Mesures principales sur la validation et sur le test, avec intervalles de confiance à 95 %" />
      <p className="mt-1 text-[11.5px] text-encre-pale">Échelle de 0 à 1. Moustaches : intervalle de confiance à 95 % (bootstrap par contrat ou par document, 1 000 tirages), quand il a été calculé. Le test a été évalué une seule fois.</p>
      <VueTableau libelle="Validation et test" entetes={['Indicateur', 'Mesure', 'Validation', 'IC 95 %', 'Test', 'IC 95 %']}
        lignes={indicateurs.map((i) => [i.nom, i.mesure, nombre(i.validation), ic(i.validation_ic95), nombre(i.test), ic(i.test_ic95)])} />
    </Carte>
  )
}

function Calibration({ lignes, domaine, graduations }) {
  if (!lignes?.length) return null
  return (
    <Carte className="p-5">
      <TitreSection icone={Gauge} droite={<Legende elements={[SERIES.validation, SERIES.test]} />}>Calibration de la certitude affichée (ECE)</TitreSection>
      <PointsIntervalles domaine={domaine} graduations={graduations} format={(v) => nombre(v, 3)} libelle="Erreur de calibration attendue par modèle"
        lignes={lignes.map((c) => ({ nom: c.modele, sousTitre: `Brier : ${nombre(c.validation.Brier, 4)} → ${nombre(c.test.Brier, 4)}`, validation: c.validation.ECE, test: c.test.ECE }))} />
      <p className="mt-1 text-[11.5px] text-encre-pale">ECE : écart moyen entre la certitude affichée et la fréquence réelle (plus bas = plus honnête). Mesurée, jamais réglée sur le test.</p>
      <VueTableau libelle="Calibration" entetes={['Modèle', 'ECE validation', 'ECE test', 'Brier validation', 'Brier test']}
        lignes={lignes.map((c) => [c.modele, nombre(c.validation.ECE, 4), nombre(c.test.ECE, 4), nombre(c.validation.Brier, 4), nombre(c.test.Brier, 4)])} />
    </Carte>
  )
}

function Courbes({ courbes }) {
  if (!courbes?.length) return null
  return (
    <Carte className="p-5">
      <TitreSection icone={Timer}>Courbes d’entraînement (MLflow, validation)</TitreSection>
      <div className="space-y-4">
        {courbes.map((c) => (
          <div key={c.execution}>
            <p className="mb-1 text-[12.5px] font-semibold text-nuit">{c.modele}{' '}
              <span className={`etiquette ml-1 ${c.retenu ? 'bg-nuit text-parchemin' : 'bg-parchemin-200 text-encre-doux'}`}>{c.retenu ? 'retenu (D-031)' : 'essai non retenu'}</span>
              <span className="ml-2 text-[11px] font-normal text-encre-pale">{c.experience} / {c.execution}</span></p>
            <div className="grid gap-4 sm:grid-cols-2">
              {c.points.perte_entrainement && <Courbe titre="Perte d’entraînement" points={c.points.perte_entrainement} couleur={c.retenu ? '#1E2E52' : '#8A91A0'} />}
              {c.points.macro_f1_val_par_epoque && <Courbe titre="Macro-F1 sur la validation" points={c.points.macro_f1_val_par_epoque} couleur={c.retenu ? '#1E2E52' : '#8A91A0'} />}
            </div>
          </div>
        ))}
      </div>
      <p className="mt-2 text-[11.5px] text-encre-pale">Critère du meilleur checkpoint : l’époque au meilleur macro-F1 de validation. La perte de validation n’a pas été enregistrée.</p>
      <VueTableau libelle="Courbes d'entraînement" entetes={['Modèle', 'Mesure', 'Époque', 'Valeur']}
        lignes={courbes.flatMap((c) => Object.entries(c.points).flatMap(([k, pts]) => pts.map(([e, v]) => [c.modele, k === 'perte_entrainement' ? 'perte' : 'macro-F1 validation', e, nombre(v, 4)])))} />
    </Carte>
  )
}

function Sources({ sources }) {
  if (!sources?.length) return null
  return <p className="mt-2 flex flex-wrap items-center gap-1.5 text-[11.5px] text-encre-pale"><FileText size={12} aria-hidden />Sources : {sources.map((s) => <code key={s} className="text-[11px]">{s}</code>)}</p>
}

// --- F1 -------------------------------------------------------------------------------------------------------
function F1({ r }) {
  return (
    <Carte className="p-5">
      <TitreSection icone={Search}>Mesures de la lecture des PDF</TitreSection>
      <table className="w-full text-left text-[12.5px]">
        <tbody>{r.tableau.map((l) => (
          <tr key={l.mesure} className={`border-t border-trait ${l.retenu ? 'bg-nuit-50/60' : ''}`}>
            <td className="py-2 pr-3">{l.mesure}{l.retenu && <span className="etiquette ml-1.5 bg-nuit text-parchemin">retenu</span>}</td>
            <td className="py-2 pr-3 text-right font-semibold tabular-nums text-nuit">{l.valeur}</td>
          </tr>))}
        </tbody>
      </table>
      <Sources sources={r.sources} />
    </Carte>
  )
}

// --- F2 -------------------------------------------------------------------------------------------------------
const MESURES_F2 = { rappel_annotation: 'Rappel par annotation', precision: 'Précision', f1: 'F1 par segment' }

function F2({ r }) {
  const [mesure, setMesure] = useState('rappel_annotation')
  const [jeu, setJeu] = useState('test')
  return (
    <>
      <ValidationTest indicateurs={r.indicateurs} />
      <Carte className="p-5">
        <TitreSection icone={Gauge}>Comparaison des méthodes : baselines face au modèle retenu (3 familles CUAD)</TitreSection>
        <div className="mb-3 flex flex-wrap items-center gap-3 text-[12.5px]">
          <label className="text-encre-doux">Mesure{' '}
            <select className="champ ml-1 inline-block w-auto py-1" value={mesure} onChange={(e) => setMesure(e.target.value)}>
              {Object.entries(MESURES_F2).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <Bascule valeur={jeu} options={JEUX} onChange={setJeu} libelle="Jeu de données" />
          <span className="ml-auto"><Legende elements={r.methodes_ordre.map((m) => METHODES[m])} forme="rect" /></span>
        </div>
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {[...r.familles, 'macro'].map((f) => (
            <BarresMethodes key={f} titre={f === 'macro' ? 'Moyenne des 3 familles' : f[0].toUpperCase() + f.slice(1)} ordre={r.methodes_ordre}
              valeurs={Object.fromEntries(r.methodes_ordre.map((m) => [m, r.methodes[jeu][m][f][mesure]]))} />
          ))}
        </div>
        <p className="mt-2 text-[11.5px] text-encre-pale">Mêmes segments pour les quatre méthodes. Confidentialité : évaluée à part sur ContractNLI (graphique du haut).</p>
        <VueTableau libelle="Comparaison des méthodes" entetes={['Jeu', 'Méthode', 'Famille', 'Précision', 'Rappel par annotation', 'F1']}
          lignes={['validation', 'test'].flatMap((j) => r.methodes_ordre.flatMap((m) => [...r.familles, 'macro'].map((f) => {
            const v = r.methodes[j][m][f]
            return [SERIES[j].nom, METHODES[m].nom, f, nombre(v.precision), nombre(v.rappel_annotation), nombre(v.f1)]
          })))} />
      </Carte>
      <div className="grid gap-5 xl:grid-cols-[1fr_1.3fr]">
        <div className="space-y-5">
          <Calibration lignes={r.calibration} domaine={[0, 0.02]} graduations={[0, 0.01, 0.02]} />
          <Carte className="p-5">
            <TitreSection icone={Grid3x3}>Matrice de confusion et PR-AUC</TitreSection>
            <p className="flex items-start gap-2 rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[12.5px] text-resiliation">
              <X size={15} className="mt-0.5 shrink-0" aria-hidden />Non disponibles : les scores et prédictions du test n’ont pas été sauvegardés.</p>
            <p className="mt-2 text-[12.5px] text-encre-doux">L’évaluation finale (D-033) n’a enregistré que les agrégats : précision, rappel, F1 et intervalles. La matrice ne se déduit pas de la précision et du rappel (l’effectif des segments positifs n’est pas enregistré), et la PR-AUC demande les scores. Les recalculer imposerait de relancer les modèles sur le test : c’est exclu (D-037). La précision et le rappel par famille, ci-dessus, en donnent la lecture principale.</p>
            <p className="mt-2 text-[12px] text-encre-doux"><b className="font-semibold text-nuit">Seuils figés (D-031) : </b>{Object.entries(r.seuils).map(([k, v]) => `${k.replace('F2 ', '')} ${nombre(v)}`).join(' · ')}</p>
          </Carte>
        </div>
        <Courbes courbes={r.courbes} />
      </div>
    </>
  )
}

// --- F3 -------------------------------------------------------------------------------------------------------
const NOMS_ANNOTATIONS = { 'annotations_Sara-hjd.csv': 'Annotation de Sara', 'annotations_ILyas394.csv': 'Annotation d’Ilyas', 'reference.csv': 'Consensus (référence)' }

function F3({ r }) {
  const part = (n) => `${n} / ${r.paires} (${Math.round((100 * n) / r.paires)} %)`
  return (
    <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
      <Carte className="p-5">
        <TitreSection icone={TriangleAlert}>Fréquence des alertes : règle v1 et référence « toujours alerter »</TitreSection>
        <BarresSimples titre="Paires signalées sur 47" lignes={[
          { nom: 'Règle v1 (figée avant les annotations)', valeur: r.alertes / r.paires, etiquette: part(r.alertes) },
          { nom: 'Référence « toujours alerter »', valeur: r.toujours_alerter / r.paires, etiquette: part(r.toujours_alerter) },
        ]} largeurNoms={260} />
        <p className="mt-2 rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[12.5px] font-medium text-resiliation">
          Ce n’est pas une mesure de qualité : aucune qualité n’est mesurée tant que les annotations de Sara et d’Ilyas ne sont pas faites. On sait seulement que la règle est très peu sélective.</p>
        <div className="mt-3 grid gap-3 sm:grid-cols-4">
          {['Kappa de Cohen', 'Précision', 'Rappel', 'F1'].map((t) => <Tuile key={t} titre={t} valeur="—" detail="à mesurer après annotation" />)}
        </div>
        <p className="mt-3 text-[12.5px] text-encre-doux">Détail de la règle : la formule d’exception (R3) déclenche seule {r.r3_seule} alertes ; la règle NLI (R1) n’en déclenche aucune ({r.r1}) : le NLI de F4 ne se transfère pas aux paires de clauses.</p>
        <VueTableau libelle="Alertes F3" entetes={['Système', 'Paires signalées', 'Paires']} lignes={[['Règle v1', r.alertes, r.paires], ['Toujours alerter', r.toujours_alerter, r.paires]]} />
        <Sources sources={[r.source]} />
      </Carte>
      <Carte className="p-5">
        <TitreSection icone={Hourglass}>Annotations humaines (D-018, D-020)</TitreSection>
        <ul className="space-y-2 text-[13px]">
          {Object.entries(r.annotations.fichiers).map(([f, present]) => (
            <li key={f} className="flex items-center gap-2">
              {present ? <Check size={15} className="text-confidentialite" aria-hidden /> : <Hourglass size={15} className="text-or-600" aria-hidden />}
              <span className="font-medium text-nuit">{NOMS_ANNOTATIONS[f] || f}</span>
              <span className="text-encre-doux">{present ? 'présente' : 'à faire'}</span>
              <code className="ml-auto text-[11px] text-encre-pale">{f}</code>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-[12.5px] text-encre-doux">Dossier : <code className="text-[11.5px]">{r.annotations.dossier}</code>. Grille : potentiellement incompatible (= alerte), compatible, information insuffisante. Annotation indépendante, puis kappa, discussion des désaccords et consensus ; évaluation de la règle v1 et de « toujours alerter » contre le consensus.</p>
      </Carte>
    </div>
  )
}

// --- F4 -------------------------------------------------------------------------------------------------------
function F4({ r }) {
  return (
    <>
      <ValidationTest indicateurs={r.indicateurs} />
      <div className="grid gap-5 xl:grid-cols-2">
        <Carte className="p-5">
          <TitreSection icone={Gauge} droite={<Legende elements={[SERIES.validation, SERIES.test]} />}>Résultats par classe</TitreSection>
          <PointsIntervalles libelle="F1 par classe sur la validation et le test" lignes={r.par_classe.map((c) => ({ nom: c.mesure, sousTitre: `classe majoritaire (dev) : ${nombre(c.baseline_dev)}`, validation: c.validation, test: c.test }))} />
          <p className="mt-1 text-[11.5px] text-encre-pale">Sous chaque mesure : la baseline « classe majoritaire par hypothèse », mesurée sur le dev.</p>
          <VueTableau libelle="Résultats par classe" entetes={['Mesure', 'Baseline (dev)', 'Validation (dev)', 'Test']}
            lignes={r.par_classe.map((c) => [c.mesure, nombre(c.baseline_dev), nombre(c.validation), nombre(c.test)])} />
          <table className="mt-4 w-full text-left text-[12.5px]">
            <caption className="mb-1 text-left text-[12.5px] font-semibold text-nuit">Phrases d’évidence citées (précision des citations)</caption>
            <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1 pr-3 font-medium">Jeu</th><th className="py-1 pr-3 font-medium">Précision</th><th className="py-1 pr-3 font-medium">Rappel</th><th className="py-1 pr-3 font-medium">F1</th></tr></thead>
            <tbody className="tabular-nums">{Object.entries(r.evidences).map(([j, e]) => (
              <tr key={j} className="border-t border-trait"><td className="py-1 pr-3">{SERIES[j].nom}</td><td className="py-1 pr-3">{nombre(e.precision)}</td><td className="py-1 pr-3">{nombre(e.rappel)}</td><td className="py-1 pr-3 font-semibold">{nombre(e.f1)}</td></tr>))}
            </tbody>
          </table>
        </Carte>
        <div className="space-y-5">
          <Calibration lignes={r.calibration} domaine={[0, 0.06]} graduations={[0, 0.02, 0.04, 0.06]} />
          <Courbes courbes={r.courbes} />
        </div>
      </div>
    </>
  )
}

// --- F5 -------------------------------------------------------------------------------------------------------
const MESURES_RECHERCHE = [['rappel@1', 'Rappel@1'], ['rappel@3', 'Rappel@3'], ['rappel@5', 'Rappel@5'], ['rappel@10', 'Rappel@10'], ['MRR', 'MRR']]
const RETENU_RECHERCHE = 'hybride : BM25 + embeddings'
const MESURES_REPONSE = [['exactitude equilibree', 'Exactitude équilibrée'], ['bonnes reponses (avec reponse)', 'Bonnes réponses'],
  ['bonnes abstentions (sans reponse)', 'Bonnes abstentions'], ['reponses fausses / reponses donnees', 'Réponses fausses / données'],
  ['taux de reponse', 'Taux de réponse'], ['exactitude', 'Exactitude simple']]
const s = (v) => (v == null ? '—' : `${nombre(v, 2)} s`)

function F5({ r, mention }) {
  const [k, setK] = useState('rappel@5')
  const [jeu, setJeu] = useState('test')
  const [jeuIssues, setJeuIssues] = useState('test')
  const methodes = Object.keys(r.recherche.test)
  const issues = r.latence[jeuIssues]
  return (
    <>
      <ValidationTest indicateurs={r.indicateurs} />
      <Carte className="p-5">
        <TitreSection icone={Search}>Recherche : 5 méthodes sur les mêmes questions</TitreSection>
        <div className="mb-3 flex flex-wrap items-center gap-3 text-[12.5px]">
          <label className="text-encre-doux">Mesure{' '}
            <select className="champ ml-1 inline-block w-auto py-1" value={k} onChange={(e) => setK(e.target.value)}>
              {MESURES_RECHERCHE.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
            </select>
          </label>
          <Bascule valeur={jeu} options={JEUX} onChange={setJeu} libelle="Jeu de données de la recherche" />
        </div>
        <BarresSimples titre={`${MESURES_RECHERCHE.find(([c]) => c === k)[1]} — ${SERIES[jeu].nom.toLowerCase()}`} largeurNoms={300}
          lignes={methodes.map((m) => ({ nom: m === RETENU_RECHERCHE ? `${m} (retenu)` : m, valeur: r.recherche[jeu][m][k], accent: m === RETENU_RECHERCHE }))} />
        <p className="mt-1 text-[11.5px] text-encre-pale">Rappel@k = part des questions avec au moins un passage annoté dans les k premiers (le Hit@k du référentiel). Le LLM lit 5 passages : le rappel@5 borne ce qu’il peut trouver.</p>
        <VueTableau libelle="Recherche" entetes={['Jeu', 'Méthode', ...MESURES_RECHERCHE.map(([, n]) => n)]}
          lignes={['validation', 'test'].flatMap((j) => methodes.map((m) => [SERIES[j].nom, m, ...MESURES_RECHERCHE.map(([c]) => nombre(r.recherche[j][m][c]))]))} />
      </Carte>

      <Carte className="overflow-x-auto p-5">
        <TitreSection icone={ShieldCheck}>Réponse : extractif (référence) face au RAG vérifié, sur les mêmes 200 questions</TitreSection>
        <table className="w-full min-w-[760px] text-left text-[12.5px]">
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale">
            <tr><th className="py-2 pr-3 font-medium">Mesure</th>{['validation', 'test'].flatMap((j) => ['extractif (seuil 0,71)', 'RAG + vérification NLI 0,85'].map((sys) => (
              <th key={j + sys} className="py-2 pr-3 font-medium">{SERIES[j].nom} · {sys.startsWith('RAG') ? 'RAG vérifié' : 'extractif'}</th>)))}</tr>
          </thead>
          <tbody className="tabular-nums">{MESURES_REPONSE.map(([c, n]) => (
            <tr key={c} className="border-t border-trait"><td className="py-1.5 pr-3">{n}</td>
              {['validation', 'test'].flatMap((j) => ['extractif (seuil 0,71)', 'RAG + vérification NLI 0,85'].map((sys) => (
                <td key={j + sys} className={`py-1.5 pr-3 ${sys.startsWith('RAG') ? 'font-semibold text-nuit' : 'text-encre-doux'}`}>{nombre(r.reponses[j][sys][c])}</td>)))}
            </tr>))}
            <tr className="border-t border-trait"><td className="py-1.5 pr-3">Fidélité automatique (éléments critiques retrouvés)</td>
              <td className="py-1.5 pr-3 text-encre-pale">—</td><td className="py-1.5 pr-3 font-semibold text-nuit">{nombre(r.fidelite.validation)}</td>
              <td className="py-1.5 pr-3 text-encre-pale">—</td><td className="py-1.5 pr-3 font-semibold text-nuit">{nombre(r.fidelite.test)}</td></tr>
          </tbody>
        </table>
        <p className="mt-2 text-[11.5px] text-encre-pale">Questions : {r.reponses.test.questions} par jeu ({r.reponses.validation.avec_reponse} avec réponse en validation, {r.reponses.test.avec_reponse} au test). « Réponses fausses / données » : plus bas = mieux.</p>
      </Carte>

      <div className="grid gap-5 xl:grid-cols-2">
        <Carte className="p-5">
          <TitreSection icone={Clock} droite={<Bascule valeur={jeuIssues} options={JEUX} onChange={setJeuIssues} libelle="Jeu pour les issues et la latence" />}>Issues du RAG et latence</TitreSection>
          <p className="mb-3 flex items-start gap-2 rounded border border-[#3D5FA8]/30 bg-[#3D5FA8]/5 px-3 py-2 text-[12px] text-[#3D5FA8]"><Clock size={14} className="mt-0.5 shrink-0" aria-hidden />{mention}</p>
          {issues && (
            <>
              <BarreSegmentee libelle={`Issues des ${issues.questions} questions (${SERIES[jeuIssues].nom.toLowerCase()})`}
                parts={ISSUES_RAG.map((c) => ({ ...c, valeur: issues.issues[c.nom] || 0 }))} />
              <VueTableau libelle="Issues détaillées" entetes={['Raison enregistrée', 'Questions']} lignes={Object.entries(issues.issues_detail).map(([raison, n]) => [raison, n])} />
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Tuile titre="p50 (médiane)" valeur={s(issues.p50_s)} icone={Timer} />
                <Tuile titre="p95" valeur={s(issues.p95_s)} icone={Timer} />
                <Tuile titre="Moyenne" valeur={s(issues.moyenne_s)} />
                <Tuile titre="Maximum" valeur={s(issues.max_s)} />
              </div>
              <p className="mt-2 text-[11.5px] text-encre-pale">{issues.questions} questions, une à la fois, sur un Mac Apple M4 Pro, LLM local par Ollama ; recherche, génération et vérifications comprises. Coût : 0 €.</p>
            </>
          )}
        </Carte>
        <Carte className="p-5">
          <TitreSection icone={FileText}>Modèle, paramètres et prompt (référentiel : « préciser modèle et prompt »)</TitreSection>
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[12.5px]">
            {[['LLM', `${r.parametres.llm} (Ollama ${r.parametres.llm_identifiant_ollama})`], ['Recherche', r.parametres.recherche], ['Embeddings', r.parametres.embeddings],
              ['BM25', `k1 = ${r.parametres.bm25.k1}, b = ${r.parametres.bm25.b}`], ['Passages lus', r.parametres.passages_contrat],
              ['Vérification NLI', `seuil ${nombre(r.parametres.seuil_nli)}`], ['Extractif', `similarité ≥ ${nombre(r.parametres.seuil_extractif)}`]].map(([t, v]) => (
              <div key={t} className="contents"><dt className="text-encre-doux">{t}</dt><dd className="font-medium text-nuit">{v}</dd></div>))}
          </dl>
          <p className="mt-3 text-[12px] font-semibold text-nuit">Consignes envoyées au LLM (prompt système)</p>
          <pre className="mt-1 max-h-48 overflow-auto whitespace-pre-wrap rounded border border-trait bg-parchemin/60 p-3 text-[11.5px] leading-snug text-encre">{r.prompt}</pre>
        </Carte>
      </div>
    </>
  )
}

// --- F6 -------------------------------------------------------------------------------------------------------
function F6({ r }) {
  return (
    <>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Tuile titre="pytest (API, droits)" valeur={r.tests.pytest} icone={Check} />
        <Tuile titre="Playwright (interface)" valeur={r.tests.playwright} icone={Check} />
        <Tuile titre="Lint" valeur={r.tests.lint} />
        <Tuile titre="Build" valeur={r.tests.build} detail={`dernière exécution complète : ${r.tests.date}`} />
      </div>
      <div className="grid gap-5 xl:grid-cols-[1.5fr_1fr]">
        <Carte className="overflow-x-auto p-5">
          <TitreSection icone={ShieldCheck}>Recette : critère n° 1 sur 3 contrats inédits (D-034)</TitreSection>
          <table className="w-full min-w-[560px] text-left text-[12.5px]">
            <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1.5 pr-3 font-medium">Contrat</th><th className="py-1.5 pr-3 font-medium">Attendu : ≥ 3 familles</th><th className="py-1.5 pr-3 font-medium">Non traçables</th><th className="py-1.5 pr-3 font-medium">Observé</th></tr></thead>
            <tbody>{r.recette.map((l) => (
              <tr key={l.contrat} className="border-t border-trait"><td className="py-1.5 pr-3 font-medium text-nuit">{l.contrat}</td><td className="py-1.5 pr-3">{l.familles}</td>
                <td className="py-1.5 pr-3 tabular-nums">{l.non_tracables}</td><td className="py-1.5 pr-3 text-encre-doux">{l.verdict}</td></tr>))}
            </tbody>
          </table>
          <Sources sources={r.sources} />
        </Carte>
        <Carte className="p-5">
          <TitreSection icone={Timer}>Temps de réponse</TitreSection>
          <table className="w-full text-left text-[12.5px]"><tbody>{r.temps.map((l) => (
            <tr key={l.action} className="border-t border-trait"><td className="py-1.5 pr-3">{l.action}</td><td className="py-1.5 text-right font-semibold tabular-nums text-nuit">{l.valeur}</td></tr>))}
          </tbody></table>
        </Carte>
      </div>
    </>
  )
}

// --- F7 -------------------------------------------------------------------------------------------------------
function F7({ r }) {
  const d = r.direct
  const f = (n) => (n == null ? '—' : n.toLocaleString('fr-FR'))
  return (
    <Carte className="p-5">
      <TitreSection icone={ShieldCheck}>Traçabilité vérifiée</TitreSection>
      {d && (
        <>
          <p className="mb-2 text-[12.5px] font-semibold text-nuit">En direct, à l’ouverture de cette page (contrats importés dans l’application)</p>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Tuile titre="Segments non traçables" valeur={f(d.non_tracables)} detail={`sur ${f(d.segments)} segments de ${f(d.contrats)} contrats`} icone={d.non_tracables === 0 ? Check : TriangleAlert} />
            <Tuile titre="Exécutions avec version du gel" valeur={`${f(d.executions_avec_gel)} / ${f(d.executions)}`} detail="questions, hypothèses, alertes, exports" />
            <Tuile titre="Résultats rattachés à un segment" valeur={f(d.resultats)} detail="100 % par construction (contrainte de la base)" />
            <Tuile titre="Décisions de revue tracées" valeur={f(d.decisions_revue)} detail="qui, quand, ancien et nouveau statut" />
          </div>
        </>
      )}
      <p className="mb-2 mt-4 text-[12.5px] font-semibold text-nuit">Contrôle complet de toute la base (daté)</p>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">
        <Tuile titre="Segments non traçables" valeur={f(r.complet.non_tracables)} detail={`sur ${f(r.complet.segments)} segments, ${f(r.complet.contrats)} contrats`} icone={Check} />
        <Tuile titre="Date du contrôle" valeur={r.complet.date} detail="environ 60 s : trop long pour chaque affichage" />
      </div>
      <p className="mt-2 text-[11.5px] text-encre-pale">Méthode : {r.complet.commande}.</p>
    </Carte>
  )
}

const COMPOSANTS = { F1, F2, F3, F4, F5, F6, F7 }

export function ResultatsFonctionnalite({ fiche, donnees }) {
  const Composant = COMPOSANTS[fiche.cle]
  return <Composant r={fiche.resultats} mention={donnees.mention_apres_coup} />
}
