// Section « Qualité des modèles » (D-036) : résultats ENREGISTRÉS (validation, puis test évalué une seule fois le
// 2026-11-30, D-033), comparaison des méthodes, calibration, courbes d'entraînement (MLflow). Rien n'est recalculé.
import { useState } from 'react'
import { FlaskConical, Lock } from 'lucide-react'
import { Carte, TitreSection } from '../../components/ui'
import { BarresMethodes, Courbe, Legende, PointsIntervalles, VueTableau } from './graphiques'
import { METHODES, nombre, SERIES } from './palette'

const MESURES = { rappel_annotation: 'Rappel par annotation', precision: 'Précision', f1: 'F1 par segment' }
const ic = (x) => (x ? `${nombre(x[0])} – ${nombre(x[1])}` : '—')

export default function Qualite({ donnees }) {
  const [mesure, setMesure] = useState('rappel_annotation')
  const [jeu, setJeu] = useState('test')
  if (!donnees.disponible) return <Carte className="p-6 text-[13px] text-encre-doux">{donnees.message}</Carte>
  const lignes = donnees.indicateurs.map((i) => ({ ...i, sousTitre: `${i.fonction} · ${i.mesure}` }))
  const legendeJeux = [{ nom: 'Validation (IC à 95 %)', couleur: SERIES.validation.couleur }, { nom: 'Test (IC à 95 %)', couleur: SERIES.test.couleur }]
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3 rounded border border-nuit/15 bg-nuit-50 px-4 py-3 text-[12.5px] text-nuit">
        <Lock size={15} className="text-or-600" aria-hidden />
        <b className="font-semibold">{donnees.mention}</b>
        <span className="text-encre-doux">Modèles {donnees.gel} · signature : {donnees.signature_test} · rapport : <code className="text-[11.5px]">{donnees.rapport}</code></span>
      </div>

      <Carte className="p-5">
        <TitreSection icone={FlaskConical} droite={<Legende elements={legendeJeux} />}>Validation et test, côte à côte</TitreSection>
        <PointsIntervalles lignes={lignes} libelle="Mesures principales sur la validation et sur le test, avec intervalles de confiance à 95 %" />
        <p className="mt-1 text-[11.5px] text-encre-pale">Échelle de 0 à 1. Moustaches : intervalle de confiance à 95 % (bootstrap par contrat, 1 000 tirages), quand il a été calculé.</p>
        <VueTableau libelle="Validation et test" entetes={['Indicateur', 'Mesure', 'Validation', 'IC 95 %', 'Test', 'IC 95 %']}
          lignes={donnees.indicateurs.map((i) => [i.nom, i.mesure, nombre(i.validation), ic(i.validation_ic95), nombre(i.test), ic(i.test_ic95)])} />
      </Carte>

      <Carte className="p-5">
        <TitreSection icone={FlaskConical}>Comparaison des méthodes de détection des clauses (F2)</TitreSection>
        <div className="mb-3 flex flex-wrap items-center gap-3 text-[12.5px]">
          <label className="text-encre-doux">Mesure{' '}
            <select className="champ ml-1 inline-block w-auto py-1" value={mesure} onChange={(e) => setMesure(e.target.value)}>
              {Object.entries(MESURES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <div className="inline-flex rounded border border-trait bg-white p-0.5" role="radiogroup" aria-label="Jeu de données">
            {['validation', 'test'].map((j) => (
              <button key={j} type="button" role="radio" aria-checked={jeu === j} onClick={() => setJeu(j)}
                className={`rounded px-3 py-1 font-medium ${jeu === j ? 'bg-nuit text-parchemin' : 'text-encre-doux'}`}>{SERIES[j].nom}</button>
            ))}
          </div>
          <span className="ml-auto"><Legende elements={donnees.methodes_ordre.map((m) => METHODES[m])} forme="rect" /></span>
        </div>
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {[...donnees.familles, 'macro'].map((f) => (
            <BarresMethodes key={f} titre={f === 'macro' ? 'Moyenne des 3 familles' : f[0].toUpperCase() + f.slice(1)} ordre={donnees.methodes_ordre}
              valeurs={Object.fromEntries(donnees.methodes_ordre.map((m) => [m, donnees.methodes[jeu][m][f][mesure]]))} />
          ))}
        </div>
        <VueTableau libelle="Comparaison des méthodes" entetes={['Jeu', 'Méthode', 'Famille', 'Précision', 'Rappel par annotation', 'F1']}
          lignes={['validation', 'test'].flatMap((j) => donnees.methodes_ordre.flatMap((m) => [...donnees.familles, 'macro'].map((f) => {
            const v = donnees.methodes[j][m][f]
            return [SERIES[j].nom, METHODES[m].nom, f, nombre(v.precision), nombre(v.rappel_annotation), nombre(v.f1)]
          })))} />
        <p className="mt-2 text-[11.5px] text-encre-pale">Même échantillon de segments pour les quatre méthodes. Confidentialité : évaluée à part sur ContractNLI (voir ci-dessus).</p>
      </Carte>

      <div className="grid gap-5 xl:grid-cols-[1fr_1.3fr]">
        <Carte className="p-5">
          <TitreSection icone={FlaskConical} droite={<Legende elements={[SERIES.validation, SERIES.test]} />}>Calibration (ECE)</TitreSection>
          <PointsIntervalles domaine={[0, 0.06]} graduations={[0, 0.02, 0.04, 0.06]} libelle="Erreur de calibration attendue par modèle"
            lignes={donnees.calibration.map((c) => ({ nom: c.modele, sousTitre: `Brier : ${nombre(c.validation.Brier)} → ${nombre(c.test.Brier)}`,
              validation: c.validation.ECE, test: c.test.ECE }))} />
          <p className="mt-1 text-[11.5px] text-encre-pale">ECE : écart moyen entre la certitude affichée et la fréquence réelle (plus bas = plus honnête). Mesurée, jamais réglée sur le test.</p>
          <VueTableau libelle="Calibration" entetes={['Modèle', 'ECE validation', 'ECE test', 'Brier validation', 'Brier test']}
            lignes={donnees.calibration.map((c) => [c.modele, nombre(c.validation.ECE, 4), nombre(c.test.ECE, 4), nombre(c.validation.Brier, 4), nombre(c.test.Brier, 4)])} />
        </Carte>

        <Carte className="p-5">
          <TitreSection icone={FlaskConical}>Courbes d’entraînement (MLflow)</TitreSection>
          <div className="space-y-4">
            {donnees.courbes.map((c) => (
              <div key={c.execution}>
                <p className="mb-1 text-[12.5px] font-semibold text-nuit">{c.modele}{' '}
                  <span className={`etiquette ml-1 ${c.retenu ? 'bg-nuit text-parchemin' : 'bg-parchemin-200 text-encre-doux'}`}>{c.retenu ? 'retenu (D-031)' : 'essai non retenu'}</span>
                  <span className="ml-2 text-[11px] font-normal text-encre-pale">{c.experience} / {c.execution}</span></p>
                <div className="grid grid-cols-2 gap-4">
                  {c.points.perte_entrainement && <Courbe titre="Perte d’entraînement" points={c.points.perte_entrainement} couleur={c.retenu ? '#1E2E52' : '#8A91A0'} />}
                  {c.points.macro_f1_val_par_epoque && <Courbe titre="Macro-F1 sur la validation" points={c.points.macro_f1_val_par_epoque} couleur={c.retenu ? '#1E2E52' : '#8A91A0'} />}
                </div>
              </div>
            ))}
          </div>
          <VueTableau libelle="Courbes d'entraînement" entetes={['Modèle', 'Mesure', 'Époque', 'Valeur']}
            lignes={donnees.courbes.flatMap((c) => Object.entries(c.points).flatMap(([k, pts]) => pts.map(([e, v]) => [c.modele, k === 'perte_entrainement' ? 'perte' : 'macro-F1 validation', e, nombre(v, 4)])))} />
        </Carte>
      </div>
    </div>
  )
}
