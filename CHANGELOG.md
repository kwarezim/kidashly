# Historique des versions de KiDashly

## À paraître

- L’application, les services macOS et les dossiers de données et de journaux utilisent désormais le nom KiDashly. Pour reprendre une installation 1.0, consulte la [procédure de migration](README.md#migration-depuis-la-version-10).

## [1.0](https://github.com/kwarezim/kidashly/releases/tag/v1.0) — 17 décembre 2026

Première version publiée de KiDashly.

### Organisation des favoris

- Création de catégories et de favoris avec nom, adresse, commentaire et icône.
- Réorganisation par glisser-déposer au sein d’une catégorie ou entre plusieurs cadres.
- Import de favoris Start.me et HTML avec fusion ou remplacement et détection des URL en double dans chaque catégorie.
- Enregistrement local des liens, de leur ordre et des préférences de présentation en Markdown.

### Personnalisation

- Neuf présentations par cadre avec aperçu immédiat et possibilité de replier les catégories.
- Recherche dans les collections Iconify, import de SVG et récupération des favicons directement auprès des sites.
- Génération d’une initiale colorée pour les favoris sans image.

### Page d’accueil

- Publication locale en lecture seule à chaque enregistrement, avec rechargement automatique, recherche et cadres repliables.
- Export d’un fichier HTML autonome avec les images disponibles intégrées.

### Intégration macOS

- Menu natif dans la barre des menus pour consulter l’état du serveur et le piloter.
- Démarrage automatique à l’ouverture de session et relance du serveur après un arrêt inattendu.
- Installation et désinstallation pour l’utilisateur courant, avec conservation des données.
