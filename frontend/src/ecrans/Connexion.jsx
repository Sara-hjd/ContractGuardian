// Écran de connexion (D-036), direction A : nom d'utilisateur et mot de passe, message identique quel que soit
// le motif du refus, blocage annoncé après 5 échecs. Aucun compte ni mot de passe par défaut n'est affiché.
import { useState } from 'react'
import { KeyRound, Loader2, Scale, ShieldCheck, UserRound } from 'lucide-react'
import { envoyerJson } from '../lib/api'
import { ROLES } from '../lib/session'

export default function Connexion({ onConnecte, message }) {
  const [nom, setNom] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState('')
  const [envoi, setEnvoi] = useState(false)

  async function valider(e) {
    e.preventDefault()
    setEnvoi(true); setErreur('')
    try {
      const { compte } = await envoyerJson('/auth/connexion', { nom: nom.trim(), mot_de_passe: motDePasse })
      onConnecte(compte)
    } catch (err) {
      setErreur(err.message); setMotDePasse('')
    } finally { setEnvoi(false) }
  }

  return (
    <div className="grid min-h-screen grid-cols-1 lg:grid-cols-[1.1fr_1fr]">
      <section className="hidden flex-col justify-between bg-nuit p-12 text-parchemin lg:flex">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded bg-or text-white" aria-hidden><Scale size={20} /></div>
          <p className="font-titre text-[22px] font-semibold text-parchemin">ContractGuardian</p>
        </div>
        <div>
          <p className="text-[12px] font-semibold uppercase tracking-[0.2em] text-or">Lecture assistée de contrats</p>
          <h1 className="mt-3 max-w-lg text-[34px] font-semibold leading-tight text-parchemin">Repérer, citer, vérifier — sans jamais interpréter le droit.</h1>
          <ul className="mt-8 space-y-3 text-[13.5px] text-parchemin/80">
            {Object.entries(ROLES).map(([cle, r]) => (
              <li key={cle} className="flex gap-3"><span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full bg-or" aria-hidden />
                <span><b className="font-semibold text-parchemin">{r.nom}</b> : {r.description}</span></li>
            ))}
          </ul>
        </div>
        <p className="inline-flex items-center gap-2 text-[12px] text-parchemin/60"><ShieldCheck size={14} className="text-or" aria-hidden /> Aide à la lecture — pas un avis juridique</p>
      </section>

      <section className="flex items-center justify-center p-6">
        <form onSubmit={valider} className="carte w-full max-w-sm p-8" aria-labelledby="titre-connexion">
          <h2 id="titre-connexion" className="text-[24px] font-semibold">Connexion</h2>
          <p className="mt-1 text-[13px] text-encre-doux">Votre compte est créé par l’administrateur.</p>
          {message && <p className="mt-4 rounded border border-or/40 bg-or-100 px-3 py-2 text-[12.5px] text-or-600" role="status">{message}</p>}
          <label className="mt-6 block text-[12px] font-semibold text-encre-doux" htmlFor="nom">Nom d’utilisateur</label>
          <div className="relative mt-1">
            <UserRound size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-encre-pale" aria-hidden />
            <input id="nom" className="champ pl-8" autoComplete="username" autoFocus required value={nom} onChange={(e) => setNom(e.target.value)} />
          </div>
          <label className="mt-4 block text-[12px] font-semibold text-encre-doux" htmlFor="mdp">Mot de passe</label>
          <div className="relative mt-1">
            <KeyRound size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-encre-pale" aria-hidden />
            <input id="mdp" type="password" className="champ pl-8" autoComplete="current-password" required value={motDePasse} onChange={(e) => setMotDePasse(e.target.value)} />
          </div>
          {erreur && <p className="mt-4 rounded border border-resiliation/30 bg-resiliation/5 px-3 py-2 text-[12.5px] text-resiliation" role="alert">{erreur}</p>}
          <button type="submit" className="bouton-principal mt-6 w-full justify-center py-2" disabled={envoi || !nom || !motDePasse}>
            {envoi && <Loader2 size={14} className="animate-spin" aria-hidden />} Se connecter
          </button>
          <p className="mt-5 text-[11.5px] leading-snug text-encre-pale">Après 5 essais infructueux, la connexion est bloquée 15 minutes. La session se ferme après 30 minutes d’inactivité.</p>
        </form>
      </section>
    </div>
  )
}
