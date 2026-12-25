# POCP v1 — registre et transferts

Règles validées le 20 décembre 2026, lot A, points 1 à 7 et 17. Le laboratoire emploie une hauteur H locale. Sur Bitcoin mainnet, H vaut 981 612 inclus.

## Origine

Une origine est le programme témoin P2WPKH de 20 octets, identifié sur son réseau. Les laboratoires de même genèse se distinguent par leur identifiant partagé. Le registre conserve chaque origine initialisée, même détruite, tant que sa création reste sur la branche active. Le couple TXID et VOUT désigne sa position courante.

À partir de H inclus, une dépense valide peut initialiser une origine encore absente, même financée avant H. La transaction doit dépenser une seule entrée P2WPKH non porteuse, avoir une destination admissible en VOUT 0 et se terminer par le script exact `6a06504f43502a01`. Le score [v3](RARITY.md) calculé sur le programme d’origine doit atteindre 4 000 centièmes de bit. Ce score reste immuable.

## Transfert et destruction

Une destruction explicite exige une entrée unique porteuse, éventuellement une sortie admissible de restitution, puis le script exact `6a06504f43502101`. Pour les deux opérations spéciales, le marqueur est l’unique OP_RETURN, en dernière position.

Dans tous les autres cas, y compris un marqueur répété, mal placé ou inconnu, appliquer le transfert ordinaire. Associer les entrées porteuses dans leur ordre aux sorties par VOUT croissant. Sauter uniquement les scripts commençant par OP_RETURN ou de plus de 10 000 octets. Le change et les versions témoin inconnues comptent. Chaque sortie reçoit au plus un actif. Les actifs en excédent sont détruits.

## Confirmation et réorganisation

Traiter les transactions dans l’ordre du bloc, descendants compris. Séparer l’état courant du préfixe confirmé à six blocs. Le portefeuille doit exclure tout porteur confirmé déjà dépensé dans la vue courante. En cas de changement de branche, repartir de l’ancêtre commun, y compris si la chaîne repasse sous H.

## Comparaison des indexeurs

Comparer à réseau, laboratoire, hauteur et hash de bloc identiques. L’état canonique v1 ordonne les programmes par octets et encode les hash dans l’ordre hexadécimal RPC. Il associe à chaque origine son score et sa position ou sa destruction. L’empreinte SHA-256 du flux sert à comparer les implémentations. Les vecteurs se trouvent dans `tests/canonical_vectors.py` et `tests/rust_rarity.py`.
