// Info-bulle des graphiques du tableau de bord (D-036) : même information au survol et au clavier.
import { useEffect, useRef, useState } from 'react'

// Info-bulle partagée : la valeur d'abord (en gras), le nom de la série ensuite, avec un trait de la couleur de la série.
// Mesure aussi la largeur réelle du cadre : le SVG est dessiné à l'échelle 1 (le texte garde sa taille en pixels).
export function useInfoBulle(largeurParDefaut = 600) {
  const [bulle, setBulle] = useState(null)
  const [largeur, setLargeur] = useState(largeurParDefaut)
  const cadre = useRef(null)
  useEffect(() => {
    const element = cadre.current
    if (!element || typeof ResizeObserver === 'undefined') return undefined
    const observateur = new ResizeObserver(([e]) => setLargeur(Math.max(220, Math.round(e.contentRect.width))))
    observateur.observe(element)
    return () => observateur.disconnect()
  }, [])
  const montrer = (evenement, lignes, titre) => {
    const r = cadre.current?.getBoundingClientRect()
    const cible = evenement.currentTarget.getBoundingClientRect()
    const x = (evenement.clientX ?? cible.left + cible.width / 2) - (r?.left || 0)
    const y = (evenement.clientY ?? cible.top) - (r?.top || 0)
    setBulle({ x, y, lignes, titre })
  }
  const cacher = () => setBulle(null)
  const rendu = bulle && (
    <div role="tooltip" className="pointer-events-none absolute z-20 min-w-[150px] rounded border border-trait bg-white px-3 py-2 text-[12px] shadow-lg"
      style={{ left: Math.max(4, bulle.x + 14), top: Math.max(4, bulle.y - 10) }}>
      {bulle.titre && <p className="mb-1 text-[11px] text-encre-pale">{bulle.titre}</p>}
      {bulle.lignes.map((l, i) => (
        <p key={i} className="flex items-center gap-2 leading-snug">
          {l.couleur && <span aria-hidden className="inline-block h-[2px] w-3 rounded" style={{ background: l.couleur }} />}
          <b className="font-semibold tabular-nums text-encre">{l.valeur}</b><span className="text-encre-doux">{l.nom}</span>
        </p>
      ))}
    </div>
  )
  return { cadre, largeur, montrer, cacher, rendu }
}
