// Section « Registre du gel » (D-036) : modèles figés par D-031, empreintes, seuils, paramètres du RAG ;
// voyant de conformité recalculé à la demande (empreintes SHA-256 des fichiers de models/).
import { CircleCheck, CircleX, Loader2, RefreshCw, Snowflake } from 'lucide-react'
import { Carte, TitreSection } from '../../components/ui'
import { nombre } from './palette'

const ETAT = {
  conforme: { icone: CircleCheck, texte: 'conforme', classe: 'text-confidentialite' },
  absent: { icone: CircleX, texte: 'fichier absent', classe: 'text-resiliation' },
  'DIFFÉRENT': { icone: CircleX, texte: 'empreinte différente', classe: 'text-resiliation' },
}

export default function Gel({ donnees, onReverifier, enCours }) {
  const Voyant = donnees.conforme ? CircleCheck : CircleX
  return (
    <div className="space-y-5">
      <div className={`flex flex-wrap items-center gap-3 rounded border px-5 py-4 ${donnees.conforme ? 'border-confidentialite/30 bg-confidentialite/5' : 'border-resiliation/30 bg-resiliation/5'}`} role="status">
        <Voyant size={26} className={donnees.conforme ? 'text-confidentialite' : 'text-resiliation'} aria-hidden />
        <div>
          <p className="text-[16px] font-semibold text-nuit">{donnees.conforme ? 'Conforme au gel' : 'Écart avec le gel'} — {donnees.version}</p>
          <p className="text-[12px] text-encre-doux">Empreintes vérifiées le {new Date(donnees.verifie_le).toLocaleString('fr-FR')} ({nombre(donnees.duree_s, 2)} s)</p>
        </div>
        <button type="button" className="bouton ml-auto" onClick={onReverifier} disabled={enCours}>
          {enCours ? <Loader2 size={14} className="animate-spin" aria-hidden /> : <RefreshCw size={14} aria-hidden />} Revérifier maintenant
        </button>
      </div>

      <Carte className="p-5">
        <TitreSection icone={Snowflake}>Modèles figés</TitreSection>
        <table className="w-full text-left text-[12.5px]">
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1.5 font-medium">Modèle</th><th className="font-medium">Rôle</th><th className="font-medium">Fichier</th><th className="font-medium">Empreinte figée</th><th className="font-medium">État</th></tr></thead>
          <tbody>{donnees.modeles.map((m) => {
            const e = ETAT[m.etat] || ETAT['DIFFÉRENT']
            return (
              <tr key={m.nom} className="border-t border-trait align-top">
                <td className="py-2 font-semibold text-nuit">{m.nom}</td><td className="pr-3 text-encre-doux">{m.role}</td>
                <td className="pr-3"><code className="text-[11px] text-encre-doux">{m.fichier}</code></td>
                <td><code className="text-[11.5px]">{m.empreinte}</code></td>
                <td><span className={`inline-flex items-center gap-1 font-medium ${e.classe}`}><e.icone size={14} aria-hidden />{e.texte}</span></td>
              </tr>
            )
          })}</tbody>
        </table>
      </Carte>

      <div className="grid gap-5 lg:grid-cols-2">
        <Carte className="p-5">
          <TitreSection icone={Snowflake}>Seuils figés</TitreSection>
          <table className="w-full text-left text-[12.5px]"><tbody>
            {Object.entries(donnees.seuils).map(([nom, v]) => (
              <tr key={nom} className="border-t border-trait first:border-0"><td className="py-1.5 text-encre-doux">{nom}</td><td className="text-right font-semibold tabular-nums">{nombre(v)}</td></tr>
            ))}
          </tbody></table>
        </Carte>
        <Carte className="p-5">
          <TitreSection icone={Snowflake}>Paramètres du RAG</TitreSection>
          <table className="w-full text-left text-[12.5px]"><tbody>
            {Object.entries(donnees.rag).map(([nom, v]) => (
              <tr key={nom} className="border-t border-trait first:border-0"><td className="py-1.5 text-encre-doux">{nom.replaceAll('_', ' ')}</td>
                <td className="text-right font-medium">{typeof v === 'object' ? Object.entries(v).map(([k, x]) => `${k} ${x}`).join(' ; ') : String(v)}</td></tr>
            ))}
            <tr className="border-t border-trait"><td className="py-1.5 text-encre-doux">LLM configuré</td><td className="text-right font-medium">{donnees.llm_configure}</td></tr>
          </tbody></table>
        </Carte>
      </div>
    </div>
  )
}
