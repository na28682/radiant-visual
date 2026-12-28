# Gallery

Test output from RADIANT-Visual, kept as it came out, mistakes included.

**These are tests, not engineering data.** FLUX pictures are drawn by an image model: labels, numbers and dimensions in them can be wrong.
The 3D models are simplified, and many of their dimensions are assumed. The materials in the OpenMC scripts are typical values.

## The app

![Home screen](screenshots/home.png)

## 3D models

Open a `.stl` file on GitHub to turn it in the browser. `.step` files open in CAD programs, and `model.py` rebuilds the model with CadQuery.

| Model | Files | What the model check still reports |
|---|---|---|
| ![Dry storage cask](screenshots/dry-storage-cask.png) | [Dry storage cask](models/dry-storage-cask) | The fuel envelope and the lid bolts touch no other part. Most sizes are assumed. |
| ![Drain tank](screenshots/msr-drain-tank.png) | [Molten salt reactor drain tank](models/msr-drain-tank) | The cooling thimble block sits 10.4 mm from the tank wall. The thimbles are simplified to one block. |
| ![Microreactor block](screenshots/microreactor-core-block.png) | [Microreactor core block](models/microreactor-core-block) | The transport envelope sits 50 mm from the pedestal. Core dimensions are assumed. |

## Core and fuel slices

Drawn to scale, each with an OpenMC script.

| Slice | Files |
|---|---|
| ![TRIGA slice](screenshots/triga-core-slice.png) | [TRIGA core slice](models/triga-core-slice). The pitch, core map and vessel are assumed. |
| ![PWR slice](screenshots/pwr-17x17-slice.png) | [17 by 17 PWR fuel assembly](models/pwr-17x17-slice). The pin pitch and diameters are assumed. The 264 fuel rods, 24 guide tubes and 1 instrument tube match the paper, and OpenMC draws the same slice from the script. |

## FLUX pictures

All of these were made before the prompt fixes and the picture check were added. They show why the check is there.

| Picture | Notes |
|---|---|
| ![](pictures/triga-sensing-assembly.png) | TRIGA pool digital twin: sensing assembly |
| ![](pictures/triga-compute-rack.png) | TRIGA pool digital twin: prediction computer rack |
| ![](pictures/triga-operator-workstation.png) | TRIGA pool digital twin: operator workstation |
| ![](pictures/triga-operator-workstation-earlier.png) | The same workstation, an earlier version |
| ![](pictures/radiant-llm-schematic.png) | How RADIANT-LLM works. **Misspelled labels:** "Fiqraprüide card" and "Answer cator". |
| ![](pictures/portal-exploded-1.png) | Entry portal, exploded view, first try |
| ![](pictures/portal-exploded-2.png) | Entry portal, exploded view, second try |
| ![](pictures/portal-blueprint-1.png) | Entry portal, blueprint, first try. **Garbled title block, invented dimensions.** |
| ![](pictures/portal-blueprint-2.png) | Entry portal, blueprint, second try. **Invented dimensions.** |
| ![](pictures/venn-sketch-1.png) | Safety, security and safeguards, first try. **Garbled words.** |
| ![](pictures/venn-sketch-2.png) | Safety, security and safeguards, second try. **Repeated and misplaced text.** |
| ![](pictures/false-alarm-chart-1.png) | False alarm rates, first try. **Wrong bars and scale. Do not use the values.** |
| ![](pictures/false-alarm-chart-2.png) | False alarm rates, second try. **Wrong bars and scale. Do not use the values.** |
