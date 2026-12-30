<div align="center">
<img src=".github/pincelle.png" width="160" alt="Pincelle">

# Pincelle

SO-101 · sensorimotor reflexes in MuJoCo

![License](https://img.shields.io/badge/license-MIT-green) ![Platform](https://img.shields.io/badge/platform-local_web-blue) ![Runtime](https://img.shields.io/badge/Python-3.12-blue) [![CI](https://github.com/infinition/pincelle/actions/workflows/ci.yml/badge.svg)](https://github.com/infinition/pincelle/actions/workflows/ci.yml) ![Release](https://img.shields.io/badge/release-prototype-orange)

[English](#english) | [Français](#francais)
</div>

![Paired grasp](docs/screenshots/grasp.png)

## English

[Transfer mode](http://127.0.0.1:8766/?mode=place) reuses the frozen grasp circuit. Searching 1,849 pairs of rules selected three additional connections for redirecting and releasing. On [96 new scenes](docs/composition_holdout.csv), feedback achieved 96 transfers with exact positions and 80 using a simulated camera. Replaying only the two new commands at fixed times achieved 44 with exact positions. The destination is supplied.

Can a simulated arm grasp a red ball on first exposure? Run **First grasp**. Disable one connection on the cyan control. Drag the ball to a new location. Use blue to check rejection. Set visual offsets to +15 and -10 mm to test sensitivity.

Install Node 24, npm and uv. Run `npm ci`, then `npm start`. Open [the sandbox](http://127.0.0.1:8766). On macOS open Pincelle.command. Build with `npm run build`. Run `npm test` and `uv run python benchmark.py`. With Chrome and the server running, use `npm run smoke`.

[Search](discover.py) enumerates 194,481 circuits over six design scenes. Twenty pass. The unique smallest design in this family has seven connections and four threshold units. The robot starts each first grasp with empty memory. The designer supplies the colour filter, sensor signals, inverse kinematics and motor primitives.

On [96 new positions](docs/holdout.csv) it lifts 96 balls with exact coordinates. A (+15, −10) mm bias reduces that to two. Five wrist-based calibration updates restore 96/96 on mirrored positions, versus 1/96 after resetting memory. This mode saves two offsets in the browser after each computed trial. On [another 96 positions](docs/camera_holdout.csv) the normalized overhead camera gives 88 grasps versus zero with raw colour. Making the arm invisible to the camera alone restores 96/96. Results are specific to this simulated task. Energy consumption and transfer to hardware remain untested.

### Legal notice
Independent project. No affiliation with TheRobotStudio or Google DeepMind. Original code is MIT. See [NOTICE](NOTICE) and [SO-101 license](model/SO101-LICENSE.txt).

<a id="francais"></a>
## Français

[Mode Dépôt](http://127.0.0.1:8766/?mode=place) · [Protocole, câblage et résultats](docs/composition.md). Le bras réutilise le circuit de saisie et apprend par sélection hors ligne à coordonner deux commandes supplémentaires, redirection et ouverture.

Le bras peut-il saisir une balle rouge dès la naissance ? Lance **Premier geste**. Coupe une connexion du témoin cyan. Déplace la balle et teste son inhibition avec la bleue. Règle les décalages visuels à +15 et -10 mm pour mesurer la sensibilité du circuit.

Installe Node 24, npm et uv. Lance `npm ci`, puis `npm start`. Ouvre [le laboratoire](http://127.0.0.1:8766). Sur Mac, ouvre Pincelle.command. Compilation avec `npm run build`, tests avec `npm test`. Pour reproduire les résultats, lance `uv run python benchmark.py`. Avec Chrome et le serveur actif, utilise `npm run smoke`.

La [recherche](discover.py) explore 194 481 circuits sur six scènes. Vingt passent les critères. Le plus petit possède sept connexions et quatre unités à seuil. La perception, la cinématique inverse et les commandes motrices restent conçues à la main.

[Rapport de validation](docs/validation.md) · [Câblage retenu](docs/discovery.json) · [Essais appariés](docs/holdout.csv) · [Caméra](docs/camera_holdout.csv) · [Occultation](docs/occlusion.csv)

Le mode Premier geste utilise par défaut la caméra normalisée. L’image sous le circuit montre ce que voit le capteur avant le mouvement. Le mode Plasticité utilise les coordonnées simulées et un retour de position idéal au poignet. Il mémorise deux décalages dans le navigateur dès le calcul de chaque essai.

### Reproduire les mesures / Reproduce the measurements

```sh
uv run python discover.py
uv run python validate.py
uv run python camera.py
uv run python camera.py --occlusion
uv run python compose_search.py
uv run python validate_composition.py
```

OpenGL is required for camera tests. Les tests de la caméra nécessitent OpenGL. Le script benchmark.py concerne uniquement la référence manuelle.

### Mention légale
Projet indépendant de TheRobotStudio et Google DeepMind. Code original MIT. Voir [NOTICE](NOTICE) et la [licence du SO-101](model/SO101-LICENSE.txt).
