# H3 Launch Vehicle

**A modular recreation of Japan’s H3 launch vehicle for Kerbal Space Program 1.12.5.**

Build an H3 around your payload, prepare it on Tanegashima’s ML5 launch platform, and fly it with standard KSP staging. The pack recreates the JAXA and Mitsubishi Heavy Industries vehicle at roughly 60% scale for Kerbin, with a 3.125 m core, original models and textures, and Waterfall effects for both liquid engines and the upper-stage attitude jets.

[Installation](#installation) · [Vehicle lineup](#the-vehicle) · [ML5 launch operations](#launch-from-ml5)

![H3 lifting off from ML5 between two lightning towers as exhaust rolls across the launchpad](Documentation/Screenshots/H3-ML5-liftoff-player.png)

*H3-24W lifting off from ML5 in modded KSP.*

## The vehicle

- **Six launcher configurations.** Fly two or three LE-9 engines with zero, two, or four SRB-3 boosters. Choose a short, long, or wide fairing with mission-inspired liveries and separating shells.
- **Detailed, restartable upper stage.** The LE-5B-3 mounts below an exposed LOX dome, thrust frame, and feedlines. Eight gas jets provide pitch, yaw, and roll control during coast, with a small backup reaction wheel in the avionics ring.
- **28 premade craft.** Every launcher has a stock-clamp and an ML5 edition. Payload-free builds leave a 1.25 m interface for your own mission. Seven demonstration payloads include onboard power, SAS, and direct CommNet antennas.

| Configuration | LE-9 | SRB-3 | Fairing | Included demonstration payloads |
|---|---:|---:|---|---|
| H3-30S | 3 | 0 | Short | Kiku Pathfinder, 3.5 t |
| H3-22S | 2 | 2 | Short | Kirameki Relay, 7 t |
| H3-22L | 2 | 2 | Long | Ibuki Observatory, 7 t |
| H3-24S | 2 | 4 | Short | Daichi Observatory, 11 t |
| H3-24L | 2 | 4 | Long | Daichi Observatory, 11 t · Duna Surveyor, 4.5 t |
| H3-24W | 2 | 4 | Wide | Wide Cargo Demonstrator, 11 t · Wide Duna Surveyor, 4.5 t |

<p align="center">
  <img src="Documentation/Screenshots/H3-LE9-ascent-player.png" width="50%" alt="Two LE-9 engines firing as H3 climbs above Kerbin">
  <img src="Documentation/Screenshots/H3-fairing-separation-player.png" width="37%" alt="Two fairing shells separating to reveal the H3 payload above Kerbin">
</p>

## Launch from ML5

The Yoshinobu pad set includes the **ML5 Movable Launcher**, a stationary service mast, two animated orange umbilicals, a pair of lightning towers, a service yard, and flame-trench walls. Every `- ML5` craft comes with the full set attached. Four reusable subassemblies let you bring the full complex, a smaller launch setup, or a standalone lightning tower to your own builds.

1. Open the **ML5 Movable Launcher** part action window. Use **Start Fueling** to fill both liquid stages and **Enable Ground Power** to charge the vehicle independently.
2. Select **Disconnect and Retract Umbilicals** and wait for **Stowed**. Fuel and power cut off as soon as the hoses disconnect.
3. Stage the LE-9s while the hold-downs are engaged. Stage again to release the launcher and, on equipped variants, ignite the SRB-3s. The ground hardware stays with the platform.

On a custom build, attach ML5 to the center ground node on the thrust skirt. Use the **Two boosters** layout for the 22-series and **Zero or four boosters** for the 30- and 24-series. After core separation, press **R** to enable the upper-stage attitude jets. [Upper-stage and ML5 guide](Documentation/Upper%20Stage%20and%20ML5.md)

## Installation

**Game version** — Kerbal Space Program 1.12.5. No DLC is required.

1. Install **Simple Adjustable Fairings** for fairing separation and shielding. Install **ModuleManager** and **Waterfall** for the custom exhaust effects. [Simple Adjustable Fairings 1.12.0](https://github.com/blowfishpro/SimpleAdjustableFairings/releases/tag/v1.12.0) · [ModuleManager 4.2.3](https://forum.kerbalspaceprogram.com/topic/50533-18x-112x-module-manager-423-march-03th-2023/) · [Waterfall 0.11.0](https://github.com/KSPModStewards/Waterfall/releases)
2. Download or clone this repository. Copy `GameData/H3LaunchVehicle` into your KSP `GameData` folder. The fairing livery and ML5 ground-equipment plugins are included, and ML5 needs no additional launch-pad mod.
3. Copy the craft you want from `Ships/VAB` to `saves/<save>/Ships/VAB`. Copy the optional subassemblies from `Ships/Subassemblies` to `saves/<save>/Ships/Subassemblies`. Search for **H3** in the VAB to build your own launcher.

Existing craft can continue to use the original upper-stage parts. For the new propulsion frame and gas jets, load an updated premade craft or follow the conversion instructions. [Craft migration guide](Documentation/Upper%20Stage%20and%20ML5.md#migrating-a-custom-craft)

## Documentation and development status

In the 0.2.1 H3-24W test, ML5 fueled and powered the vehicle, retracted its umbilicals, and released the four-booster vehicle, which cleared the tower. The upper stage separated and ignited. The flight fell short of orbit after losing speed during the automated ascent. Fairing jettison and upper-stage coast control on this build still need flight verification. [Flight test report](Documentation/Flight%20Tests.md)

- [Flight guide](Documentation/Flight%20Guide.md)
- [Change history](CHANGELOG.md)
- [Building and editing the mod](Documentation/Building.md)
- [Vehicle references and credits](Documentation/References.md)
- [MIT license for original contributions](LICENSE)

The repository includes the editable Blender parts library, source textures, asset generators, and plugin source.
