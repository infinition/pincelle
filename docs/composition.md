# De la saisie au dépôt

[Ouvrir le mode Dépôt](http://127.0.0.1:8766/?mode=place) · [Sélection](composition.json) · [96 essais appariés](composition_holdout.csv)

![Transport et témoin à horaires fixes](screenshots/transfer.png)

## Ce que le programme cherche

Le circuit de saisie à sept connexions reste figé. Deux interventions sont fournies. La redirection utilise le même contrôleur de position pour viser la cible. L’ouverture inhibe la fermeture de la pince. Le programme cherche quels signaux doivent les activer. Il ne reçoit ni heures de déclenchement, ni trajectoire, ni démonstration.

Chaque intervention peut être déconnectée ou dépendre d’un ou deux des six signaux (rouge, alignement initial, proximité de la table, double contact, pince haute, alignement avec la cible). Une boucle de maintien est facultative. Chaque sortie admet 43 règles, soit 1 849 paires. [La recherche](../compose_search.py) regroupe les candidats qui produisent la même suite de sorties sur une scène déterministe. Elle a nécessité 162 simulations sur quatre scènes de sélection. Sept câblages passent les quatre scènes. Le plus petit est unique dans cette famille.

| Commande sélectionnée | Déclenchement |
|---|---|
| Redirection | Les deux parties de la pince touchent la balle et le repère du poignet dépasse 66 mm |
| Ouverture | La pince est alignée avec la cible |

Ces règles ajoutent trois connexions et aucune boucle de mémoire. Elles ont été figées dans le commit e4d8759 avant les nouveaux essais. Lorsque le contact cesse, la redirection s’éteint. Le bras revient vers le point initial et la pince peut se refermer à vide. Le système lâche la balle en hauteur. Il ne contrôle pas un dépôt délicat au contact de la table.

## Vérification

Graine 381641. Pour chacun des diamètres 30, 36 et 44 mm, 32 nouvelles paires départ et destination. Séparation de 80 à 263 mm. La cible est une zone plane sans paroi. Ses coordonnées sont fournies, y compris avec la caméra. Seule la localisation de la balle passe alors par l’image normalisée du dessus.

Chaque essai de 5,4 s démarre sans apprentissage individuel. La balle doit monter de plus de 40 mm en contact avec la pince. Sur les douze dernières mesures espacées de 30 ms, elle doit rester à moins de 35 mm du centre, au niveau de la table, sans contact avec la pince et sous 40 mm/s. Le dernier contact se produit dans le disque pour tous les succès.

| Essai | Dépôts réussis |
|---|---:|
| Redirection et ouverture par retour sensoriel, position exacte | 96/96 |
| Mêmes commandes aux instants de la première scène de sélection | 44/96 |
| Deux règles tirées au hasard pour chaque scène | 3/96 |
| Saisie seule, redirection seule ou ouverture seule | 0/96 pour chaque variante |
| Retour sensoriel et caméra normalisée | 80/96 |

Le témoin à horaires fixes conserve les capteurs de la saisie et les bonnes coordonnées. Seul le déclenchement des deux commandes est rejoué. Le gain s’entend par rapport à ce calendrier particulier. Avec les coordonnées exactes, l’écart final médian est de 14,8 mm. La balle bleue ne déclenche aucun mouvement dans les 96 essais à couleur fournie. Avec la caméra, sur 96 balles rouges, 84 sont détectées, 81 sont soulevées et 80 finissent dans la cible.

Cela valide la réutilisation d’un circuit figé par ajout de liaisons entre des signaux et des commandes déjà disponibles. La sélection hors ligne, la perception, la cinématique inverse et les primitives restent indispensables dans ce protocole.

## Reproduction

```sh
uv run python compose_search.py
uv run python validate_composition.py
npm test
```

Le test caméra requiert OpenGL. Dans le simulateur, le curseur temporel parcourt une simulation calculée à la demande. Les distances du journal sont les écarts finaux en millimètres.
