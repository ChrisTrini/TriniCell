# TriniCell: a motion-charged reserve power module for smartphones

**Author:** Christopher Boodoosingh, Trinidad and Tobago

**Concept dated:** 19 November 2026. **This edition:** 8 December 2026, version 0.1.0

**Licence:** design files CERN-OHL-P v2; this document and its figures CC BY 4.0

## Abstract

TriniCell is a small module that fits inside a smartphone, harvests electrical energy from the motion of the phone as its owner walks, and stores it in a reserve cell that is electrically separate from the main battery. The reserve powers only two functions after the main battery is exhausted: near-field (NFC) wallet transactions and location. The screen, speakers, application processor, memory, cellular modem and Wi-Fi cannot draw from the reserve. A linear electromagnetic generator, a harvesting charger, a 10 mAh reserve cell, an isolated regulator and an energy scheduler make up the module. The reserve is also topped up from the normal charger, and that path supplies most of its energy: a first-order model puts the motion harvest at about 5 to 15 microwatts while the phone is shaken along the generator's axis. The module occupies 46 x 30 mm, is 2.8 mm at its thickest and is modelled at 4.1 g. This document discloses the concept, mechanical design, electrical architecture, operating rules, parts list, energy budget, integration requirements and design variations. It is published so that the design is on the public record and free for anyone to use.

## Status

This is a concept-level engineering design with a 3D model and a first-order numerical model of the generator. Nothing has been built or measured. Every dimension, mass and energy figure is a design target or a calculation. No phone maker's internal drawings were used, so the fit inside any specific phone is unverified.

## Problem

When a phone's main battery is exhausted, its owner loses access to payment, transit and access credentials stored in the phone, and the phone becomes harder to find. Existing phones keep some of these functions alive for a limited time from the main battery's last reserve. Nothing in the phone refills that reserve unless the phone is put on a charger.

## Summary of the design

1. A motion harvester converts the movement of a carried phone into electrical energy.
2. A reserve cell, separate from the main battery, stores that energy. The main battery cannot drain it.
3. The reserve is also charged from the normal charger through a current-limited, reverse-blocked path, so it starts full. On present estimates this path supplies most of the reserve's energy and motion adds to it.
4. An isolated regulator and rail switches deliver reserve energy only to the NFC and secure-element domain and to the location domain.
5. An energy scheduler ring-fences energy for wallet transactions first and permits location attempts only from surplus.
6. All other phone functions remain unpowered in reserve operation.

![Figure 1. Energy path: two sources, one reserve, two loads.](figures/fig1_energy_path.png)

## Mechanical design

The module is three shallow parts joined by flex circuit.

| Part | Size (mm) | Mass (g) |
| --- | --- | --- |
| Harvester | 40 x 11 x 2.8 | 3.0 modelled, 3.4 budget |
| Control board | 20 x 14 x 1.4 | 0.4 modelled, 0.85 budget |
| Reserve cell and flex | 20 x 12 x 1.5 | 0.7 modelled, 0.75 budget |
| Whole module | 46 x 30 x 2.8 footprint | 4.1 modelled, 5.0 budget |

The parts can sit side by side in the 46 x 30 mm footprint or be distributed along a phone chassis edge. The reference phone envelope is 152.8 x 72 x 8.6 mm. The script that builds the 3D model also checks it: every part against every other for interference, with the shuttle at the centre and at both ends of its travel, and each part against its outline.

![Figure 4. Assembled module: control board, harvester and reserve cell.](figures/fig4_assembled.jpg)

![Figure 7. Top view of the 46 x 30 mm layout.](figures/fig7_top_layout.jpg)

![Figure 8. Module to scale beside a phone-size block (147.6 x 71.6 x 7.8 mm) and a 24.26 mm coin.](figures/fig8_size_reference.jpg)

### Harvester

The harvester is a single-axis linear electromagnetic generator. Its moving part is made of magnets and nothing else heavy.

- **Shuttle.** Six NdFeB magnets, each 3.8 x 6.2 x 1.2 mm and magnetised through the thickness, sit edge to edge with alternating poles on a 3.8 mm pitch. A titanium alloy frame 24 x 7 x 1.2 mm holds them and takes the end-stop load. The moving mass is 1.44 g as modelled. There is no separate proof mass.
- **Travel and guidance.** The shuttle slides 5 mm either side of centre (10 mm total). Four glide pads on the shuttle frame run on ledges moulded into two guide rails. The ledges hold the magnets 0.35 mm above the coils. The pads leave 0.10 mm of play under the lid and 0.10 mm at each side.
- **Coils.** Four flat air-core coils, each 5.7 x 7.6 x 0.35 mm, are fixed to a polyimide flex on the base. The two legs of each coil are one pole pitch apart and the coils are two pole pitches apart, so all four see the same pole sequence and are wired in series in the same winding sense. The reference winding is about 1,000 turns of 20 micrometre copper wire per coil, about 3.9 kilohms in series. The range for experiment is 600 to 1,400 turns. Copper volume sets the power and the turn count sets the voltage.
- **Stops.** Silicone stops 2.7 mm thick sit on the ledges at each end of travel and are bonded to the end walls.
- **Housing.** A 0.20 mm titanium alloy (Ti-6Al-4V) base and lid close a moulded liquid-crystal-polymer frame with 0.30 mm walls. The housing is sealed to contain wear debris, and the coil flex leaves through a sealed slot in the frame wall. The alloy is chosen because it is non-magnetic and a poor electrical conductor: aluminium or copper sheet this close to the moving magnets would act as a brake.
- **No iron.** No part of the harvester is ferromagnetic, so there is nothing for the shuttle to stick to. A magnetic shield foil on one face is not used, for the reason given under integration requirements.
- **Magnet grade.** N52 is the reference grade for the field calculation. Thin magnets lose strength when hot, so a higher-coercivity grade (N48H class) is the safer choice where the module can exceed about 60 degrees C, at a few percent less field.

When the phone is jolted along the travel axis, the housing moves with the phone and the shuttle lags, so the magnets slide over the coils. The field through each coil reverses as alternating poles pass, which induces a voltage pulse. The output is alternating, so both directions of travel produce usable energy after rectification.

![Figure 2. Harvester cross-section. Height is stretched 2.5 times.](figures/fig2_harvester_cross_section.png)

![Figure 6. Harvester from above with the lid removed.](figures/fig6_harvester_open.jpg)

![Figure 5. Exploded view of the module.](figures/fig5_exploded.jpg)

### Harvester thickness stack

| Layer, bottom to top | Thickness (mm) |
| --- | --- |
| Base plate | 0.20 |
| Coil carrier flex | 0.15 |
| Coils | 0.35 |
| Running gap, set by the rail ledges | 0.35 |
| Shuttle (magnets and frame) | 1.20 |
| Top gap, including 0.10 mm of vertical play | 0.35 |
| Lid | 0.20 |
| Total | 2.80 |

## Electrical architecture

1. **Generator.** The four coils in series produce alternating current in either direction of travel.
2. **Rectifier and clamp.** A two-diode voltage doubler with low-drop Schottky diodes rectifies it into two reservoir capacitors. A doubler loses one diode drop in each half cycle where a full bridge loses two, which matters at coil voltages near 1 V. A low-leakage clamp protects against hard shaking.
3. **Harvesting charger.** A boost-type energy-harvesting power IC (AEM30940 class) holds the reservoir near the voltage that gives the most power and charges the cell up to a set overcharge threshold of about 4.1 V.
4. **Reserve cell.** 10 mAh, 3.7 V nominal (37 mWh), with its own protection IC and thermistor. It supplies 12 mA sustained and 30 mA bursts.
5. **Host charge path.** A small linear charger with reverse blocking (BQ25100 class), fed from the phone's charging rail through the host connector, tops the reserve up at about 10 mA whenever the phone is on its normal charger.
6. **Output regulator.** A buck-boost converter with nanoamp quiescent current (TPS63900 class) supplies 1.8 V or 3.3 V, with local capacitance for bursts.
7. **Rail switches and signal isolation.** Low-leakage switches feed only the NFC and location domains. Isolators prevent any unpowered part of the phone being back-fed through UART, I2C, SPI, interrupt or debug lines.
8. **Energy scheduler.** A low-power microcontroller (SAM L21 class) with a real-time clock estimates stored energy and decides which task may run. Payment keys remain in the phone's secure element; the scheduler only requests permitted operations.

Named integrated circuits are size and performance references, not final selections. No schematic exists yet: the electronic parts in the model and parts list are a placement-level allocation.

## Operating states

| State | Entry condition | What may run |
| --- | --- | --- |
| Recovery | Cell at protection cut-off | Deep sleep until motion or the charger refills the reserve |
| Charge and sleep | Any input energy | Collect charge. All service rails off. |
| Wallet ready | At least 1.0 mWh held in a ring-fenced credential reserve | NFC transaction on reader wake, with a hardware timeout |
| Location permitted | Surplus above the credential reserve | One time-limited location attempt. Store the encrypted fix. |

![Figure 3. Operating states by stored energy.](figures/fig3_operating_states.png)

## Location path

A satellite-navigation (GNSS) receiver only receives; it does not report the phone's position to anyone. The design therefore handles location in two ways.

- **Stored fix.** The reserve powers a short GNSS attempt. The fix is encrypted and stored with its timestamp and uncertainty, for later read-out by the owner's trusted device or by the phone once recharged.
- **Beacon.** The reserve powers periodic Bluetooth Low Energy advertisements so that nearby devices in a finding network can report the phone's position. The beacon may carry a rotating identifier and, where the platform allows, the most recent stored fix.

Either path, or both, may be used. The beacon energy is not included in the budget below.

## Energy budget

All figures are calculations. None is measured.

### Service drawn from the reserve

The reference service is 0.212 mWh per day: 3 microwatts of standby (0.072), two NFC attempts (0.020 each) and one assisted GNSS fix (0.100).

- **Reserve endurance.** 24 mWh of usable reserve lasts about 113 days at that service with no input at all.
- **Standby is a target.** Three microwatts is about 0.8 microamps at the cell. Protection, charger, regulator and clock currents plus cell self-discharge are likely to total more with typical parts. At 8 microwatts the service is 0.332 mWh per day and the reserve lasts about 72 days.
- **The GNSS figure assumes assistance.** 0.100 mWh is 360 millijoules, for example 25 milliwatts for about 14 seconds. That suits a receiver that still holds valid orbit data or is given assistance data. An unaided cold start takes roughly twice as long and costs roughly twice as much.

### Motion harvest: first-order model

The generator was modelled numerically. The model is published with the design files as analysis/harvester_model.py. It computes the magnet field from closed-form expressions, the flux linking each coil as the shuttle moves, the winding resistance, the eddy-current drag of the titanium base and lid, and the motion of the shuttle between its stops under sliding friction with a coefficient of 0.15. The coils feed either a matched resistor, which gives the most AC power the winding can deliver, or the voltage doubler charging a reservoir held at its best voltage.

| Test motion along the travel axis | AC power in a matched load (microwatts) | Rectified into the reservoir (microwatts) |
| --- | --- | --- |
| Shake of 3 m/s2 amplitude at 2 Hz, phone level | 14 | 9 |
| Shake of 5 m/s2 amplitude at 2 Hz, phone level | 24 | 16 |
| Tilt of 25 degrees each way at 1 Hz | 9 | 6 |
| Shake of 1.5 m/s2 amplitude at 2 Hz, or gentler | 0 | 0 |

- **Friction threshold.** The shuttle does not move until the acceleration along its axis exceeds the friction coefficient times gravity, about 1.5 m/s2. Gentle motion harvests nothing.
- **Mechanical ceiling.** A 1.44 g mass with 5 mm of travel each way, shaken at 2 Hz and 3 m/s2, could deliver at most about 173 microwatts (4 x frequency x mass x acceleration x travel). The modelled coils collect about 8% of that, because the magnetic coupling of a generator this small is weak.
- **Voltage.** The peak coil voltage in the first case is about 1.1 V. Diode drops matter at that level, which is why the rectifier is a doubler and the winding uses many turns of fine wire.
- **Not included.** Converter losses, diode leakage and real walking motion. The rectified figures assume the charger holds the reservoir at the best voltage.

### What motion adds

The table takes 5 microwatts as the power that reaches the cell while the owner walks with the travel axis well excited.

| Carry profile | Walking per day | Stored from motion (mWh/day) | Share of the 0.212 mWh/day service | Reserve endurance (days) |
| --- | --- | --- | --- | --- |
| Desk heavy | 0.5 h | 0.0025 | 1% | 115 |
| Mixed carry | 2 h | 0.010 | 5% | 119 |
| Active carry | 4 h | 0.020 | 9% | 125 |

- **Motion extends the reserve. It does not sustain it.** The charger-filled cell does almost all of the work. Covering the whole service from two hours of walking a day would need about 106 microwatts reaching the cell, roughly twenty times the modelled figure.
- **Gravity parking.** If the travel axis points up or down, the shuttle rests on the lower stop and harvests nothing. The module is laid out with the travel axis across the width of the phone, which is horizontal when the phone is upright in a pocket or a hand.
- **Carry position is the main unknown.** With the phone upright in a trouser pocket, the axis across the phone sees mainly the side-to-side sway of the body, which may be close to the friction threshold. How much acceleration real carrying delivers along the axis has to be measured.
- **Integration.** Wallet and location hardware can run from the reserve only if the phone's power domains and security rules are designed for it.

## Integration requirements

These follow from the generator model. They apply to any phone the module goes into.

- **Keep conductive metal away from the shuttle faces.** A magnet array sliding past sheet metal is an eddy-current brake. The titanium alloy base and lid cost about 9% of the coils' damping. A 0.5 mm aluminium sheet lying directly on the lid would add about 3.5 times the coils' damping, and under the base about 1.5 times, which would stall most of the harvest. The same sheet 2 mm clear of the lid adds about 14%, and 3 mm clear about 3%. Chassis plates, shields and copper areas that pass closer than about 2 mm to the shuttle's swept area need a window or slots. Non-magnetic stainless steel is tolerable: 0.5 mm against the lid adds about 19%.
- **No ferromagnetic material nearby.** Steel or a soft-magnetic shield within a few millimetres pulls on the shuttle and holds it. A single 0.05 mm shield foil 0.3 mm above the magnets would pull with about 1.3 N, some ninety times the shuttle's weight. That is why the harvester has no one-sided shield.
- **Stray field.** The calculated flux density above the lid is about 170 millitesla at 1 mm, 15 at 5 mm, 2.4 at 10 mm and 0.33 at 20 mm. In the plane of the module it is about 0.55 millitesla at 30 mm from the harvester centre, 33 microtesla at 50 mm and 4 microtesla at 80 mm. Most of it changes as the shuttle moves: by about 0.45 millitesla at 30 mm, 19 microtesla at 50 mm and 2 microtesla at 80 mm. The compass sensor therefore belongs at the far end of the phone or needs correction, camera stabiliser sensors need distance, and low-coercivity magnetic-stripe cards may be affected if held against that part of the phone.
- **Accessory magnets.** A magnetic mount, wallet or charger placed over the harvester can hold the shuttle still. Harvesting stops while it is attached. The reserve and its two functions are unaffected.
- **Drop loads.** The housing is intended to keep shuttle impact loads out of the cell and the display. Its strength in a drop has not been analysed.

## Variations

The following are disclosed as part of the same design.

- A thinner harvester of 2.0 to 2.3 mm with thinner magnets, coils and gaps, for foldable phones, kept entirely within one rigid half.
- A Halbach magnet sequence in the shuttle: twelve 1.9 mm magnets whose magnetisation turns a quarter turn from one to the next, with the strong side toward the coils. On the same model it gives about 1.7 times the rectified output of the baseline. Its field on the lid side is much weaker, so an aluminium sheet against the lid adds about 17% of the coils' damping instead of several times.
- A second coil layer above the shuttle, or a two-phase coil set with its own rectifier, to collect more of the motion.
- Multilayer printed coils in place of wound coils.
- A full-bridge rectifier or an active rectifier using transistors in place of the doubler.
- Rolling elements or a ferrofluid film in place of sliding pads, to lower the friction threshold.
- A dense non-magnetic carrier such as tungsten alloy holding fewer magnets. An earlier layout of this design used a 24 x 7 x 1.2 mm tungsten carrier with four 2.5 x 6 x 1.2 mm magnets on a 5 mm pitch over two coils. Its moving mass was 2.95 g and, on the same model, it gave about 5 microwatts of AC power and under 1 microwatt rectified. It was dropped because it was heavier and delivered less.
- Soft-magnetic shields used as a balanced pair, one on each face, so that their pulls on the shuttle cancel.
- A planar eccentric rotor, a pendulum, or a two-axis shuttle in the same volume.
- Weak nonlinear centring of the shuttle by magnets or springs in place of a free shuttle.
- Piezoelectric or triboelectric elements at the travel stops, alone or in addition to the coils.
- A reserve-only build with no harvester, filled from the charger alone.
- A solid-state cell, a lithium-ion capacitor or a supercapacitor in place of the pouch cell.
- A dedicated GNSS receiver and antenna where the phone's own receiver cannot be isolated.
- Bluetooth Low Energy or ultra-wideband beaconing from the reserve, with or without a stored fix.
- Other credential uses of the reserved NFC energy, including transit passes, building access, identity documents and digital vehicle keys.
- A user-set or maker-set priority order between wallet and location.
- Parts distributed along a chassis edge on rigid-flex instead of the contiguous layout.
- The same reserve architecture in a watch, tablet, tracker tag, earbud case or other portable device.
- A user-replaceable or serviceable harvester module.

### Piezoelectric alternative

The coils and magnets can be replaced by piezoelectric beams that a sliding mass plucks as it passes.

- **Layout.** A non-magnetic proof mass of 1.5 to 3 g, for example tungsten alloy, slides on the same rails. Two to four piezoelectric bimorph beams, for example lead zirconate titanate about 8 x 1.5 x 0.3 mm, are fixed along the rails. A tooth on the mass bends each beam tip by about 0.07 mm and releases it. The beam then rings at its own frequency while a rectifier collects the charge. Magnets on the mass and on the beam tips can do the plucking without contact.
- **What it changes.** There is no coil layer, so the harvester can be about 2.3 mm thick, and there is no stray magnetic field unless magnets do the plucking. The output is several volts, so rectifier loss is small. It needs a buck-type harvesting charger in place of the boost type.
- **Estimate.** A beam of that size stores about 3 microjoules of strain energy per pluck at a stress of 30 MPa. A few plucks per pass at four passes per second is some tens of microwatts of mechanical input, of which a fraction becomes electrical. That is the same order as the electromagnetic baseline. It has not been modelled in detail.
- **Why it is not the baseline.** It is not lighter, because it still needs a proof mass. The ceramic beams are brittle, the pluck depth must be held to a few hundredths of a millimetre, and life over tens of millions of plucks is unproven.

## Parts list

| No. | Part | Qty | Material | Size (mm) | Mass (g) |
| --- | --- | --- | --- | --- | --- |
| H01 | Harvester base plate | 1 | Titanium Gr5 | 40 x 11 x 0.2 | 0.390 |
| H02 | Perimeter frame, 0.30 mm wall | 1 | Glass-filled LCP | 40 x 11 x 2.4 | 0.115 |
| H03 | Glide rail with running ledge | 2 | Glass-filled LCP | 39.4 x 1.2 x 2.25 | 0.212 |
| H04 | Coil carrier flex | 1 | Polyimide flex | 39.2 x 10.2 x 0.15 | 0.085 |
| H05 | Wound air-core coil | 4 | Enamelled copper | 5.7 x 7.6 x 0.35 | 0.264 |
| H06 | Shuttle frame | 1 | Titanium Gr5 | 24 x 7 x 1.2 | 0.140 |
| H07 | Magnet, alternating poles | 6 | NdFeB N52, Ni coated | 3.8 x 6.2 x 1.2 | 1.272 |
| H08 | Glide pad | 4 | PTFE-filled POM | 3 x 1 x 1.6 | 0.028 |
| H09 | Compliant travel stop | 2 | Silicone 40A | 2.7 x 9 x 1.5 | 0.084 |
| H10 | Harvester lid | 1 | Titanium Gr5 | 40 x 11 x 0.2 | 0.390 |
| E01 | Rigid-flex PCB, 4 layer | 1 | Polyimide / FR4 | 20 x 14 x 0.4 | 0.213 |
| E02 | Energy-harvesting power IC, AEM30940 class | 1 | QFN28 | 5 x 5 x 0.85 | 0.064 |
| E03 | Buck-boost regulator, TPS63900 class | 1 | WSON | 2.5 x 2.5 x 0.8 | 0.015 |
| E04 | Scheduler controller, SAM L21 class | 1 | Chip-scale package | 3 x 3 x 0.5 | 0.012 |
| E05 | Schottky diode, voltage doubler | 2 | SOD-923 class | 1 x 0.6 x 0.45 | 0.002 |
| E06 | Overvoltage clamp | 1 | SOD-923 class | 1 x 0.6 x 0.45 | 0.001 |
| E07 | Boost inductor, 10 microhenry | 1 | Ferrite | 2 x 1.6 x 1 | 0.016 |
| E08 | Converter inductor, 2.2 microhenry | 1 | Ferrite | 2 x 1.6 x 1 | 0.016 |
| E09 | Doubler reservoir capacitor | 2 | MLCC 0805 | 2 x 1.25 x 0.95 | 0.026 |
| E10 | Burst-support capacitor | 1 | MLCC 0805 | 2 x 1.25 x 0.95 | 0.013 |
| E11 | 32.768 kHz crystal | 1 | Ceramic / metal | 1.6 x 1 x 0.5 | 0.003 |
| E12 | Cell protection IC and FETs | 1 | DFN | 1.5 x 1.5 x 0.5 | 0.003 |
| E13 | Thermistor | 1 | NTC 0402 | 1 x 0.5 x 0.5 | 0.001 |
| E14 | Low-leakage rail switch | 2 | WLCSP | 1.5 x 1.5 x 0.5 | 0.006 |
| E15 | Power-off signal isolator | 1 | X2QFN | 2 x 1.4 x 0.5 | 0.004 |
| E16 | Resistors and capacitors | 10 | Chip passives | 1 x 0.5 x 0.5 | 0.010 |
| E17 | Board-to-board connector to phone | 1 | LCP + Cu alloy | 6 x 1.6 x 0.8 | 0.023 |
| E18 | Host charger, BQ25100 class | 1 | WLCSP | 1.6 x 0.9 x 0.5 | 0.002 |
| C01 | Reserve cell, 10 mAh, 3.7 V | 1 | Li-ion pouch | 20 x 12 x 1.5 | 0.702 |
| C02 | Cell tab | 2 | Al / Ni foil | 2 x 1.5 x 0.1 | 0.004 |
| C03 | Cell adhesive and insulation | 1 | PSA / PI film | 18 x 10 x 0.05 | 0.011 |
| F01 | Flex tail, generator to rectifier | 1 | Polyimide flex + Cu | 6 x 2.2 x 0.12 | 0.003 |
| F02 | Flex bridge, board to cell | 1 | Polyimide flex + Cu | 2.6 x 7 x 0.12 | 0.005 |

Mass is the total for the quantity shown, computed from model volume and material density. The modelled total is 4.135 g, which leaves out adhesives, solder and coatings. The reserve cell is a custom part, not a catalogue item. The electronic parts are an allocation for size and mass, not a bill of materials taken from a schematic.

## Prior work

Motion energy harvesting in portable electronics is established, including wristwatches with motion-driven generators and electromagnetic harvesting with printed coils (for example US 8,193,781 B2). Sliding-magnet generators and plucked piezoelectric harvesters are described in the research literature. Phones already keep selected NFC credentials and offline finding available for a limited time after shutdown. This disclosure does not claim those ideas. It discloses the specific combination and design described above.

## Design files

The 3D model (Blender), the parametric script that generates and checks it, the parts list, the generator model with its printed results, and the renders are published with this document under the CERN Open Hardware Licence Version 2 - Permissive.

## No warranty and no affiliation

This design is provided without any express or implied warranty. It has not been built, tested or certified. Product and company names are used only to identify reference components and dimensions. This work is not affiliated with or endorsed by any phone maker or component supplier.
