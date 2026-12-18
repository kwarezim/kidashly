# KiDashly 2.0

KiDashly transforme tes favoris en page d’accueil personnalisée sur Mac. Tu organises tes liens dans un éditeur web local, puis tu choisis entre une page qui se met à jour à chaque enregistrement et un fichier HTML autonome.

[Versions sur GitHub](https://github.com/kwarezim/kidashly/releases) · [Historique des nouveautés](CHANGELOG.md) · [Licence MIT](LICENSE)

## Nouveautés de la version 2.0 — 18 décembre 2026

- Organise plusieurs [espaces de travail](#espaces-de-travail) indépendants. Modifie leur nom, change leur ordre et restaure un espace supprimé.
- Ajoute un bloc **＋ Flux RSS** ou ouvre **Lecteur RSS**. Les blocs d’un même espace partagent les abonnements, les articles, les notes et les états de lecture.
- Choisis parmi six présentations, règle la hauteur du bloc et le nombre initial d’articles. En bas de la liste, 10 non lus supplémentaires se chargent automatiquement.
- Dans l’éditeur et la vue Live, **✓** marque les articles chargés comme lus, **✓✓** traite tout le bloc et **↗** ouvre l’article original. Les deux actions de lecture peuvent être annulées.
- Importe tes abonnements RSS, Atom et JSON Feed avec OPML, organise-les par dossier et crée des règles ou des recherches enregistrées. Le [guide du lecteur RSS](RSS.md) détaille les notifications, la confidentialité et les sauvegardes.

### Mise à jour vers la version 2.0

Enregistre tes modifications puis quitte KiDashly avec **⌘Q**. Sauvegarde le dossier `~/Documents/KiDashly Desktop` et remplace uniquement l’application par celle de [l’archive macOS](#application-de-bureau-macos-20). Tes données existantes restent dans **Personnel**. Actualise les pages Live ouvertes pour afficher les nouvelles commandes RSS.

## Nouveautés de la version 1.2

- **[Médiathèque](#médiathèque)** : retrouve les images et icônes utilisées, remplace-les partout ou supprime les fichiers inutilisés.
- **[Blocs HTML](#blocs-html-et-calendriers)** : intègre une iframe HTTPS, prévisualise son contenu et règle ses dimensions.
- **[Google Agenda](#google-agenda-privé-sur-mac)** : affiche plusieurs calendriers privés en lecture seule, au mois, à la semaine ou en liste. La connexion nécessite un client OAuth Google Cloud.

## Nouveautés de la version 1.1

- **Catégories adaptatives** : les blocs s’ajustent au contenu et remontent automatiquement dans leur colonne, avec 5 px entre les blocs.
- **[Galeries d’images](#galeries)** : dispose tes images à l’horizontale ou à la verticale et clique pour les voir en taille réelle. Les originaux sont sauvegardés avec tes données.
- **Tests en parallèle** : lance une seconde instance sur un autre port avec son propre dossier de données.
- **Icônes par URL** : KiDashly utilise les certificats de macOS si ceux de Python sont introuvables.

Tu utilises la version 1.0 ? Consulte la [procédure de migration](#migration-depuis-la-version-10) avant l’installation.

## Application de bureau macOS (2.0)

Sur Mac Apple Silicon (macOS 13 ou ultérieur), décompresse `KiDashly-2.0-macOS-arm64.zip` et place `KiDashly.app` dans Applications. Ne remplace pas l’ancien menu dans ton dossier Applications personnel. La signature est locale, sans notarisation Apple : macOS peut bloquer une copie téléchargée.

La fenêtre AppKit intègre l’éditeur via WebKit. Python est embarqué. Aucun service n’est installé au démarrage. Pour continuer à actualiser les flux après fermeture de la fenêtre, active le maintien dans la barre des menus. **⌘Q** arrête le serveur local. La [vue Live](http://127.0.0.1:8767/live) s’ouvre dans le navigateur.

Les données sont séparées dans `~/Documents/KiDashly Desktop`. Pour reprendre tes favoris, ferme l’application et copie le contenu de ta sauvegarde dans ce dossier **vide** avant de la rouvrir. Les deux installations ne se synchronisent pas.

Pour reconstruire l’archive depuis les sources avec les outils Apple et Python 3.10 : crée un environnement avec `python3 -m venv .venv`, installe `.venv/bin/python -m pip install pyinstaller==6.22.3`, puis lance `bash Release.command`. L’archive est produite dans `dist` pour l’architecture du Mac de compilation.

## Installer le menu et le serveur permanent sur macOS

Il te faut Python 3.8 ou plus récent et les outils en ligne de commande Apple. Si ces outils manquent, lance `xcode-select --install` dans Terminal.

1. Télécharge [les sources de la branche principale](https://github.com/kwarezim/kidashly/archive/refs/heads/main.zip) et décompresse-les. Si tu utilises déjà la version 1.0, suis d’abord la procédure de migration ci-dessous.
2. Ouvre Terminal dans le dossier décompressé et lance `bash Installer.command`.
3. Repère l’étoile dans la barre des menus. Elle indique si le serveur est disponible (★) ou indisponible (☆).

L’installateur compile le menu natif Swift/AppKit sur ton Mac. Le menu et le serveur Python démarrent ensuite à l’ouverture de session. Pour essayer KiDashly sans installer ces services, lance `bash Lancer.command` et garde le Terminal ouvert.

Pour tester en parallèle de l’application installée, lance `bash Lancer.command 8766` et ouvre [l’éditeur de test](http://127.0.0.1:8766/). Chaque port différent de 8765 utilise son propre dossier (`~/Documents/KiDashly-test-8766` pour cet exemple), sauf si tu définis explicitement `KIDASHLY_HOME`. Arrête le test avec Ctrl+C.

## Espaces de travail

La barre d’espaces donne accès à **🏠 Personnel**, **💼 Travail**, **💻 Développement**, **🤖 Intelligence artificielle** et **🎬 Multimédia**. Le tableau existant reste dans Personnel, sans déplacement de fichiers. Les modèles ne s’affichent que dans les espaces qui n’ont jamais été enregistrés.

Clique sur **＋ Espace** pour créer un tableau vide. Dans **Gérer les espaces**, modifie les noms et emojis, utilise **↑** et **↓** pour changer l’ordre ou clique sur **Supprimer** pour placer un tableau dans la corbeille. **Valider** applique les modifications dans l’éditeur et sur la page live. **Annuler** les abandonne.

Pour retrouver un tableau supprimé, ouvre **Gérer les espaces → Corbeille**, clique sur **Restaurer**, puis **Valider**. Les données, exports et autorisations restent sur le Mac. La suppression ne libère donc pas d’espace disque. Au moins un tableau doit rester actif. Si tu supprimes le tableau ouvert, KiDashly affiche le premier espace restant.

**Enregistrer** publie uniquement le tableau actif. Avant de changer d’espace, tu peux enregistrer tes modifications, les abandonner ou annuler le changement.

Chaque espace a sa propre adresse dans l’éditeur et sur la page live. Tu peux donc ouvrir deux tableaux dans deux onglets. La page live permet de passer d’un espace à l’autre ; chaque export HTML ne contient que le tableau sélectionné. Les espaces organisent les données, mais ne constituent pas des comptes protégés par mot de passe.

Les autres tableaux sont enregistrés dans `workspaces/<identifiant>/` avec leurs catégories, apparence, médias, catalogues et publications. Sauvegarde le dossier de données entier, y compris `workspaces.json` dès sa création. Les autorisations Google sont distinctes par espace et restent dans le trousseau du Mac.

## Créer ta première page

1. Ouvre [l’éditeur](http://127.0.0.1:8765/). Crée une catégorie, puis ajoute tes premiers liens. Pour reprendre tes favoris existants, utilise **Importer Start.me / HTML** et choisis de fusionner ou de remplacer les données.
2. Déplace les favoris par glisser-déposer entre les catégories. La roue dentée de chaque cadre permet de prévisualiser neuf présentations. Pour illustrer un lien, utilise la favicon du site, une icône Iconify ou ton propre SVG.
3. Clique sur **Enregistrer**. Les données sont conservées en Markdown et la page locale est actualisée.

| Pour… | Utilise… |
| --- | --- |
| Retrouver tes favoris au démarrage du navigateur | [La page locale](http://127.0.0.1:8765/live) comme page d’accueil. Elle se recharge après chaque enregistrement tant que le serveur fonctionne. |
| Emporter une copie de ta page | **Exporter HTML** pour créer `home.html` avec les images disponibles intégrées. Relance l’export pour inclure les changements suivants. |

Le serveur écoute uniquement sur `127.0.0.1`. La page locale masque les commandes de modification, mais l’éditeur reste accessible sur le même Mac. Le téléchargement d’icônes et la consultation des sites liés peuvent nécessiter une connexion Internet.

## Google Agenda privé sur Mac

Utilise **＋ Google Agenda** plutôt qu’une iframe pour ton calendrier familial. Le bloc lit les événements avec l’API Google Calendar, sans rendre l’agenda public. Un seul compte est connecté par espace.

### Configuration initiale

1. Dans [Google Cloud](https://console.cloud.google.com/), crée ou choisis un projet et [active Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com).
2. Dans [Google Auth Platform](https://console.cloud.google.com/auth/overview), configure le nom de l’application et les adresses de contact. Pour un compte personnel, choisis une audience externe. En mode test, ajoute ton adresse Google aux utilisateurs tests.
3. Dans **Accès aux données**, ajoute les deux [autorisations de lecture](https://developers.google.com/workspace/calendar/api/auth) : `https://www.googleapis.com/auth/calendar.calendarlist.readonly` et `https://www.googleapis.com/auth/calendar.events.readonly`.
4. Dans [Clients](https://console.cloud.google.com/auth/clients), crée un client OAuth **Application de bureau** (pas « Application Web »). Télécharge son JSON et garde-le privé. Aucune adresse de redirection n’est à saisir.
5. Dans KiDashly, clique sur **＋ Google Agenda**, sélectionne le JSON puis **Se connecter avec Google**. Dans le navigateur du même Mac, choisis le compte ayant accès aux calendriers souhaités et accorde les deux autorisations. Laisse KiDashly ouvert et reviens au formulaire après confirmation.
6. Coche les agendas, règle le nom, la couleur, la largeur, la hauteur maximale et la vue par défaut. Clique sur **Valider**, puis **Enregistrer**. Si tu avais un bloc iframe, retire-le après avoir vérifié le nouveau bloc.

### Fonctionnement et confidentialité

Les vues mois, semaine et liste (30 jours) utilisent le fuseau du Mac. Les couleurs des événements distinguent les agendas. La mise à jour est automatique toutes les cinq minutes ou manuelle avec ↻. L’éditeur et la page live nécessitent le serveur et Internet. Toute personne ayant accès à ces pages locales sur ce Mac peut consulter les événements. L’export autonome ne contient qu’un lien vers Google Agenda pour ce bloc.

Les réglages et identifiants des agendas sont sauvegardés en Markdown. Les événements ne sont pas enregistrés sur disque par KiDashly. Le secret client et le jeton de renouvellement sont conservés dans le trousseau macOS, pas dans les sauvegardes. Une restauration sur un autre Mac nécessite une nouvelle connexion.

Dans les réglages du bloc, **Reconnecter** renouvelle le consentement et **Déconnecter** efface l’autorisation locale de tous les blocs de cet espace. Pour révoquer également l’accès chez Google, consulte [les connexions de ton compte](https://myaccount.google.com/connections). Pour un projet externe en mode test, [Google limite le jeton de renouvellement à sept jours](https://developers.google.com/identity/protocols/oauth2#expiration) pour ces autorisations.

## Blocs HTML et calendriers

Clique sur **＋ HTML**, donne un nom au bloc et colle le code d’intégration fourni par le site. Pour Google Agenda, utilise l’iframe de la rubrique « Intégrer l’agenda ». Choisis la couleur et la largeur en colonnes, puis clique sur **Actualiser l’aperçu**, **Valider** et **Enregistrer**. La roue dentée permet de modifier ces réglages.

Le texte détermine sa propre hauteur. Chaque iframe remplit la largeur disponible et conserve par défaut les proportions indiquées dans son code (800 × 600 par défaut). Pour garder un calendrier lisible dans une colonne étroite, saisis une hauteur en pixels. Efface cette valeur pour revenir en mode automatique.

Le bloc accepte du HTML de présentation (titres, texte, listes, tableaux), des liens, des images et des iframes HTTPS. Les scripts collés, gestionnaires d’événements et attributs non pris en charge sont ignorés. Les contenus distants nécessitent une connexion, même après export. Certains sites bloquent l’intégration ou nécessitent une session ouverte. L’adresse de l’iframe figure dans les sauvegardes et l’export : vérifie-la avant de les partager.

## Galeries

Clique sur **＋ Image**, choisis une ou plusieurs images (3 Mo maximum chacune), puis sélectionne l’alignement vertical ou horizontal. La roue dentée permet de compléter ou réorganiser la galerie. Clique sur une miniature pour voir l’original.

Après **Enregistrer**, les fichiers sont dans le sous-dossier `images` du dossier de données. Les catégories Markdown y font référence par nom de fichier. Sauvegarde et restaure le dossier de données entier, images comprises. Les images identiques partagent un fichier ; retirer une image du bloc ne supprime pas le fichier. L’export HTML reste autonome.

## Médiathèque

Dans l’éditeur, clique sur **Médiathèque** pour consulter les médias enregistrés. La recherche porte sur les fichiers, les catégories et les favoris. Les copies identiques sont regroupées. Les catalogues JSON complets et les initiales générées automatiquement ne sont pas inclus.

- **Remplacer** change toutes les utilisations du média dans l’éditeur. Pour ne modifier qu’un emplacement, utilise le formulaire du favori ou de la galerie. Clique ensuite sur **Enregistrer**.
- **Inutilisés** affiche les fichiers des galeries et du cache Iconify sans référence dans les données enregistrées ni dans l’éditeur ouvert. **Supprimer** efface définitivement les fichiers indiqués après confirmation. Les icônes uniquement intégrées au Markdown n’ont pas de fichier séparé à nettoyer.

Les exports HTML existants conservent leurs propres copies. Relance l’export pour actualiser ces pages.

## Données et maintenance

Le code du serveur est installé dans `~/Library/Application Support/KiDashly`.

- Sauvegarde `~/Documents/KiDashly` avant une mise à jour ou un import avec remplacement.
- Pour rouvrir le menu, lance `~/Applications/KiDashly.app`. Quitter le menu laisse le serveur actif.
- En cas de problème, consulte `~/Library/Logs/KiDashly` et la [notice d’installation](LISEZ-MOI-V6.txt).
- Pour mettre à jour l’application, relance `bash Installer.command` depuis la nouvelle archive. Pour la désinstaller, lance `bash Desinstaller.command`. Les données et les journaux sont conservés.

## Migration depuis la version 1.0

La version 1.1 adopte le nom KiDashly pour l’application, les services macOS et les dossiers. Les anciens dossiers ne sont pas déplacés automatiquement.

1. Sauvegarde le dossier de données de la version 1.0 dans Documents. Si le serveur tourne dans Terminal, arrête-le avec Ctrl+C. Pour une installation native, lance `bash Desinstaller.command` **depuis les sources de la version 1.0** pour retirer les anciens services sans effacer tes données.
2. Dans Finder, renomme l’ancien dossier de données en `KiDashly` dans Documents. Pour conserver l’historique des journaux au même endroit, fais de même dans `~/Library/Logs`. Si un dossier KiDashly existe déjà, sauvegarde les deux dossiers et compare leur contenu avant toute fusion.
3. Lance `bash Installer.command` depuis les nouvelles sources. Vérifie tes catégories dans l’éditeur, puis enregistre pour régénérer la page locale. Si ton navigateur utilise le fichier exporté, actualise son chemin vers `~/Documents/KiDashly/home.html`.

Pour un lancement personnalisé, les variables du serveur sont désormais `KIDASHLY_HOME` (dossier de données) et `KIDASHLY_NO_BROWSER` (désactivation de l’ouverture automatique).
