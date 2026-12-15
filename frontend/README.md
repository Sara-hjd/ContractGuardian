# Interface de ContractGuardian (F6)

Application React (Vite) : importer un contrat PDF, lire ses clauses (F2), poser des questions (F5),
voir les points à vérifier entre clauses (F3, **expérimental**) et tester une hypothèse (F4).
Chaque passage cité affiche sa page et ses positions. Un bandeau rappelle en permanence que l'outil
**ne donne pas d'avis juridique**.

```bash
cd frontend
npm install          # une seule fois
npm run dev          # http://localhost:5173 (l'API doit tourner sur le port 8000)
```

Les appels `/api/...` sont relayés vers l'API FastAPI par le serveur de Vite (`vite.config.js`).
Code : `src/App.jsx` (connexion, puis espace selon le rôle), écrans dans `src/ecrans/`, tableau de bord
administrateur dans `src/ecrans/admin/`, composants communs dans `src/components/` ; thème : `tailwind.config.js`.

## Sessions par rôle (D-036)

L'interface s'ouvre sur l'écran de connexion. **Analyste** : ses contrats ; **relecteur** : contrats de l'équipe,
valide ou rejette ; **administrateur** : tableau de bord (qualité, gel, utilisation, comptes, journal et santé).
L'interface masque ce qu'un rôle ne peut pas faire, mais c'est l'API qui applique les droits.

## Tests et captures

Prérequis : API (port 8000) et interface (`npx vite --port 5174`) lancées ; comptes de démonstration créés
(`creer_comptes demo`) ; mots de passe lus dans le `.env` de la racine par `e2e/comptes.mjs`.

```bash
npm run lint && npm run build
npm run test:e2e     # 9 tests : clauses, document, abstention, connexion refusée, 3 rôles, déconnexion, session perdue
npm run captures     # captures de chaque écran → docs/captures/ (gardé en local)
```
