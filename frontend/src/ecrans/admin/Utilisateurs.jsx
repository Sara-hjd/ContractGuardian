// Section « Utilisateurs » (D-036) : comptes (nom, rôle, dernière activité), création, désactivation, changement de rôle,
// réinitialisation du mot de passe. Connecté = session active avec activité depuis moins de 15 minutes.
import { useState } from 'react'
import { Copy, KeyRound, UserPlus, Users } from 'lucide-react'
import { envoyerJson, modifierJson } from '../../lib/api'
import { ROLES, useSession } from '../../lib/session'
import { Carte, TitreSection } from '../../components/ui'

const date = (iso) => (iso ? new Date(iso).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—')

function MotDePasseProvisoire({ nom, valeur, onFermer }) {
  const [copie, setCopie] = useState(false)
  return (
    <div className="rounded border border-or/50 bg-or-100 px-4 py-3 text-[12.5px] text-nuit" role="status">
      <p>Mot de passe provisoire de <b>{nom}</b>, affiché <b>une seule fois</b> : transmettez-le à la personne, qui pourra le changer.</p>
      <div className="mt-2 flex items-center gap-2">
        <code className="rounded border border-trait bg-white px-2 py-1 text-[13px]">{valeur}</code>
        <button type="button" className="bouton py-1" onClick={() => navigator.clipboard?.writeText(valeur).then(() => setCopie(true))}><Copy size={13} aria-hidden />{copie ? 'Copié' : 'Copier'}</button>
        <button type="button" className="bouton ml-auto py-1" onClick={onFermer}>J’ai noté le mot de passe</button>
      </div>
    </div>
  )
}

export default function Utilisateurs({ donnees, onChange }) {
  const { compte: moi } = useSession()
  const [nom, setNom] = useState('')
  const [role, setRole] = useState('analyste')
  const [erreur, setErreur] = useState('')
  const [provisoire, setProvisoire] = useState(null)

  const agir = async (action) => { setErreur(''); try { await action(); await onChange() } catch (e) { setErreur(e.message) } }
  const creer = (e) => { e.preventDefault(); agir(async () => { const r = await envoyerJson('/admin/utilisateurs', { nom: nom.trim().toLowerCase(), role }); setProvisoire({ nom: r.compte.nom, valeur: r.mot_de_passe_provisoire }); setNom('') }) }
  const reinitialiser = (u) => agir(async () => { const r = await envoyerJson(`/admin/utilisateurs/${u.id}/mot-de-passe`); setProvisoire({ nom: u.nom, valeur: r.mot_de_passe_provisoire }) })
  const connectes = donnees.utilisateurs.filter((u) => u.connecte).length

  return (
    <div className="space-y-5">
      {provisoire && <MotDePasseProvisoire {...provisoire} onFermer={() => setProvisoire(null)} />}
      {erreur && <p role="alert" className="rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[12.5px] text-resiliation">{erreur}</p>}
      <Carte className="p-5">
        <TitreSection icone={Users} droite={<span className="text-[12px] text-encre-doux"><span className="mr-1 inline-block h-2 w-2 rounded-full bg-confidentialite" aria-hidden />{connectes} connecté(s) · {donnees.utilisateurs.length} compte(s)</span>}>Comptes</TitreSection>
        <table className="w-full text-left text-[12.5px]">
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr>
            <th className="py-1.5 font-medium">Nom</th><th className="font-medium">Rôle</th><th className="font-medium">État</th><th className="font-medium">Dernière activité</th>
            <th className="font-medium">Dernière connexion</th><th className="font-medium">Créé le</th><th className="font-medium"><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>{donnees.utilisateurs.map((u) => {
            const soi = u.id === moi.id
            return (
              <tr key={u.id} className={`border-t border-trait ${u.actif ? '' : 'text-encre-pale'}`}>
                <td className="py-2 font-semibold text-nuit">{u.nom}{soi && <span className="ml-1 text-[11px] font-normal text-encre-pale">(vous)</span>}</td>
                <td><select aria-label={`Rôle de ${u.nom}`} className="champ w-auto py-1" value={u.role} disabled={soi}
                  onChange={(e) => agir(() => modifierJson(`/admin/utilisateurs/${u.id}`, { role: e.target.value }))}>
                  {Object.entries(ROLES).map(([k, r]) => <option key={k} value={k}>{r.nom}</option>)}</select></td>
                <td>{u.connecte ? <span className="inline-flex items-center gap-1.5 font-medium text-confidentialite"><span className="h-2 w-2 rounded-full bg-confidentialite" aria-hidden />connecté</span>
                  : u.actif ? <span className="text-encre-doux">actif</span> : <span className="font-medium text-resiliation">désactivé</span>}</td>
                <td className="tabular-nums">{date(u.derniere_activite)}</td><td className="tabular-nums">{date(u.derniere_connexion)}</td><td className="tabular-nums">{date(u.cree_le)}</td>
                <td className="whitespace-nowrap text-right">
                  <button type="button" className="bouton mr-1 py-1" disabled={soi} onClick={() => reinitialiser(u)} title="Réinitialiser le mot de passe"><KeyRound size={13} aria-hidden />Mot de passe</button>
                  <button type="button" className="bouton py-1" disabled={soi} onClick={() => agir(() => modifierJson(`/admin/utilisateurs/${u.id}`, { actif: !u.actif }))}>{u.actif ? 'Désactiver' : 'Réactiver'}</button>
                </td>
              </tr>
            )
          })}</tbody>
        </table>
        <p className="mt-2 text-[11.5px] text-encre-pale">Données minimales : nom, rôle, dates. Un compte n’est jamais supprimé, il est désactivé ; changer son rôle ferme ses sessions.</p>
      </Carte>
      <Carte className="p-5">
        <TitreSection icone={UserPlus}>Créer un compte</TitreSection>
        <form onSubmit={creer} className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-[12px] font-semibold text-encre-doux">Nom d’utilisateur
            <input className="champ w-56" value={nom} onChange={(e) => setNom(e.target.value)} placeholder="prenom.nom" pattern="[a-z0-9._\-]{3,40}" required
              title="3 à 40 caractères : minuscules, chiffres, point, tiret, tiret bas" /></label>
          <label className="flex flex-col gap-1 text-[12px] font-semibold text-encre-doux">Rôle
            <select className="champ w-44" value={role} onChange={(e) => setRole(e.target.value)}>
              {Object.entries(ROLES).map(([k, r]) => <option key={k} value={k}>{r.nom}</option>)}</select></label>
          <button type="submit" className="bouton-principal py-2" disabled={!nom}><UserPlus size={14} aria-hidden />Créer</button>
          <p className="basis-full text-[11.5px] text-encre-pale">Un mot de passe provisoire aléatoire est créé et affiché une seule fois.</p>
        </form>
      </Carte>
    </div>
  )
}
