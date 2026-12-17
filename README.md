# KiDashly 1.1

KiDashly transforme tes favoris en page d’accueil personnalisée sur Mac. Tu organises tes liens dans un éditeur web local, puis tu choisis entre une page qui se met à jour à chaque enregistrement et un fichier HTML autonome.

[Versions sur GitHub](https://github.com/kwarezim/kidashly/releases) · [Historique des nouveautés](CHANGELOG.md) · [Licence MIT](LICENSE)

## Nouveautés de la version 1.1

- **Catégories adaptatives** : les blocs s’ajustent au contenu et remontent automatiquement dans leur colonne, avec 5 px entre les blocs.
- **[Galeries d’images](#galeries)** : dispose tes images à l’horizontale ou à la verticale et clique pour les voir en taille réelle. Les originaux sont sauvegardés avec tes données.
- **Tests en parallèle** : lance une seconde instance sur un autre port avec son propre dossier de données.
- **Icônes par URL** : KiDashly utilise les certificats de macOS si ceux de Python sont introuvables.

Tu utilises la version 1.0 ? Consulte la [procédure de migration](#migration-depuis-la-version-10) avant l’installation.

## Application de bureau macOS (1.1)

Sur Mac Apple Silicon (macOS 13 ou ultérieur), décompresse `KiDashly-1.1-macOS-arm64.zip` et place `KiDashly.app` dans Applications. Ne remplace pas l’ancien menu dans ton dossier Applications personnel. La signature est locale, sans notarisation Apple : macOS peut bloquer une copie téléchargée.

La fenêtre AppKit intègre l’éditeur via WebKit. Python est embarqué. Aucun service n’est installé au démarrage : le serveur sur le port 8767 fonctionne uniquement pendant l’utilisation de l’application. La [publication de bureau](http://127.0.0.1:8767/live) s’ouvre dans le navigateur.

Les données sont séparées dans `~/Documents/KiDashly Desktop`. Pour reprendre tes favoris, ferme l’application et copie le contenu de ta sauvegarde dans ce dossier **vide** avant de la rouvrir. Les deux installations ne se synchronisent pas.

Pour reconstruire l’archive depuis les sources avec les outils Apple et Python 3.10 : crée un environnement avec `python3 -m venv .venv`, installe `.venv/bin/python -m pip install pyinstaller==6.22.3`, puis lance `bash Release.command`. L’archive est produite dans `dist` pour l’architecture du Mac de compilation.

## Installer le menu et le serveur permanent sur macOS

Il te faut Python 3.8 ou plus récent et les outils en ligne de commande Apple. Si ces outils manquent, lance `xcode-select --install` dans Terminal.

1. Télécharge [les sources de la branche principale](https://github.com/kwarezim/kidashly/archive/refs/heads/main.zip) et décompresse-les. Si tu utilises déjà la version 1.0, suis d’abord la procédure de migration ci-dessous.
2. Ouvre Terminal dans le dossier décompressé et lance `bash Installer.command`.
3. Repère l’étoile dans la barre des menus. Elle indique si le serveur est disponible (★) ou indisponible (☆).

L’installateur compile le menu natif Swift/AppKit sur ton Mac. Le menu et le serveur Python démarrent ensuite à l’ouverture de session. Pour essayer KiDashly sans installer ces services, lance `bash Lancer.command` et garde le Terminal ouvert.

Pour tester en parallèle de l’application installée, lance `bash Lancer.command 8766` et ouvre [l’éditeur de test](http://127.0.0.1:8766/). Chaque port différent de 8765 utilise son propre dossier (`~/Documents/KiDashly-test-8766` pour cet exemple), sauf si tu définis explicitement `KIDASHLY_HOME`. Arrête le test avec Ctrl+C.

## Créer ta première page

1. Ouvre [l’éditeur](http://127.0.0.1:8765/). Crée une catégorie, puis ajoute tes premiers liens. Pour reprendre tes favoris existants, utilise **Importer Start.me / HTML** et choisis de fusionner ou de remplacer les données.
2. Déplace les favoris par glisser-déposer entre les catégories. La roue dentée de chaque cadre permet de prévisualiser neuf présentations. Pour illustrer un lien, utilise la favicon du site, une icône Iconify ou ton propre SVG.
3. Clique sur **Enregistrer**. Les données sont conservées en Markdown et la page locale est actualisée.

| Pour… | Utilise… |
| --- | --- |
| Retrouver tes favoris au démarrage du navigateur | [La page locale](http://127.0.0.1:8765/live) comme page d’accueil. Elle se recharge après chaque enregistrement tant que le serveur fonctionne. |
| Emporter une copie de ta page | **Exporter HTML** pour créer `home.html` avec les images disponibles intégrées. Relance l’export pour inclure les changements suivants. |

Le serveur écoute uniquement sur `127.0.0.1`. La page locale masque les commandes de modification, mais l’éditeur reste accessible sur le même Mac. Le téléchargement d’icônes et la consultation des sites liés peuvent nécessiter une connexion Internet.

## Galeries

Clique sur **＋ Image**, choisis une ou plusieurs images (3 Mo maximum chacune), puis sélectionne l’alignement vertical ou horizontal. La roue dentée permet de compléter ou réorganiser la galerie. Clique sur une miniature pour voir l’original.

Après **Enregistrer**, les fichiers sont dans le sous-dossier `images` du dossier de données. Les catégories Markdown y font référence par nom de fichier. Sauvegarde et restaure le dossier de données entier, images comprises. Les images identiques partagent un fichier ; retirer une image du bloc ne supprime pas le fichier. L’export HTML reste autonome.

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
