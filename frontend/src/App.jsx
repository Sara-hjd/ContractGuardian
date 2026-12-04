// Interface de ContractGuardian (F6), direction visuelle A (D-035).
// Chaque résultat garde sa provenance (page, positions : règle 1) ; aucun modèle n'est modifié (gel D-031).
import { useCallback, useEffect, useState } from 'react'
import { appeler } from './lib/api'
import { ONGLETS } from './lib/onglets'
import { nomLisible, dateCourte } from './lib/format'
import Entete from './components/Entete'
import BarreLaterale from './components/BarreLaterale'
import Accueil from './ecrans/Accueil'
import Synthese from './ecrans/Synthese'
import Document from './ecrans/Document'
import Clauses from './ecrans/Clauses'
import Alertes from './ecrans/Alertes'
import Questions from './ecrans/Questions'
import Hypothese from './ecrans/Hypothese'
import Comparer from './ecrans/Comparer'
import Historique from './ecrans/Historique'
import { EtatVide } from './components/ui'


const ECRANS = { synthese: Synthese, document: Document, clauses: Clauses, alertes: Alertes, questions: Questions, hypothese: Hypothese, comparer: Comparer, historique: Historique }  // remplis écran par écran

export default function App() {
  const [sante, setSante] = useState(null)
  const [contrats, setContrats] = useState([])
  const [chargement, setChargement] = useState(true)
  const [erreurApi, setErreurApi] = useState('')
  const [choisi, setChoisi] = useState(null)
  const [onglet, setOnglet] = useState('synthese')
  const [cible, setCible] = useState(null) // { page, segment } : passage à ouvrir dans le document
  const [filtre, setFiltre] = useState(null) // filtre transmis à un onglet (par exemple { famille })

  const recharger = useCallback(() => appeler('/contrats')
    .then((d) => { setContrats(d.contrats); setErreurApi('') })
    .catch((e) => setErreurApi(`API indisponible : ${e.message}`))
    .finally(() => setChargement(false)), [])
  useEffect(() => { recharger(); appeler('/sante').then(setSante).catch(() => {}) }, [recharger])

  const contrat = contrats.find((c) => c.id === choisi)
  const choisir = (id) => { setChoisi(id); setOnglet('synthese'); setCible(null) }
  const voir = (page, segment) => { setCible({ page, segment, n: Date.now() }); setOnglet('document') }
  const allerA = (cle, options = null) => { setFiltre(options); setOnglet(cle) }
  const Ecran = ECRANS[onglet]

  return (
    <div className="flex h-screen flex-col">
      <Entete sante={sante} />
      <div className="grid min-h-0 flex-1 grid-cols-[290px_1fr]">
        <BarreLaterale contrats={contrats} choisi={choisi} onChoisir={choisir} chargement={chargement}
          onImporte={async (id) => { await recharger(); choisir(id) }} />
        <main className="min-w-0 overflow-y-auto">
          {erreurApi && <div className="m-6 rounded border border-resiliation/30 bg-resiliation/5 px-4 py-3 text-[13px] text-resiliation" role="alert">{erreurApi}</div>}
          {!contrat ? <Accueil nbContrats={contrats.length} onPremier={() => choisir(contrats[0].id)} /> : (
            <div className="px-8 py-6">
              <p className="text-[12px] text-encre-pale">Contrats › {nomLisible(contrat.titre)}</p>
              <div className="mt-1 flex items-baseline gap-3">
                <h1 className="text-[24px] font-semibold">{nomLisible(contrat.titre)}</h1>
                <span className="text-[12px] text-encre-doux">{contrat.nb_pages} pages · importé le {dateCourte(contrat.importe_le)}</span>
              </div>
              <nav className="mt-4 flex gap-1 overflow-x-auto border-b border-trait" role="tablist" aria-label="Vues du contrat">
                {ONGLETS.map(({ cle, nom, icone: Icone }) => (
                  <button key={cle} role="tab" aria-selected={onglet === cle} onClick={() => allerA(cle)}
                    className={`-mb-px inline-flex items-center gap-1.5 whitespace-nowrap border-b-2 px-3 py-2 text-[13px] transition-colors ${onglet === cle ? 'border-or font-semibold text-nuit' : 'border-transparent text-encre-doux hover:text-nuit'}`}>
                    <Icone size={14} aria-hidden /> {nom}
                  </button>
                ))}
              </nav>
              <div className="pt-5" role="tabpanel">
                {Ecran ? <Ecran key={`${choisi}-${onglet}`} contrat={contrat} contrats={contrats} sante={sante} cible={cible} voir={voir} allerA={allerA} filtre={filtre} onChanger={recharger} />
                  : <EtatVide titre="Écran en cours de réalisation">Cet écran arrive dans les prochaines étapes.</EtatVide>}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}
