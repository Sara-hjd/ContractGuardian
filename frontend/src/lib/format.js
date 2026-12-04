// Mise en forme des données pour l'affichage.

// Nom lisible d'un contrat à partir du nom de fichier importé (« cp04_qtimaging_nxc_distribution_v1_2024 »).
const SOCIETES = { qtimaging: 'QT Imaging', nxc: 'NXC', krispykreme: 'Krispy Kreme', bakemark: 'BakeMark', canon: 'Canon',
  somalogic: 'SomaLogic', agilent: 'Agilent', greenidge: 'Greenidge', infinitereality: 'Infinite Reality', honest: 'Honest Company',
  ontex: 'Ontex', trxade: 'Trxade', eos: 'Eos Energy', tetra: 'TETRA', avita: 'AVITA', stedical: 'Stedical' }
const TYPES = { distribution: 'Distribution', supply: 'Fourniture', msa: 'Prestation de services', manufacturing: 'Fabrication',
  mutual: 'Confidentialité', nda: 'Confidentialité' }

export function nomLisible(titre) {
  const brut = titre.replace(/^cp\d+_/, '')
  const mots = brut.split(/[_\s]+/)
  const societes = mots.filter((m) => SOCIETES[m.toLowerCase()]).map((m) => SOCIETES[m.toLowerCase()])
  const type = mots.map((m) => TYPES[m.toLowerCase()]).find(Boolean)
  const version = mots.find((m) => /^v\d$/i.test(m))
  if (societes.length && type) return `${societes.join(' — ')} · ${type}${version ? ` (${version.toUpperCase()})` : ''}`
  return brut.replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim()
}

export const dateCourte = (iso) => new Date(iso).toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
export const pourcent = (x) => (x == null ? '—' : `${Math.round(x * 100)} %`)
export const extrait = (texte, n = 140) => {
  const t = (texte || '').replace(/\s+/g, ' ').trim()
  return t.length > n ? `${t.slice(0, n)}…` : t
}
