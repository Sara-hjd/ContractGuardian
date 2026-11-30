// Thème de l'interface (direction A « sobre et institutionnelle », D-035).
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        nuit: { DEFAULT: '#14213D', 700: '#1E2E52', 50: '#EEF1F6' },
        parchemin: { DEFAULT: '#F6F4EF', 200: '#EBE7DD' },
        or: { DEFAULT: '#B08D57', 600: '#96753F', 100: '#F3EBDD' },
        encre: { DEFAULT: '#14213D', doux: '#5B6475', pale: '#8A91A0' },
        trait: '#DDD8CC',
        // Une couleur fixe par famille de clauses (même ordre partout).
        duree: '#3159A3', resiliation: '#9B2C2C', responsabilite: '#B7791F', confidentialite: '#227B50',
      },
      fontFamily: {
        titre: ['"Source Serif 4"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      borderRadius: { DEFAULT: '4px' },
    },
  },
  plugins: [],
}
