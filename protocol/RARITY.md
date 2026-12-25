# Rareté POCP — règle bip39-5plus-o0-v3

Le fondateur a désigné comme référence le document « Rarity rules », daté du 15 décembre 2026. Le PDF source de quatre pages est conservé séparément de la distribution regtest. La [table publiée](regle-bip39-5plus-o0-v3.json) est reproduite octet pour octet. Son SHA-256 est `bc0e064abc7dc01a15e9d6718dde79574a5206fec42e8be176fc51c23ec912e0`. Cette règle remplace la piste de classement par le seul mot le plus long.

## Calcul

1. Filtrer la liste BIP39 anglaise à partir de cinq lettres, écrire `o` sous la forme `0` et écarter les motifs qui contiennent des lettres absentes de l'alphabet Bech32, à savoir `b` et `i` après remplacement. La table fixe 827 motifs, dont respectivement 361, 274, 163 et 29 de longueur 5, 6, 7 et 8.
2. Sur la représentation minuscule `bc1q` suivie de 38 symboles, chercher toutes les occurrences, y compris celles qui se chevauchent. La zone comprend les 32 symboles de données et les six du checksum. Le `q` du préfixe reste hors recherche. Un mot est au début s'il commence au premier symbole, à la fin s'il se termine au dernier, au milieu dans les autres cas.
3. Pour chaque lecture non vide composée d'occurrences disjointes, construire sa forme. Utiliser les longueurs aux deux bords, le multiensemble des longueurs au milieu et les classes de mots identiques, y compris les répétitions entre bords et milieu. Ni le sens des mots, ni le collage, ni l'emplacement exact au milieu ne donne de bonus. Les bords sont symétriques.
4. Pour une forme qui impose L symboles, sa fréquence de référence est A / 32^L. A compte les choix de mots et les placements compatibles. Pour chaque longueur, k classes de mots distincts utilisent N × (N − 1) × … × (N − k + 1) choix. Les placements comptent les dispositions non chevauchantes et les permutations compatibles avec les longueurs et la structure des répétitions. Par exemple, le même mot de cinq lettres aux deux bords a 361 choix contre 361 × 360 pour deux mots différents.
5. Utiliser la forme de fréquence minimale parmi les lectures, même lorsque deux lectures donnent le même score arrondi. Les 8 727 formes sont comparées via le poids entier X = A × 32^(38 − L). Soit T la somme des poids des formes de poids inférieur ou égal à celui de la forme retenue. Inclure toute la classe d'égalité. Le score entier en centièmes de bit vaut 19 000 − ceil(log₂(T^100)), où ceil(log₂(n)) se calcule par la longueur binaire de n − 1. Sans occurrence, renvoyer zéro. Par exemple, 3 962 représente 39,62 bits.

La somme T / 32^38 est celle des fréquences du modèle publié. Une adresse peut réaliser plusieurs formes. De plus, sur une adresse Bitcoin valide, le checksum dépend du réseau et des données. Assimiler cette somme à une probabilité empirique exacte sur les adresses valides dépasserait ce que calcule la règle. Le score reste celui de la table. La rareté statistique, le coût de recherche estimé et le prix de marché restent distincts.

## Intégration v1

- Pour le score uniquement, reconstruire le texte Bech32 en minuscules avec le préfixe `bc` et recalculer la somme de contrôle à partir du programme P2WPKH, quel que soit le réseau. Pour le règlement, employer le réseau réel. Les exemples textuels à checksum fictif ne prouvent aucune dépense.
- Le score provient du script. Le marqueur ne le déclare pas. Le JSON contient un entier en centièmes de bit, le binaire un entier non signé de 32 bits en ordre grand-boutiste.
- Exposer toutes les lectures ex æquo de poids minimal triées par position puis motif. Leur ordre ne change pas le score.

## Condition de rareté à l’initialisation

La décision du 15 décembre 2026 fixe un minimum inclusif de **40,00 bits**. Appliquer `score_centi_bits >= 4000` pour l’initialisation uniquement, après le calcul v3. Les scores inférieurs, dont le zéro sans motif, gardent leur valeur calculée.
