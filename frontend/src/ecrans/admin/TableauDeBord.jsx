// Tableau de bord administrateur (D-036, D-037), direction A : cinq sections ; « Fonctionnalités et métriques »
// remplace « Qualité des modèles » (D-037). Il AFFICHE des résultats déjà enregistrés
// (aucun calcul sur le test) et n'accède jamais au contenu des contrats.
import { useCallback, useEffect, useState } from 'react'
import { Activity, FlaskConical, HeartPulse, Snowflake, Users } from 'lucide-react'
import { appeler } from '../../lib/api'
import { Erreur, Squelette } from '../../components/ui'
import Fonctionnalites from './Fonctionnalites'
import Gel from './Gel'
import Utilisation from './Utilisation'
import Utilisateurs from './Utilisateurs'
import JournalSante from './JournalSante'

const SECTIONS = [
  { cle: 'fonctionnalites', nom: 'Fonctionnalités et métriques', icone: FlaskConical, sources: ['/admin/fonctionnalites'] },
  { cle: 'gel', nom: 'Registre du gel', icone: Snowflake, sources: ['/admin/gel'] },
  { cle: 'utilisation', nom: 'Utilisation', icone: Activity, sources: ['/admin/utilisation'] },
  { cle: 'utilisateurs', nom: 'Utilisateurs', icone: Users, sources: ['/admin/utilisateurs'] },
  { cle: 'journal', nom: 'Journal et santé', icone: HeartPulse, sources: ['/admin/sante', '/admin/traces'] },
]

export default function TableauDeBord() {
  const [section, setSection] = useState('fonctionnalites')
  const [donnees, setDonnees] = useState({})
  const [erreur, setErreur] = useState('')
  const [enCours, setEnCours] = useState(false)
  const s = SECTIONS.find((x) => x.cle === section)

  const charger = useCallback((cle) => {
    const sources = SECTIONS.find((x) => x.cle === cle).sources
    setEnCours(true)
    return Promise.all(sources.map((src) => appeler(src)))
      .then((r) => { setDonnees((d) => ({ ...d, [cle]: r })); setErreur('') })
      .catch((e) => setErreur(e.message)).finally(() => setEnCours(false))
  }, [])
  useEffect(() => { charger(section) }, [section, charger])

  const d = donnees[section]
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="px-8 py-6">
        <p className="text-[12px] text-encre-pale">Administration</p>
        <h1 className="mt-1 text-[24px] font-semibold">Tableau de bord</h1>
        <nav className="mt-4 flex gap-1 overflow-x-auto border-b border-trait" role="tablist" aria-label="Sections du tableau de bord">
          {SECTIONS.map(({ cle, nom, icone: Icone }) => (
            <button key={cle} role="tab" aria-selected={section === cle} onClick={() => setSection(cle)}
              className={`-mb-px inline-flex items-center gap-1.5 whitespace-nowrap border-b-2 px-3 py-2 text-[13px] transition-colors ${section === cle ? 'border-or font-semibold text-nuit' : 'border-transparent text-encre-doux hover:text-nuit'}`}>
              <Icone size={14} aria-hidden /> {nom}
            </button>
          ))}
        </nav>
        <div className="pt-5" role="tabpanel" aria-label={s.nom}>
          {erreur && <Erreur>Impossible de charger « {s.nom} » : {erreur}</Erreur>}
          {!d && !erreur && <Squelette lignes={8} />}
          {/* Pendant un rechargement, l'écran garde son contenu (opacité réduite) plutôt que de clignoter. */}
          {d && (
            <div className={enCours ? 'opacity-60 transition-opacity' : 'transition-opacity'}>
              {section === 'fonctionnalites' && <Fonctionnalites donnees={d[0]} />}
              {section === 'gel' && <Gel donnees={d[0]} enCours={enCours} onReverifier={() => charger('gel')} />}
              {section === 'utilisation' && <Utilisation donnees={d[0]} />}
              {section === 'utilisateurs' && <Utilisateurs donnees={d[0]} onChange={() => charger('utilisateurs')} />}
              {section === 'journal' && <JournalSante sante={d[0]} traces={d[1]} />}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
