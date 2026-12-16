# Portfolio BTS SIO — Maxime Maréchal

Portfolio statique en français pour présenter les projets, les compétences techniques et une veille informatique sourcée. Le site ne nécessite ni framework, ni compilation, ni dépendance npm.

La typographie Manrope est servie localement depuis `assets/fonts/` (licence SIL Open Font License incluse). Les vignettes de technologies dans la section compétences ouvrent leurs documentations officielles.

## Prévisualisation locale

La veille charge `news.json` : lancer un serveur statique depuis ce dossier plutôt que d’ouvrir directement `index.html`, par exemple :

```powershell
python -m http.server 8000
```

Puis ouvrir <http://localhost:8000>.

## Veille informatique

Les articles sont récupérés depuis les flux RSS du CERT-FR, du GitHub Changelog et de la CNIL. Le workflow GitHub Actions `.github/workflows/update-news.yml` les actualise chaque jour à 05:15 UTC et publie le nouveau `news.json` sur `main`. Il peut aussi être lancé manuellement depuis l’onglet **Actions**. Le navigateur signale si la dernière édition a plus de 36 heures ou si le fichier est indisponible.

## Publication sur GitHub Pages

1. Dans les paramètres du dépôt `MaximeMarechal22.github.io`, ouvrir **Pages**.
2. Choisir **Deploy from a branch**, la branche `main` et le dossier `/ (root)`.
3. Enregistrer et attendre la fin du déploiement.

Le site sera publié à l'adresse <https://maximemarechal22.github.io/>.

## Personnalisation

- Relire chaque fiche et préciser les tâches que tu as personnellement réalisées, notamment pour les travaux en équipe et les projets encore en cours.
- Ajouter des projets ou adapter les catégories dans `index.html`.
- Modifier les sources, catégories et conseils de veille dans `scripts/update-news.py` ; les titres, résumés et dates sont récupérés automatiquement depuis les flux officiels.
- Ajouter un moyen de contact public si tu souhaites en afficher un.

Les fiches reprennent les informations disponibles sur le profil GitHub et les dépôts du compte. Aucun jeton, mot de passe ou fichier de configuration n'est nécessaire au site.
