# Historique des versions de KiDashly

## 1.2 — 18 décembre 2026

### Nouveautés

- Bloc Google Agenda en lecture seule : authentification OAuth dans le navigateur, autorisations dans le trousseau macOS, sélection de plusieurs calendriers, vues mois/semaine/liste et actualisation toutes les cinq minutes. [Configuration Google Cloud](README.md#google-agenda-privé-sur-mac) nécessaire. Les événements ne sont pas inclus dans l’export autonome.

- Nouveau bloc HTML avec aperçu, couleur, largeur en colonnes et intégration d’iframes HTTPS (par exemple Google Agenda). La hauteur des cadres suit leurs proportions ou une valeur personnalisée en pixels.

- La médiathèque recense les images des galeries, les icônes intégrées aux favoris et les SVG du cache Iconify. Elle affiche les usages et permet de remplacer un média partout ou de supprimer ses fichiers inutilisés après confirmation.

### Correctifs

- Le serveur et la fenêtre macOS autorisent les intégrations HTTPS. Un lien permet d’ouvrir le contenu dans le navigateur et un message signale les blocages dus à la politique de sécurité du serveur.

## 1.1 — 17 décembre 2026

### Nouveautés

- Nouvelle application de bureau macOS avec fenêtre AppKit, éditeur intégré via WebKit et serveur Python embarqué. Elle fonctionne indépendamment du menu permanent, sur le port 8767, avec ses propres données.

- Les catégories adaptent leur hauteur au contenu et remontent dans leurs colonnes, avec 5 px d’espacement horizontal et vertical. La disposition se recalcule après une recherche, un repli ou un redimensionnement de la fenêtre.
- Les [galeries](README.md#galeries) acceptent plusieurs images, en ligne ou en colonne. Tu peux modifier leur ordre, les retirer et ouvrir chaque original dans une fenêtre intégrée.
- Les images des galeries sont enregistrées dans le sous-dossier `images` des données, sans dupliquer les fichiers identiques. L’export HTML reste autonome.
- Le lanceur accepte un port personnalisé pour tester KiDashly en parallèle de l’installation principale, avec des données séparées par défaut.

### Correctif

- Si Python ne trouve pas son magasin de certificats, KiDashly utilise les certificats système de macOS pour télécharger les icônes par HTTPS sans désactiver la vérification SSL.

### Migration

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
