// Différence mot à mot entre deux textes (plus longue sous-suite commune) : pour surligner une modification.
export function diffMots(a, b) {
  // Les retours à la ligne du PDF ne sont pas des changements : espaces normalisés avant la comparaison.
  a = a.replace(/\s+/g, ' ').trim()
  b = b.replace(/\s+/g, ' ').trim()
  const x = a.split(/( )/).filter(Boolean)
  const y = b.split(/( )/).filter(Boolean)
  if (x.length * y.length > 2_000_000) return { gauche: [{ t: a, op: 'egal' }], droite: [{ t: b, op: 'egal' }] }
  const L = Array.from({ length: x.length + 1 }, () => new Uint16Array(y.length + 1))
  for (let i = x.length - 1; i >= 0; i--) for (let j = y.length - 1; j >= 0; j--) L[i][j] = x[i] === y[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1])
  const gauche = [], droite = []
  let i = 0, j = 0
  while (i < x.length && j < y.length) {
    if (x[i] === y[j]) { gauche.push({ t: x[i], op: 'egal' }); droite.push({ t: y[j], op: 'egal' }); i++; j++ }
    else if (L[i + 1][j] >= L[i][j + 1]) gauche.push({ t: x[i++], op: 'retire' })
    else droite.push({ t: y[j++], op: 'ajoute' })
  }
  while (i < x.length) gauche.push({ t: x[i++], op: 'retire' })
  while (j < y.length) droite.push({ t: y[j++], op: 'ajoute' })
  return { gauche, droite }
}
