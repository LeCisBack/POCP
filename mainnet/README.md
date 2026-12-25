# POCP v1 · lecteur Bitcoin mainnet · version candidate

Départ validé au bloc **981 612 inclus**. Le premier état confirmé au seuil de six confirmations est celui de 981 612 lorsque Bitcoin atteint 981 617. Le registre commence vide. Les porteurs issus de Signet ou regtest ne sont jamais importés. L’outil ne charge aucun portefeuille et ne propose aucune signature, vente ou diffusion.

## Installation sur macOS

À la racine extraite, utiliser Python 3.11 et les exécutables officiels Bitcoin Core 30.2 vérifiés, installés dans `.local/core/30.2/bitcoin-30.2/bin/`. Les dépendances Python sont limitées à la bibliothèque standard. Ne pas mettre de clé ou de portefeuille dans ce dossier. Les données Bitcoin du lecteur restent dans `.local/core-mainnet-982000/`. Ce chemin doit être privé et dédié. Ne pas y importer un ancien registre.

```sh
shasum -a 256 -c SHA256SUMS
python3 -B -m unittest mainnet.checks tests.test_rarity_reference tests.test_initialization_reference
./POCP\ Mainnet.command start
./POCP\ Mainnet.command status
```

La commande start est réservée à un nœud arrêté. Elle démarre uniquement Bitcoin Core sur le réseau principal, sans portefeuille, sans écoute entrante, avec RPC local au port 39832. L’élagage vise 32 768 Mio de fichiers de blocs. La base des sorties non dépensées, les index et les journaux occupent de l’espace supplémentaire. La synchronisation initiale télécharge l’historique. Le statut peut indiquer zéro en-tête pendant la présynchronisation. Attendre synced à true.

## Lecture sur demande

```sh
./POCP\ Mainnet.command --index
./POCP\ Mainnet.command --watch
```

La première commande effectue une passe, la seconde relit toutes les 30 secondes. Une erreur arrête la commande. Le dernier résultat n’est alors plus garanti à jour. Avant H la vue courante est nulle. La vue confirmed reste nulle jusqu’à H+5. Vérifier le hash du bloc et la hauteur à chaque comparaison. Un porteur confirmé dont still_current est faux est déjà consommé dans la vue courante. Les dépenses en attente dans le mempool ne sont pas observées. Ce lecteur ne doit pas servir seul à autoriser une dépense.

SQLite conserve la branche locale et les états modifiés. Le lecteur revient à l’ancêtre commun lors d’une réorganisation. Si le nœud a déjà élagué des blocs requis, repartir sur une instance complète ou resynchroniser un répertoire distinct avec une rétention suffisante. Ne pas choisir un départ plus récent. Le libellé local de comparaison canonique est main, avec la genèse Bitcoin et la règle de rareté v3.

Pour arrêter Core une fois la lecture terminée, utiliser depuis la racine du projet

```sh
.local/core/30.2/bitcoin-30.2/bin/bitcoin-cli -datadir="$PWD/.local/core-mainnet-982000" -conf=pocp.conf stop
```

Les contrôles de frontière utilisent des blocs simulés et les règles de score réelles. Ils ne prédisent pas le contenu des futurs blocs. Le code original est sous licence Apache-2.0. Bitcoin Core est fourni séparément. La table inclut des motifs issus de BIP39 anglais. Le paquet ne contient aucune clé, liste d’adresses d’essai, donnée locale Bitcoin ni exécutable Bitcoin Core.

Le suffixe 982000 du dossier de stockage est historique. La hauteur active est 981 612.
