# KiDashly 2.0 — Guide RSS

## Premier tableau de veille

1. Choisis l’espace de travail avant d’ajouter une source. Ouvre **Lecteur RSS → Sources → ＋ Source**. Colle une adresse de flux ou celle d’un site qui déclare ses flux. Vérifie les titres proposés, puis enregistre. Pour importer plusieurs abonnements, utilise **Importer OPML**.
2. Classe les abonnements dans des dossiers, par exemple `Tech/Apple`. Dans l’éditeur, choisis **＋ Flux RSS**, sélectionne les sources ou dossiers et examine l’aperçu. Sans sélection, le bloc suit toutes les sources de cet espace.
3. Choisis une liste compacte ou détaillée, des cartes, un magazine, une galerie ou un bandeau. Ajuste le titre, la couleur, le nombre d’articles et la hauteur. Enregistre le tableau pour mettre à jour la page live.
4. Ouvre un article puis vérifie son état dans un deuxième bloc utilisant la même source. L’état est commun aux blocs, pas aux autres espaces. Les actions groupées proposent une annulation immédiate.
5. Pour garder un article parmi tes liens, utilise le menu des actions ou fais glisser l’article du bloc vers une catégorie de favoris dans l’éditeur. Pour suivre un site déjà enregistré, utilise l’action RSS du favori.

## Défilement dans un bloc

Dans ⚙, règle **Articles au premier affichage** et **Hauteur max. de la liste** (400 px par défaut). Dans **Options d’affichage**, active **Défilement interne** et **Non lus seulement** pour une liste de lecture. En bas du bloc, 10 non lus supplémentaires sont chargés, ou le reste s’il y en a moins. Si la liste est trop courte pour défiler, utilise **10 non lus suivants**. Le bandeau conserve son défilement horizontal.

Dans l’en-tête du bloc, **✓** marque comme lus les articles déjà chargés, même hors de la zone visible. **✓✓** marque comme lus tous les articles correspondant aux sources et filtres du bloc, même ceux qui ne sont pas encore chargés. Les deux actions peuvent être annulées immédiatement. L’état de lecture est partagé entre les blocs du même espace.

Pour afficher les photos fournies par les flux, active **Images** dans le bloc et autorise les images distantes dans **Confidentialité et images**. Le réglage des miniatures détermine leur largeur ; leur hauteur suit le texte et les photos sont recadrées sans déformation. Enregistre à nouveau le tableau pour actualiser les styles d’une page live créée avec une version antérieure.

## Lecture, recherche et automatisation

Dans le lecteur, redimensionne les panneaux à leur séparation. **Aa** règle la typographie. **?** affiche les raccourcis : J/K pour naviguer, N pour le prochain non lu, M pour changer l’état de lecture, S pour les favoris, L pour plus tard, / pour chercher. Les raccourcis ne s’appliquent pas pendant la saisie.

Exemple : `("machine learning" OR ChatGPT) AND Apple NOT publicité`. Combine la recherche avec les filtres, puis enregistre-la pour la retrouver dans la navigation ou l’utiliser dans un bloc. Dans **Règles**, teste les conditions sur les articles présents avant d’activer des actions sur les nouvelles entrées. Les expressions régulières sont volontairement limitées.

Le texte fourni par le flux reste consultable localement. Un flux tronqué peut nécessiter l’ouverture de l’original. Le chargement du texte public est une tentative à la demande, sans connexion à un compte ni contournement des restrictions. Les images et favicons distants sont désactivés par défaut. Les activer expose ton adresse IP aux hébergeurs. Le bouton audio télécharge sur demande un fichier compatible de 50 Mo maximum, sans diffusion en continu.

## Actualisation et notifications

Par défaut, l’intervalle est de 30 minutes. Si plusieurs blocs suivent le même flux, le plus court intervalle automatique demandé est utilisé. Une source réglée sur manuel reste manuelle. Le cache HTTP et les délais après erreur peuvent retarder une requête. Le serveur vérifie les échéances chaque minute.

Autorise les notifications dans les préférences RSS et dans macOS ou le navigateur. Active-les dans les blocs concernés ou crée une règle. Laisse la sélection de sources vide dans un bloc pour suivre toutes les sources. Les alertes concernent les nouveautés après la première synchronisation. Elles sont regroupées ; le résumé quotidien est un décompte, pas une synthèse IA. Réception via l’éditeur de l’espace ouvert, soumise à l’activité de la vue et aux permissions système. L’option macOS de maintien en activité garde le serveur lancé quand la fenêtre est fermée. Quitter l’application arrête ce serveur.

## Données et sauvegardes

L’application native utilise par défaut `~/Documents/KiDashly Desktop/`, le serveur classique sur le port 8765 utilise `~/Documents/KiDashly/`. Personnel utilise la racine ; les autres espaces utilisent `workspaces/<identifiant>/`. Chaque espace contient sa propre base **rss.sqlite3** et éventuellement un cache **rss-images/**.

- **Sauvegarder la base** crée **rss.backup** dans le même espace. La restauration remplace les données RSS courantes, pas la disposition des blocs. Pour une sauvegarde complète, quitte l’application et copie tout le dossier de données sur un autre support.
- OPML transporte les abonnements et dossiers, pas les articles ni les notes. Ne partage pas un export contenant des URL de flux privées.
- Conservation initiale : 90 jours. Les favoris, articles à lire plus tard et notes sont protégés du nettoyage automatique. Vider le cache ne supprime pas les articles.
- La page live interroge le serveur local. L’export HTML autonome conserve une liste datée de liens, sans synchronisation ni lecteur interactif.

## Architecture et validation

Le serveur expose les opérations sous le préfixe local de chaque espace. Le paquet Python **rss** sépare réseau, analyse des formats, OPML, abonnements, planification, stockage SQLite et index FTS5, recherche, règles, notifications et service. **reader.js** et **reader.css** portent l’interface commune. Les requêtes RSS sont limitées aux adresses publiques et contrôlées à chaque redirection. Le HTML distant est converti en texte et liens, sans exécuter de script.

Tests depuis la racine : `.venv/bin/python -m unittest test_rss test_google_agenda`, puis `node test_rss_export.js`. Pour un essai séparé : `.venv/bin/python server.py 18817`, puis ouvrir http://127.0.0.1:18817/. Sans variable KIDASHLY_HOME, ce port utilise un dossier de test distinct.

**Limites de la version 2.0 :** pas de synchronisation cloud, de traduction ou résumé Ollama, de boîte de réception de newsletters, de surveillance générique de pages, de recommandations par similarité, de surlignage de passages ni d’export PDF dédié. Les médias vidéo s’ouvrent via leurs liens. L’association automatique permanente entre catégorie de favoris et flux et les compteurs par favori restent à développer. Ces extensions ne sont pas nécessaires au lecteur local.
