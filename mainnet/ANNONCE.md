# POCP v1 · lancement du registre public Bitcoin

La hauteur a été choisie après extraction du bloc. Le lecteur reconstitue donc le registre rétroactivement depuis ce bloc.

Le registre public POCP v1 prend pour point de départ le bloc Bitcoin mainnet **981 612 inclus**. La hauteur fait foi, sans date garantie. Le registre commence vide, sans préallocation et sans report des réseaux de test.

Une origine P2WPKH peut avoir reçu ses fonds avant cette hauteur. Sa transaction d’initialisation doit être incluse au plus tôt au bloc 981 612 et respecter les règles POCP v1, dont le seuil de 40,00 bits. Une opération est confirmée à six confirmations. Le bloc 981 617 est le premier sommet permettant de confirmer les opérations du bloc de départ.

La rareté ne fixe aucun prix. Les frais Bitcoin sont réels. Les portefeuilles Bitcoin ordinaires peuvent dépenser une sortie porteuse sans reconnaître son rôle dans POCP. Le lecteur public est un outil de vérification. Il ne protège pas les sorties d’un portefeuille tiers.

Le protocole et les règles de calcul figurent dans protocol/SPECIFICATION.md et protocol/RARITY.md. Pour comparer deux registres, vérifier la même branche, la même hauteur et la même empreinte d’état.
