// Fait défiler un conteneur (et lui seul) pour rendre un élément visible, sans bouger le reste de la page.
export function defilerDans(conteneur, element, marge = 12) {
  if (!conteneur || !element) return
  // Le conteneur est positionné (relative) : offsetTop est déjà relatif à lui.
  const haut = element.offsetTop
  const bas = haut + element.offsetHeight
  if (haut < conteneur.scrollTop) conteneur.scrollTo({ top: haut - marge, behavior: 'smooth' })
  else if (bas > conteneur.scrollTop + conteneur.clientHeight) conteneur.scrollTo({ top: bas - conteneur.clientHeight + marge, behavior: 'smooth' })
}
