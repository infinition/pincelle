# Validation de Pincelle

## Conclusion

Le SO-101 simulé peut saisir une balle dès sa première tentative avec quatre unités à seuil et sept connexions, lorsque la perception est suffisamment précise. Le programme sélectionne le câblage hors ligne. Il a besoin de six scènes de conception, de quatre signaux préparés et de primitives motrices définies par le concepteur. Aucun apprentissage individuel ne précède la première saisie.

## Recherche

[discover.py](../discover.py) évalue quatre sorties séparées. Chaque sortie peut être déconnectée ou répondre à un signal parmi quatre ou à la conjonction de deux. Une boucle de maintien est facultative. Chaque sortie admet donc 1 + 2 × (4 + 6) = 21 règles. Les 21⁴ = 194 481 circuits sont évalués dans un monde déterministe. Une trajectoire MuJoCo suffit pour tous les candidats qui produisent exactement les mêmes sorties à chaque pas sur les mêmes observations. Par récurrence, ces candidats engendrent les mêmes observations suivantes. Un test compare ce regroupement à des simulations directes.

Sur quatre scènes rouges et deux bleues, 20 candidats passent tous les critères. Le plus petit est unique dans cette famille. Les [résultats de sélection](discovery.json) donnent les indices 1, 10, 6, 7. Le circuit a été figé dans le commit ccf6712 avant les mesures de généralisation. La fermeture ne déclenche plus implicitement la descente dans le contrôleur moteur.

| Sortie | Condition sélectionnée | Si on supprime la connexion |
|---|---|---|
| Orientation | Contraste rouge | 0/96 |
| Descente | Rouge et alignement | 0/96 pour chaque entrée coupée séparément |
| Maintien de la descente | Retour de la sortie précédente | 34/96 |
| Fermeture | Proximité de la table | 0/96 |
| Maintien de la fermeture | Retour de la sortie précédente | 0/96 |
| Levage | Contact des deux parties de la pince | 0/96 |

La mémoire de descente stabilise la préhension. Elle conserve une décision pendant quelques pas et disparaît à chaque nouvelle scène. Les deux boucles de maintien sont distinctes de la correction persistante du mode Plasticité.

## Essais indépendants de la sélection

[Mesures par scène](holdout.csv). Graine 215031, 96 positions, 32 balles par diamètre (30, 36 et 44 mm). La masse reste à 35 g. Le rayon paramétrique varie de 190 à 235 mm et l’angle de −0,8 à +0,8 rad. Chaque simulation dure 3,6 s avec un pas physique de 2 ms et une commande toutes les 30 ms. La réussite exige une levée de plus de 40 mm et un contact avec la pince sur chacun des douze derniers échantillons. Le contrôle bleu exige zéro activation motrice. Aucun test de dépôt ou de transport.

| Condition | Résultat |
|---|---:|
| Circuit sélectionné, perception idéale | 96/96 |
| Référence manuelle à dix connexions | 96/96 |
| Câblage aléatoire différent par scène | 0/96 |
| Balle bleue, aucune activation | 96/96 |
| Erreur visuelle XY de (+3, −2) mm | 96/96 |
| (+6, −4) mm | 95/96 |
| (+9, −6) mm | 65/96 |
| (+15, −10) mm | 2/96 |

Après cinq corrections à gain 0,5 avec le dernier décalage, on inverse l’angle de la balle et on gèle l’apprentissage. Avec les deux corrections mémorisées, 96/96 saisies réussissent contre 1/96 après effacement sur les mêmes positions inversées. L’erreur moyenne passe de 17,87 à 1,44 mm. Le capteur au poignet utilise une position relative idéale issue du simulateur. Ces résultats mesurent la compensation d’un biais constant.

## Caméra et contre-épreuve

Une caméra orthographique au-dessus de la table prend une seule image RVB de 320 × 320 pixels. Un filtre colorimétrique calcule le centre des pixels retenus. Le capteur interactif reste fixe quand on tourne la vue 3D. Le bras visible sur son image garde la couleur du modèle MuJoCo.

Le [premier essai caméra](camera.csv) a donné zéro saisie sur 96. La couleur brute restait sous le seuil. La correction divise chaque canal moyen par le canal maximal et accepte aussi les pixels bleus dans le filtre. Les poids du circuit restent inchangés.

Sur [96 nouvelles positions](camera_holdout.csv), graine 937244, la caméra corrigée donne 88/96 saisies, la version brute 0/96 et les coordonnées exactes 96/96. La balle bleue ne déclenche aucun mouvement, avec 91 détections et cinq absences de détection. Pour la rouge, cinq échecs viennent de détections absentes et trois de centres décalés de 15,5 à 19 mm. Une [contre-épreuve](occlusion.csv) rend le bras invisible uniquement dans l’image du capteur et donne 96/96. Ce diagnostic utilise une vue privilégiée du simulateur.

## Portée

Le résultat établit une préhension précâblée dans une famille restreinte. La perception, la cinématique inverse, les servomoteurs et les seuils sont fournis. Le circuit ne reçoit aucune séquence de poses à rejouer. Les scènes concernent une seule balle immobile dans la zone accessible. L’émergence spontanée, les objets inconnus, le transfert matériel et les économies d’énergie restent ouverts.
