// Compte connecté (D-036), partagé par les écrans : nom, rôle, et ce que le rôle permet d'afficher.
// L'interface ne fait que masquer : c'est l'API qui applique les droits sur chaque route.
import { createContext, useContext } from 'react'

export const ROLES = {
  analyste: { nom: 'Analyste', description: 'ses contrats' },
  relecteur: { nom: 'Relecteur', description: 'contrats de l’équipe, valide ou rejette' },
  administrateur: { nom: 'Administrateur', description: 'tableau de bord, comptes, traces' },
}

export const SessionContexte = createContext({ compte: null })
export const useSession = () => useContext(SessionContexte)

// Statuts de revue permis par rôle (cahier des charges F6) : l'analyste marque « à vérifier », le relecteur tranche.
export const peutDonner = (role, statut) => role === 'relecteur' || (role === 'analyste' && statut === 'a_verifier')
