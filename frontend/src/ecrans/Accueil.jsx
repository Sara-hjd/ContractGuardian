// Accueil (aucun contrat choisi) : ce que fait l'outil, les 4 familles, le principe « citer ou s'abstenir ».
import { BookOpenCheck, FileSearch, Quote, ShieldCheck, UploadCloud } from 'lucide-react'
import { FAMILLES } from '../lib/familles'

const ETAPES = [
  { icone: UploadCloud, titre: 'Importer', texte: 'Un contrat commercial en anglais, au format PDF. Chaque passage garde sa page et ses positions.' },
  { icone: FileSearch, titre: 'Lire', texte: 'Les clauses de durée, de résiliation, de responsabilité et de confidentialité sont repérées et surlignées.' },
  { icone: Quote, titre: 'Interroger', texte: 'Une question sur le contrat reçoit une réponse qui cite le texte exact, ou une abstention motivée.' },
]

export default function Accueil({ nbContrats, onPremier }) {
  return (
    <div className="mx-auto max-w-5xl px-8 py-10">
      <p className="text-[12px] font-semibold uppercase tracking-[0.18em] text-or">Lecture assistée de contrats</p>
      <h1 className="mt-2 text-[34px] font-semibold leading-tight">Repérer, citer, vérifier — sans jamais interpréter le droit.</h1>
      <p className="mt-3 max-w-3xl text-[15px] text-encre-doux">
        ContractGuardian aide à lire des contrats commerciaux rédigés en anglais : il repère les clauses importantes, les montre dans le
        document, signale avec prudence des points à vérifier et répond aux questions en citant le texte. Il ne donne <strong className="text-nuit">aucun avis juridique</strong>.
      </p>

      <div className="mt-8 grid gap-4 md:grid-cols-3">
        {ETAPES.map(({ icone: Icone, titre, texte }, i) => (
          <div key={titre} className="carte p-5">
            <div className="flex items-center gap-2"><span className="font-titre text-[22px] text-or">{i + 1}</span><Icone size={18} className="text-nuit" aria-hidden /></div>
            <p className="mt-2 font-titre text-[17px] font-semibold text-nuit">{titre}</p>
            <p className="mt-1 text-[13px] text-encre-doux">{texte}</p>
          </div>
        ))}
      </div>

      <h2 className="mt-10 text-[20px] font-semibold">Les quatre familles de clauses</h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {FAMILLES.map(({ cle, nom, couleur, icone: Icone, aide }) => (
          <div key={cle} className="carte border-l-4 p-4" style={{ borderLeftColor: couleur }}>
            <div className="flex items-center gap-2"><Icone size={16} style={{ color: couleur }} aria-hidden /><p className="font-semibold" style={{ color: couleur }}>{nom}</p></div>
            <p className="mt-1 text-[12px] text-encre-doux">{aide}</p>
          </div>
        ))}
      </div>

      <div className="mt-10 grid gap-4 md:grid-cols-[1.4fr_1fr]">
        <div className="carte bg-nuit p-6 text-parchemin">
          <div className="flex items-center gap-2"><BookOpenCheck size={18} className="text-or" aria-hidden /><p className="font-titre text-[18px] font-semibold text-parchemin">Citer ou s’abstenir</p></div>
          <p className="mt-2 text-[13px] text-parchemin/80">
            Chaque réponse s’appuie sur un passage du contrat, recopié mot pour mot et vérifié, avec sa page. Si aucun passage ne le permet,
            l’outil le dit et s’abstient plutôt que d’inventer. Les points d’incohérence sont présentés comme des <em>points à vérifier</em>, jamais comme des contradictions établies.
          </p>
        </div>
        <div className="carte p-6">
          <div className="flex items-center gap-2"><ShieldCheck size={18} className="text-or" aria-hidden /><p className="font-titre text-[18px] font-semibold text-nuit">Pour commencer</p></div>
          <p className="mt-2 text-[13px] text-encre-doux">Importez un PDF dans la colonne de gauche, ou ouvrez un contrat déjà importé.</p>
          {nbContrats > 0 && <button type="button" className="bouton-principal mt-4" onClick={onPremier}>Ouvrir le dernier contrat importé</button>}
        </div>
      </div>
    </div>
  )
}
