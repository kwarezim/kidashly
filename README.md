# KiDashly

KiDashly transforme tes favoris en page d’accueil personnalisée sur Mac. Tu organises tes liens dans un éditeur web local, puis tu choisis entre une page qui se met à jour à chaque enregistrement et un fichier HTML autonome.

[Versions sur GitHub](https://github.com/kwarezim/kidashly/releases) · [Historique des nouveautés](CHANGELOG.md) · [Licence MIT](LICENSE)

## Installer sur macOS

Il te faut Python 3.8 ou plus récent et les outils en ligne de commande Apple. Si ces outils manquent, lance `xcode-select --install` dans Terminal.

1. Télécharge l’archive **Source code (zip)** depuis les versions sur GitHub et décompresse-la.
2. Ouvre Terminal dans le dossier décompressé et lance `bash Installer.command`.
3. Repère l’étoile dans la barre des menus. Elle indique si le serveur est disponible (★) ou indisponible (☆).

L’installateur compile le menu natif Swift/AppKit sur ton Mac. Le menu et le serveur Python démarrent ensuite à l’ouverture de session. Pour essayer KiDashly sans installer ces services, lance `bash Lancer.command` et garde le Terminal ouvert.

## Créer ta première page

1. Ouvre [l’éditeur](http://127.0.0.1:8765/). Crée une catégorie, puis ajoute tes premiers liens. Pour reprendre tes favoris existants, utilise **Importer Start.me / HTML** et choisis de fusionner ou de remplacer les données.
2. Déplace les favoris par glisser-déposer entre les catégories. La roue dentée de chaque cadre permet de prévisualiser neuf présentations. Pour illustrer un lien, utilise la favicon du site, une icône Iconify ou ton propre SVG.
3. Clique sur **Enregistrer**. Les données sont conservées en Markdown et la page locale est actualisée.

| Pour… | Utilise… |
| --- | --- |
| Retrouver tes favoris au démarrage du navigateur | [La page locale](http://127.0.0.1:8765/live) comme page d’accueil. Elle se recharge après chaque enregistrement tant que le serveur fonctionne. |
| Emporter une copie de ta page | **Exporter HTML** pour créer `home.html` avec les images disponibles intégrées. Relance l’export pour inclure les changements suivants. |

Le serveur écoute uniquement sur `127.0.0.1`. La page locale masque les commandes de modification, mais l’éditeur reste accessible sur le même Mac. Le téléchargement d’icônes et la consultation des sites liés peuvent nécessiter une connexion Internet.

## Données et maintenance

KiDashly conserve le nom historique **FavorisMac** dans les fichiers installés et dans les anciennes notices.

- Sauvegarde `~/Documents/FavorisMac` avant une mise à jour ou un import avec remplacement.
- Pour rouvrir le menu, lance `~/Applications/FavorisMac.app`. Quitter le menu laisse le serveur actif.
- En cas de problème, consulte `~/Library/Logs/FavorisMac` et la [notice d’installation](LISEZ-MOI-V6.txt).
- Pour mettre à jour l’application, relance `bash Installer.command` depuis la nouvelle archive. Pour la désinstaller, lance `bash Desinstaller.command`. Les données et les journaux sont conservés.
