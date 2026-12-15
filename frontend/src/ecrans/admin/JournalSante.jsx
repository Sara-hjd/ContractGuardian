// Section « Journal et santé » (D-036) : état de la base, de l'API et d'Ollama ; dernières traces et décisions de revue
// (métadonnées seulement : ni question, ni passage, ni citation).
import { CircleCheck, CircleX, Database, HeartPulse, ScrollText, Server, Sparkles } from 'lucide-react'
import { Carte, TitreSection } from '../../components/ui'
import { nombre } from './palette'

const TYPES = { question_extractif: 'Question (rapide)', question_rag: 'Question (rédigée)', explication: 'Explication', nli: 'Hypothèse',
  alertes: 'Alertes', comparaison: 'Comparaison', export: 'Export' }
const STATUT = { a_verifier: 'à vérifier', verifie: 'vérifié', rejete: 'rejeté' }
const quand = (iso) => new Date(iso).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })

function Composant({ icone: Icone, titre, etat, lignes }) {
  const ok = etat?.statut === 'ok'
  const V = ok ? CircleCheck : CircleX
  return (
    <Carte className="p-4">
      <div className="flex items-center gap-2"><Icone size={16} className="text-or" aria-hidden /><p className="font-semibold text-nuit">{titre}</p>
        <span className={`ml-auto inline-flex items-center gap-1 text-[12px] font-semibold ${ok ? 'text-confidentialite' : 'text-resiliation'}`}><V size={14} aria-hidden />{ok ? 'en service' : 'problème'}</span></div>
      <dl className="mt-2 space-y-0.5 text-[12px]">
        {lignes.filter(([, v]) => v != null).map(([k, v]) => <div key={k} className="flex gap-2"><dt className="text-encre-pale">{k}</dt><dd className="ml-auto text-right text-encre">{v}</dd></div>)}
        {!ok && etat?.detail && <p className="text-resiliation">{etat.detail}</p>}
      </dl>
    </Carte>
  )
}

export default function JournalSante({ sante, traces }) {
  const { base, api, ollama } = sante.composants
  const duree = (s) => (s < 3600 ? `${Math.round(s / 60)} min` : `${nombre(s / 3600, 1)} h`)
  return (
    <div className="space-y-5">
      <div className="grid gap-3 lg:grid-cols-3">
        <Composant icone={Database} titre="Base de données" etat={base} lignes={[['Version', base.version], ['pgvector', base.pgvector], ['Taille', base.taille_mo && `${nombre(base.taille_mo, 1)} Mo`],
          ['Contrats importés', base.contrats_importes], ['Latence', base.latence_ms != null && `${nombre(base.latence_ms, 1)} ms`]]} />
        <Composant icone={Server} titre="API" etat={api} lignes={[['Version', api.version], ['En service depuis', duree(api.en_service_depuis_s)]]} />
        <Composant icone={Sparkles} titre="Ollama (LLM local)" etat={ollama} lignes={[['Modèle configuré', ollama.modele_configure], ['Présent', ollama.modele_present == null ? null : ollama.modele_present ? 'oui' : 'non'],
          ['Latence', ollama.latence_ms != null && `${nombre(ollama.latence_ms, 1)} ms`]]} />
      </div>
      <p className="text-[11.5px] text-encre-pale"><HeartPulse size={12} className="mr-1 inline" aria-hidden />Vérifié le {new Date(sante.verifie_le).toLocaleString('fr-FR')}.</p>

      <Carte className="p-5">
        <TitreSection icone={ScrollText}>Dernières traces</TitreSection>
        <p className="mb-2 text-[11.5px] text-encre-pale">{traces.note}</p>
        <div className="max-h-[420px] overflow-y-auto">
          <table className="w-full text-left text-[12.5px]">
            <thead className="sticky top-0 bg-white text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1.5 font-medium">N°</th><th className="font-medium">Quand</th><th className="font-medium">Compte</th>
              <th className="font-medium">Type</th><th className="font-medium">Contrat</th><th className="pr-6 text-right font-medium">Durée</th><th className="font-medium">Résultat</th><th className="font-medium">Modèles</th></tr></thead>
            <tbody className="tabular-nums">{traces.executions.map((t) => (
              <tr key={t.id} className="border-t border-trait">
                <td className="py-1.5 text-encre-pale">{t.id}</td><td>{quand(t.quand)}</td><td>{t.par ? <>{t.par} <span className="text-encre-pale">({t.role})</span></> : <span className="text-encre-pale">avant D-036</span>}</td>
                <td>{TYPES[t.type] || t.type}</td><td>{t.contrat_id ? `n° ${t.contrat_id}` : '—'}</td><td className="pr-6 text-right">{t.duree_s == null ? '—' : `${nombre(t.duree_s, 2)} s`}</td>
                <td>{t.abstention == null ? '—' : t.abstention ? 'abstention' : 'réponse citée'}</td><td className="text-[11px] text-encre-pale">{t.gel?.split(' ')[0] || '—'}</td>
              </tr>))}</tbody>
          </table>
        </div>
      </Carte>

      <Carte className="p-5">
        <TitreSection icone={ScrollText}>Dernières décisions de revue</TitreSection>
        {traces.revues.length === 0 ? <p className="text-[12.5px] text-encre-pale">Aucune décision depuis la mise en place des comptes.</p> : (
          <table className="w-full text-left text-[12.5px]">
            <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr><th className="py-1.5 font-medium">Quand</th><th className="font-medium">Compte</th><th className="font-medium">Contrat</th><th className="font-medium">Élément</th><th className="font-medium">Statut</th></tr></thead>
            <tbody>{traces.revues.map((r, i) => (
              <tr key={i} className="border-t border-trait"><td className="py-1.5 tabular-nums">{quand(r.quand)}</td><td>{r.par} <span className="text-encre-pale">({r.role})</span></td>
                <td>n° {r.contrat_id}</td><td>{r.cible}</td><td>{r.ancien_statut ? STATUT[r.ancien_statut] : 'non revu'} → <b className="font-semibold">{STATUT[r.nouveau_statut]}</b></td></tr>))}</tbody>
          </table>
        )}
      </Carte>
    </div>
  )
}
