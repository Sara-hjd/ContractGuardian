// Statuts de revue d'un contrat (« clause:12 » -> { statut, note, maj_le }), rechargeables après un changement.
import { useCallback, useEffect, useState } from 'react'
import { appeler } from './api'

export function useRevues(contratId) {
  const [revues, setRevues] = useState({})
  const recharger = useCallback(() => appeler(`/contrats/${contratId}/revues`).then((d) => setRevues(d.revues)).catch(() => {}), [contratId])
  useEffect(() => { recharger() }, [recharger])
  return [revues, recharger]
}
