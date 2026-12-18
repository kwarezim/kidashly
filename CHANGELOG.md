# Historique des versions de KiDashly

## 2.0 — 18 décembre 2026

### Espaces de travail

- Cinq [tableaux indépendants](README.md#espaces-de-travail) sont proposés. Chaque espace possède ses favoris, ses réglages, sa médiathèque, sa connexion Google, ses flux RSS et son export.
- Création, modification du nom et de l’emoji, réorganisation et navigation dans l’éditeur et la vue Live. La corbeille permet de restaurer un espace supprimé. Le dernier espace est protégé.
- À la mise à jour, les données existantes restent dans Personnel.

### Lecteur RSS et blocs

- [Abonnements RSS, Atom et JSON Feed](RSS.md), découverte des flux d’un site, dossiers, import et export OPML.
- Six présentations avec aperçu, hauteur réglable, miniatures adaptées au texte et premier lot configurable. Le défilement charge ensuite 10 non lus à la fois.
- Lecteur à trois panneaux, recherche plein texte, recherches enregistrées, règles, favoris, annotations, étiquettes et actions groupées avec annulation.
- Le bouton ↗ ouvre l’article original. La coche ✓ marque les articles chargés comme lus et ✓✓ traite tout le bloc, sans limite de pagination.
- Correction de la vue Live : les deux coches restent visibles sans survol, même sur les tableaux déjà publiés.

### Données et application macOS

- Base SQLite par espace, sauvegarde et restauration locales, durée de conservation réglable et images distantes désactivées par défaut.
- Actualisation en arrière-plan, notifications facultatives et option pour rester actif dans la barre des menus après fermeture de la fenêtre.
- L’export HTML autonome conserve un instantané daté des articles, sans dépendre du serveur.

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
