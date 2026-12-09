# TriniCell

An open hardware design for a reserve power module that fits inside a smartphone. A small cell, filled by the charger and topped up by walking motion, keeps NFC wallet access and location alive after the main battery dies.

![Exploded view of the TriniCell module](images/02_exploded.png)

**Status: concept design, version 0.1.0. Nothing has been built or measured.** Every dimension, mass and energy figure is a design target or a calculation.

## What it does

- A 10 mAh reserve cell sits beside the main battery, which cannot drain it.
- The reserve powers only the NFC wallet circuit and short location attempts.
- The screen, speakers, processor, modem and Wi-Fi cannot draw from the reserve.
- The reserve fills from the normal charger, so it starts full.
- A shuttle of six magnets slides over four fixed coils when the phone is shaken along its width, and adds a trickle of charge. On the current model that trickle is a few percent of what the reserve uses.

## Key figures

| Figure | Value |
| --- | --- |
| Footprint | 46 x 30 mm, 2.8 mm at the thickest |
| Mass | 4.1 g as modelled, 5.0 g budget |
| Reserve cell | 10 mAh at 3.7 V (37 mWh) |
| Harvest while walking | About 5 to 15 microwatts on a first-order model; zero when still or in gentle motion |
| Service budget | 0.212 mWh/day: standby, two NFC taps, one assisted GPS fix |
| Reserve endurance | About 113 days at that service with no input; about 115 to 125 days with daily walking (calculated) |

![Module beside a phone-size block and a US quarter](images/07_size_reference_angle.png)

## What is in this repository

| Path | Contents |
| --- | --- |
| `docs/TriniCell_design_disclosure.pdf` | Full design disclosure: concept, mechanics, electronics, operating states, energy budget, integration requirements, variations, parts list |
| `docs/TriniCell_design_disclosure.md` | The same document in Markdown, with figures in `docs/figures/` |
| `hardware/TriniCell.blend` | 3D model, Blender 5.2, units in millimetres. Frames 1 to 40 explode the assembly; frames 41 to 80 show the shuttle stroke. |
| `hardware/build_trinicell.py` | Parametric script that regenerates the model, parts list, geometry check and renders |
| `hardware/size_reference.py` | Adds a to-scale phone block and coin to the model |
| `hardware/TriniCell_parts_list.csv` | Parts list with volume, density and mass per part |
| `hardware/TriniCell_geometry_check.txt` | Result of the build script's interference and outline check |
| `analysis/harvester_model.py` | First-order model of the generator: magnet field, coil voltage, friction, shuttle motion, rectified power, eddy-current drag and stray field |
| `analysis/harvester_model_output.txt` | Printed results of that model for the baseline and two other layouts |
| `images/` | Renders from the model |

## Rebuild the model

Requires Blender 5.2 or later.

```
TRINICELL_OUT=./out blender -b --factory-startup -P hardware/build_trinicell.py
TRINICELL_OUT=./out blender -b --factory-startup -P hardware/size_reference.py
```

The first command writes the `.blend`, the parts list CSV, the geometry check and the renders into `./out`. It stops with an error if any two parts interfere. The second adds the size-reference renders. Change the parameters near the top of the build script to explore other sizes.

## Rerun the generator model

Requires Python 3 with numpy, scipy and magpylib 5 or later.

```
pip install numpy scipy magpylib
python3 analysis/harvester_model.py
```

It takes a few minutes and prints the tables in `analysis/harvester_model_output.txt`. Edit the layouts near the top of the script to try other magnet and coil arrangements.

## What is not here yet

- Electrical schematics and board layout
- Firmware for the energy scheduler
- Any measured data

These need a prototype. The main open questions are how much acceleration real carrying delivers along the shuttle's axis, whether the shuttle parks under gravity in common orientations, whether total standby draw can be held to 3 microwatts, and how the moving magnets sit with a phone's metal chassis, compass and camera. See the disclosure for the full list.

## Licence

- Hardware design files and scripts (`hardware/`, `analysis/`): [CERN Open Hardware Licence Version 2 - Permissive](LICENSE) (CERN-OHL-P-2.0)
- Documentation and images (`docs/`, `images/`, this README): [Creative Commons Attribution 4.0 International](LICENSES/CC-BY-4.0.txt) (CC BY 4.0)

Copyright 2026 Christopher Boodoosingh. See [NOTICE.md](NOTICE.md).

You may use, modify, manufacture and sell this design, including in closed products, provided you keep the notices.

## Cite this work

See [CITATION.cff](CITATION.cff). A DOI is added here after the first archived release.

## Contributing

Open an issue for questions, corrections or test results. Measured data from any prototype is especially welcome.

## Disclaimer

Provided without any express or implied warranty. This design has not been built, tested or certified. Lithium cells and strong magnets are hazardous if mishandled. Product and company names identify reference components and dimensions only. This project is not affiliated with or endorsed by any phone maker or component supplier.
