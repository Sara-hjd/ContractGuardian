// Graphiques SVG du tableau de bord (D-036), écrits à la main (aucune bibliothèque), selon la compétence « dataviz » :
// marques fines (barres <= 24 px, extrémité arrondie de 4 px, lignes de 2 px, points >= 8 px avec anneau de 2 px),
// grilles en trait fin, légende dès deux séries, étiquettes sélectives, info-bulle au survol et au clavier,
// et un tableau des valeurs pour chaque graphique (rien n'est réservé à l'info-bulle).
import { useId, useState } from 'react'
import { Table2 } from 'lucide-react'
import { GRILLE, METHODES, nombre, SERIES, TEXTE_PALE } from './palette'
import { useInfoBulle } from './useInfoBulle'

// Propriétés communes d'une marque survolable : souris et clavier donnent la même information.
const survolable = (ib, lignes, titre, libelle) => ({
  tabIndex: 0, role: 'img', 'aria-label': libelle, className: 'cursor-default outline-none focus-visible:opacity-80',
  onPointerMove: (e) => ib.montrer(e, lignes, titre), onPointerLeave: ib.cacher, onFocus: (e) => ib.montrer(e, lignes, titre), onBlur: ib.cacher,
})

export function Legende({ elements, forme = 'point' }) {
  return (
    <ul className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-encre-doux" aria-label="Légende">
      {elements.map((e) => (
        <li key={e.nom} className="inline-flex items-center gap-1.5">
          <span aria-hidden className="inline-block shrink-0" style={{ background: e.couleur, width: forme === 'point' ? 10 : forme === 'ligne' ? 16 : 14,
            height: forme === 'ligne' ? 2 : 10, borderRadius: forme === 'point' ? 999 : 2 }} />
          {e.nom}
        </li>
      ))}
    </ul>
  )
}

// Bouton « Voir le tableau » : chaque graphique a sa vue en tableau (accessibilité, impression).
export function VueTableau({ entetes, lignes, libelle }) {
  const [ouvert, setOuvert] = useState(false)
  const id = useId()
  return (
    <div className="mt-2">
      <button type="button" aria-expanded={ouvert} aria-controls={id} onClick={() => setOuvert(!ouvert)}
        className="inline-flex items-center gap-1 text-[11.5px] text-encre-doux hover:text-or-600"><Table2 size={12} aria-hidden />{ouvert ? 'Masquer le tableau' : 'Voir le tableau'}</button>
      {ouvert && (
        <table id={id} className="mt-2 w-full text-left text-[12px]" aria-label={libelle}>
          <thead className="text-[11px] uppercase tracking-wide text-encre-pale"><tr>{entetes.map((e) => <th key={e} className="py-1 pr-3 font-medium">{e}</th>)}</tr></thead>
          <tbody className="tabular-nums">{lignes.map((l, i) => <tr key={i} className="border-t border-trait">{l.map((c, j) => <td key={j} className="py-1 pr-3">{c}</td>)}</tr>)}</tbody>
        </table>
      )}
    </div>
  )
}

// Validation et test côte à côte : un point par jeu, avec son intervalle de confiance à 95 % (moustache).
export function PointsIntervalles({ lignes, domaine = [0, 1], graduations = [0, 0.25, 0.5, 0.75, 1], format = (x) => nombre(x), libelle }) {
  const ib = useInfoBulle(760)
  const LARGEUR = ib.largeur, GAUCHE = Math.min(300, LARGEUR * 0.4), DROITE = 24, HAUT_LIGNE = 40, HAUT = 26
  const hauteur = HAUT + lignes.length * HAUT_LIGNE + 6
  const x = (v) => GAUCHE + ((v - domaine[0]) / (domaine[1] - domaine[0])) * (LARGEUR - GAUCHE - DROITE)
  return (
    <div ref={ib.cadre} className="relative">
      <svg width={LARGEUR} height={hauteur} viewBox={`0 0 ${LARGEUR} ${hauteur}`} className="block" role="group" aria-label={libelle}>
        {graduations.map((g) => (
          <g key={g}>
            <line x1={x(g)} x2={x(g)} y1={HAUT - 6} y2={hauteur - 4} stroke={GRILLE} strokeWidth="1" />
            <text x={x(g)} y={HAUT - 12} textAnchor="middle" fontSize="11" fill={TEXTE_PALE} className="tabular-nums">{format(g)}</text>
          </g>
        ))}
        {lignes.map((l, i) => {
          const y0 = HAUT + i * HAUT_LIGNE + HAUT_LIGNE / 2
          return (
            <g key={l.nom}>
              <text x={0} y={y0 - 2} fontSize="12.5" fill="#14213D" fontWeight="600">{l.nom}</text>
              <text x={0} y={y0 + 13} fontSize="11" fill={TEXTE_PALE}>{l.sousTitre}</text>
              {['validation', 'test'].map((jeu, k) => {
                const v = l[jeu], ic = l[`${jeu}_ic95`], s = SERIES[jeu]
                if (v == null) return null
                const y = y0 + (k === 0 ? -6 : 6)
                const lignesBulle = [{ valeur: format(v), nom: s.nom, couleur: s.couleur },
                  ...(ic ? [{ valeur: `${format(ic[0])} – ${format(ic[1])}`, nom: 'IC à 95 %' }] : [])]
                return (
                  <g key={jeu} {...survolable(ib, lignesBulle, l.nom, `${l.nom}, ${s.nom} : ${format(v)}${ic ? `, intervalle ${format(ic[0])} à ${format(ic[1])}` : ''}`)}>
                    <rect x={GAUCHE - 4} y={y - 8} width={LARGEUR - GAUCHE} height={16} fill="transparent" />
                    {ic && <line x1={x(ic[0])} x2={x(ic[1])} y1={y} y2={y} stroke={s.couleur} strokeWidth="2" strokeLinecap="round" opacity="0.55" />}
                    <circle cx={x(v)} cy={y} r="5" fill={s.couleur} stroke="#fff" strokeWidth="2" />
                  </g>
                )
              })}
            </g>
          )
        })}
      </svg>
      {ib.rendu}
    </div>
  )
}

// Barres horizontales (une par méthode), valeur au bout de la barre, épaisseur plafonnée.
export function BarresMethodes({ titre, valeurs, ordre }) {
  const ib = useInfoBulle(300)
  const LARGEUR = ib.largeur, GAUCHE = 104, DROITE = 44, PAS = 26, EP = 14
  const hauteur = ordre.length * PAS + 8
  const x = (v) => ((v || 0) / 1) * (LARGEUR - GAUCHE - DROITE)
  return (
    <div ref={ib.cadre} className="relative">
      <p className="mb-1 text-[13px] font-semibold text-nuit">{titre}</p>
      <svg width={LARGEUR} height={hauteur} viewBox={`0 0 ${LARGEUR} ${hauteur}`} className="block" role="group" aria-label={titre}>
        {[0, 0.5, 1].map((g) => <line key={g} x1={GAUCHE + x(g)} x2={GAUCHE + x(g)} y1={0} y2={hauteur - 4} stroke={GRILLE} strokeWidth="1" />)}
        {ordre.map((m, i) => {
          const v = valeurs[m], y = 4 + i * PAS, l = Math.max(0, x(v)), meta = METHODES[m]
          const rayon = Math.min(4, l / 2)
          return (
            <g key={m} {...survolable(ib, [{ valeur: nombre(v), nom: meta.nom, couleur: meta.couleur }], titre, `${titre}, ${meta.nom} : ${nombre(v)}`)}>
              <rect x={0} y={y - 4} width={LARGEUR} height={PAS} fill="transparent" />
              <text x={GAUCHE - 8} y={y + EP / 2 + 4} textAnchor="end" fontSize="11.5" fill="#5B6475" fontWeight={m.startsWith('retenu') ? 600 : 400}>{meta.nom}</text>
              {l > 0 && <path d={`M${GAUCHE},${y} h${l - rayon} a${rayon},${rayon} 0 0 1 ${rayon},${rayon} v${EP - 2 * rayon} a${rayon},${rayon} 0 0 1 -${rayon},${rayon} h-${l - rayon} z`} fill={meta.couleur} />}
              <text x={GAUCHE + l + 6} y={y + EP / 2 + 4} fontSize="11.5" fill="#14213D" className="tabular-nums">{nombre(v, 2)}</text>
            </g>
          )
        })}
      </svg>
      {ib.rendu}
    </div>
  )
}

// Petite courbe (une série) : une mesure par époque d'entraînement ; points survolables (zone de 24 px).
export function Courbe({ titre, points, domaine, couleur = '#1E2E52', format = (v) => nombre(v) }) {
  const ib = useInfoBulle(260)
  const LARGEUR = ib.largeur, HAUTEUR = 120, G = 40, D = 16, H = 14, B = 24
  const etapes = points.map((p) => p[0])
  const [min, max] = domaine || [Math.min(...points.map((p) => p[1])) * 0.9, Math.max(...points.map((p) => p[1])) * 1.05]
  const x = (e) => G + (etapes.length === 1 ? 0.5 : (e - etapes[0]) / (etapes.at(-1) - etapes[0])) * (LARGEUR - G - D)
  const y = (v) => H + (1 - (v - min) / (max - min || 1)) * (HAUTEUR - H - B)
  const chemin = points.map((p, i) => `${i ? 'L' : 'M'}${x(p[0])},${y(p[1])}`).join(' ')
  return (
    <div ref={ib.cadre} className="relative">
      <p className="text-[12px] font-medium text-encre-doux">{titre}</p>
      <svg width={LARGEUR} height={HAUTEUR} viewBox={`0 0 ${LARGEUR} ${HAUTEUR}`} className="block" role="group" aria-label={titre}>
        {[min, (min + max) / 2, max].map((g, i) => (
          <g key={i}><line x1={G} x2={LARGEUR - D} y1={y(g)} y2={y(g)} stroke={GRILLE} strokeWidth="1" />
            <text x={G - 6} y={y(g) + 4} textAnchor="end" fontSize="10" fill={TEXTE_PALE} className="tabular-nums">{format(g)}</text></g>
        ))}
        {etapes.map((e) => <text key={e} x={x(e)} y={HAUTEUR - 8} textAnchor="middle" fontSize="10" fill={TEXTE_PALE}>ép. {e}</text>)}
        <path d={chemin} fill="none" stroke={couleur} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
        {points.map(([e, v]) => (
          <g key={e} {...survolable(ib, [{ valeur: format(v), nom: titre, couleur }], `Époque ${e}`, `${titre}, époque ${e} : ${format(v)}`)}>
            <circle cx={x(e)} cy={y(v)} r="12" fill="transparent" />
            <circle cx={x(e)} cy={y(v)} r="4" fill={couleur} stroke="#fff" strokeWidth="2" />
          </g>
        ))}
        <text x={x(points.at(-1)[0]) - 6} y={y(points.at(-1)[1]) - 9} textAnchor="end" fontSize="10.5" fill="#14213D" fontWeight="600" className="tabular-nums">{format(points.at(-1)[1])}</text>
      </svg>
      {ib.rendu}
    </div>
  )
}

// Colonnes par jour (une série : nombre d'actions), détail par type dans l'info-bulle.
export function ColonnesJours({ jours, titre }) {
  const ib = useInfoBulle(760)
  const LARGEUR = ib.largeur, HAUTEUR = 160, G = 30, D = 8, H = 10, B = 22
  const totaux = jours.map((j) => j.questions + j.exports + j.autres + j.imports)
  const max = Math.max(4, ...totaux)
  const pas = (LARGEUR - G - D) / jours.length
  const ep = Math.min(24, pas - 2)
  const y = (v) => H + (1 - v / max) * (HAUTEUR - H - B)
  const graduations = [0, Math.round(max / 2), max]
  return (
    <div ref={ib.cadre} className="relative">
      <svg width={LARGEUR} height={HAUTEUR} viewBox={`0 0 ${LARGEUR} ${HAUTEUR}`} className="block" role="group" aria-label={titre}>
        {graduations.map((g) => (
          <g key={g}><line x1={G} x2={LARGEUR - D} y1={y(g)} y2={y(g)} stroke={GRILLE} strokeWidth="1" />
            <text x={G - 6} y={y(g) + 4} textAnchor="end" fontSize="10" fill={TEXTE_PALE} className="tabular-nums">{g}</text></g>
        ))}
        {jours.map((j, i) => {
          const total = totaux[i], cx = G + i * pas + (pas - ep) / 2, h = HAUTEUR - B - y(total), rayon = Math.min(4, h / 2)
          const date = new Date(`${j.jour}T12:00:00`).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' })
          const lignes = [{ valeur: total, nom: 'actions au total', couleur: '#1E2E52' }, { valeur: j.imports, nom: 'imports' },
            { valeur: j.questions, nom: 'questions' }, { valeur: j.exports, nom: 'exports' }, { valeur: j.autres, nom: 'autres (alertes, hypothèses…)' }]
          return (
            <g key={j.jour} {...survolable(ib, lignes, date, `${date} : ${total} action(s)`)}>
              <rect x={G + i * pas} y={H} width={pas} height={HAUTEUR - H - B} fill="transparent" />
              {total > 0 && <path d={`M${cx},${HAUTEUR - B} v-${h - rayon} a${rayon},${rayon} 0 0 1 ${rayon},-${rayon} h${ep - 2 * rayon} a${rayon},${rayon} 0 0 1 ${rayon},${rayon} v${h - rayon} z`} fill="#1E2E52" />}
              {i % 5 === 0 && <text x={cx + ep / 2} y={HAUTEUR - 6} textAnchor="middle" fontSize="10" fill={TEXTE_PALE}>{date}</text>}
            </g>
          )
        })}
      </svg>
      {ib.rendu}
    </div>
  )
}

// Barre segmentée haute (une totalité découpée en parts) : part écrite dans le bloc quand elle tient, sinon info-bulle.
export function BarreSegmentee({ parts, libelle }) {
  const ib = useInfoBulle()
  const total = parts.reduce((a, p) => a + p.valeur, 0)
  if (!total) return <p className="text-[12px] text-encre-pale">Aucune décision pour l’instant.</p>
  const visibles = parts.filter((p) => p.valeur > 0)
  return (
    <div ref={ib.cadre} className="relative">
      <div className="flex h-7 gap-[2px]" role="group" aria-label={libelle}>
        {visibles.map((p) => {
          const part = p.valeur / total
          const lignes = [{ valeur: `${p.valeur} (${Math.round(part * 100)} %)`, nom: p.nom, couleur: p.couleur }]
          return (
            <div key={p.nom} {...survolable(ib, lignes, libelle, `${p.nom} : ${p.valeur}, ${Math.round(part * 100)} %`)}
              className="flex items-center rounded px-2 text-[11.5px] font-semibold text-white outline-none focus-visible:opacity-80" style={{ flexGrow: p.valeur, flexBasis: 0, background: p.couleur }}>
              {part >= 0.12 && `${Math.round(part * 100)} %`}
            </div>
          )
        })}
      </div>
      <div className="mt-2"><Legende elements={visibles.map((p) => ({ nom: `${p.nom} (${p.valeur})`, couleur: p.couleur }))} forme="rect" /></div>
      {ib.rendu}
    </div>
  )
}

// Barres horizontales d'une seule série (D-037) : une barre par ligne, nom à gauche, valeur au bout.
// Une seule série → pas de légende ; la ligne « retenue » est plus foncée et en gras (le nom la désigne aussi).
export function BarresSimples({ titre, lignes, max = 1, format = (v) => nombre(v, 3), largeurNoms = 210 }) {
  const ib = useInfoBulle(520)
  // Marge droite à la mesure de l'étiquette la plus longue : la valeur écrite au bout de la barre n'est jamais coupée.
  const DROITE = Math.max(56, ...lignes.map((l) => String(l.etiquette ?? format(l.valeur)).length * 7 + 12))
  const LARGEUR = ib.largeur, GAUCHE = Math.min(largeurNoms, LARGEUR * 0.45), PAS = 28, EP = 14
  const hauteur = lignes.length * PAS + 8
  const x = (v) => (Math.max(0, v || 0) / max) * (LARGEUR - GAUCHE - DROITE)
  return (
    <div ref={ib.cadre} className="relative">
      {titre && <p className="mb-1 text-[13px] font-semibold text-nuit">{titre}</p>}
      <svg width={LARGEUR} height={hauteur} viewBox={`0 0 ${LARGEUR} ${hauteur}`} className="block" role="group" aria-label={titre}>
        {[0, max / 2, max].map((g) => <line key={g} x1={GAUCHE + x(g)} x2={GAUCHE + x(g)} y1={0} y2={hauteur - 4} stroke={GRILLE} strokeWidth="1" />)}
        {lignes.map((l, i) => {
          const y = 4 + i * PAS, longueur = x(l.valeur), rayon = Math.min(4, longueur / 2), couleur = l.accent ? '#14213D' : '#8797B5'
          const texte = l.etiquette ?? format(l.valeur)
          return (
            <g key={l.nom} {...survolable(ib, [{ valeur: texte, nom: l.nom, couleur }], titre || l.nom, `${l.nom} : ${texte}`)}>
              <rect x={0} y={y - 4} width={LARGEUR} height={PAS} fill="transparent" />
              <text x={GAUCHE - 8} y={y + EP / 2 + 4} textAnchor="end" fontSize="11.5" fill={l.accent ? '#14213D' : '#5B6475'} fontWeight={l.accent ? 600 : 400}>{l.nom}</text>
              {longueur > 0 && <path d={`M${GAUCHE},${y} h${longueur - rayon} a${rayon},${rayon} 0 0 1 ${rayon},${rayon} v${EP - 2 * rayon} a${rayon},${rayon} 0 0 1 -${rayon},${rayon} h-${longueur - rayon} z`} fill={couleur} />}
              <text x={GAUCHE + longueur + 6} y={y + EP / 2 + 4} fontSize="11.5" fill="#14213D" fontWeight={l.accent ? 600 : 400} className="tabular-nums">{texte}</text>
            </g>
          )
        })}
      </svg>
      {ib.rendu}
    </div>
  )
}
