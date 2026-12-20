<div align="center">
<img src=".github/pincelle.png" width="160" alt="Pincelle">

# Pincelle

SO-101 · sensorimotor reflexes in MuJoCo

![License](https://img.shields.io/badge/license-MIT-green) ![Platform](https://img.shields.io/badge/platform-local_web-blue) ![Runtime](https://img.shields.io/badge/Python-3.12-blue) ![CI](https://img.shields.io/badge/CI-local-lightgrey) ![Release](https://img.shields.io/badge/release-prototype-orange)

[English](#english) | [Français](#francais)
</div>

![Paired grasp](docs/screenshots/grasp.png)

## English

Can a simulated arm grasp a red ball on first exposure? Run **First grasp**. Disable one connection on the cyan control. Drag the ball to a new location. Use blue to check rejection. Set visual offsets to +15 and -10 mm to test sensitivity.

Install Node 24, npm and uv. Run `npm ci`, then `npm start`. Open [the sandbox](http://127.0.0.1:8766). On macOS open Pincelle.command. Build with `npm run build`. Run `npm test` and `uv run python benchmark.py`. With Chrome and the server running, use `npm run smoke`.

[circuit.py](circuit.py) defines four hand-wired recurrent threshold units. [sim.py](sim.py) supplies an ideal colour and centroid sensor, inverse kinematics, servo limits, contacts and gravity. Each run starts empty. The network has no learned parameters. Its designer supplied the order of the reflexes and tuned thresholds in simulation. Success requires contact and over 40 mm of lift at each of the last twelve 30 ms samples. The browser replays two independent MuJoCo runs. Plasticity separately updates two visual offsets using an ideal wrist sensor once per computed trial, before playback. Local storage retains these offsets. Replay never trains.

[Benchmark](docs/benchmark.csv) uses seed 76301 and 60 paired scenes with three diameters. Intact 60/60, each single lesion 0/60, blue 0/60, biased red 1/60. These are designed reflexes in a bounded setup. Spontaneous emergence, pixel recognition, energy savings and transfer to real hardware remain untested.

### Legal notice
Independent project. No affiliation with TheRobotStudio or Google DeepMind. Original code is MIT. See [NOTICE](NOTICE) and [SO-101 license](model/SO101-LICENSE.txt).

<a id="francais"></a>
## Français

Le bras peut-il saisir une balle rouge dès la naissance ? Lance **Premier geste**. Coupe une connexion du témoin cyan. Déplace la balle et teste son inhibition avec la bleue. Règle les décalages visuels à +15 et -10 mm pour mesurer la sensibilité du circuit.

Installe Node 24, npm et uv. Lance `npm ci`, puis `npm start`. Ouvre [le laboratoire](http://127.0.0.1:8766). Sur Mac, ouvre Pincelle.command. Compilation avec `npm run build`, tests avec `npm test`. Pour reproduire les résultats, lance `uv run python benchmark.py`. Avec Chrome et le serveur actif, utilise `npm run smoke`.

[circuit.py](circuit.py) définit quatre unités récurrentes à seuil. [sim.py](sim.py) fournit couleur et centre de la balle déjà isolée, cinématique inverse, régulation des moteurs, contacts et gravité. Chaque premier geste part de zéro. Le concepteur fixe les liaisons et règle les seuils en simulation. La réussite exige un contact et une levée supérieure à 40 mm aux douze derniers échantillons espacés de 30 ms. Le navigateur rejoue deux simulations MuJoCo indépendantes. Le mode Plasticité ajuste deux corrections visuelles grâce à un capteur idéal au poignet dès le calcul de chaque essai, avant lecture. Le navigateur les conserve localement. Revoir une séquence ne les modifie pas.

[Mesures](docs/benchmark.csv) sur 60 scènes appariées, graine 76301, trois diamètres. Circuit intact 60/60, chaque coupure 0/60, balle bleue 0/60, décalage visuel 1/60. Ce protocole teste un réflexe conçu à la main. L’émergence spontanée, la reconnaissance depuis des pixels, la consommation et le transfert au réel restent à étudier.

### Mention légale
Projet indépendant de TheRobotStudio et Google DeepMind. Code original MIT. Voir [NOTICE](NOTICE) et la [licence du SO-101](model/SO101-LICENSE.txt).
