# H3 development flight tests

The vehicle performance table records the 0.1.4 flights. The plume comparison below covers 0.1.5 and 0.1.6.

The baseline flights ran on 5–6 December 2026 in an isolated copy of Kerbal Space Program 1.12.5.3190 for Windows, using Simple Adjustable Fairings 1.12.0, Waterfall 0.11.0 and ModuleManager 4.2.3. The test driver uses the game's standard flight controls, SAS and staging.

## H3-24W and ML5 integration flight

One 0.2.1 flight on 8 December 2026 used the player's modded KSP 1.12.5 installation and the **FoxLukewarm - Experimental Features** TUFX profile. The premade **H3-24W - Wide Duna Surveyor - ML5** craft flew in a dedicated sandbox. The QA copy started with empty liquid tanks and a nearly depleted avionics battery. It carried the stock craft's four SRB-3s, wide fairing, 4.5 t payload and all eight ML5 parts. Flight used normal staging and controls.

| Check | Observed outcome |
|---|---|
| Ground power | Charged the avionics battery from 2.2 to 105.6 EC with fueling disabled, and later to its 240 EC capacity. |
| Fueling | Filled both stages with ground power initially disabled. Both tanks stopped filling on command, then resumed and reached capacity. The core took 2,340 LiquidFuel and 2,860 Oxidizer. The upper stage took 540 LiquidFuel and 660 Oxidizer. |
| Umbilicals and hold-downs | Both umbilicals stowed and disabled the fuel and power controls. Both LE-9s produced a combined 468.2 kN while the platform still held the vehicle. |
| Four-booster liftoff | ML5 released when the SRB-3s ignited. Liftoff thrust reached 1,299 kN with 0.04° of tilt. All eight ground parts stayed together on the pad, and the vehicle cleared the tower. |
| Booster separation and ascent | The automated ascent lost speed and exceeded 120° angle of attack before SRB separation at T+74.2 s. KSP logged one booster explosion immediately after separation. Its immediate cause was unconfirmed. |
| Upper-stage structure and ignition | The core and interstage cleared at T+167.0 s. The thrust frame stayed on the upper stage, with the LE-5B-3 still attached to it. The engine developed 27.4 kN at 14.4 km with its Waterfall plume visible. |
| Flight outcome | The upper stage peaked at about 15.1 km and hit the ocean at T+252.5 s. Fairing jettison, coast attitude control and the brighter gas-jet effect, vacuum restart, orbital insertion, and payload deployment remain unverified in this run. |

The test installation included the local gas-jet visibility adjustment. Only the documentation and captures from this flight are included in this repository update.

[Connected on ML5](Screenshots/H3-24W-ML5-pad.png) · [Liftoff](Screenshots/H3-24W-ML5-liftoff.png) · [Exposed thrust frame and LE-5B-3](Screenshots/H3-24W-upper-stage.png)

## Waterfall comparison

The original sandbox and the main installation both loaded Waterfall 0.11.0. The main installation also loaded Stock Waterfall Effects. Its resolved LE-9 config uses the Vector's `stock-hydrolox-lower-2` and `stock-hydrolox-core-2` templates. The original sandbox used the stock particle fallback on the LE-9 and Waterfall on the LE-5B-3.

After adding Stock Waterfall Effects to the sandbox, the 0.1.5 flight reproduced the faint LE-5B-3 plume at atmospheric ignition with 39.2 kN of thrust and at vacuum restart with 112.0 kN. The configured Waterfall brightness controller took about 22 seconds to move from zero to full at its original response rate. The revised controller matched thrust in the follow-up with Deferred and Scatterer, but the plume still nearly disappeared from the side at full throttle. The final configuration adds a depth-tested violet trail to the volume. It widens the LE-9 bell core independently of its downstream jet.

With the revised 0.1.6 plume, the sandbox 30S showed three separate LE-9 jets with bright bell interiors. The LE-5B-3 trail was visible in profile with the engine firing at 112 kN at both 42.9 km and 81.6 km. The flight reached 80.1 × 85.9 km from the pad with 1,467 m/s of reserve. The separated Kiku Pathfinder established a CommNet link and turned 117.9° under its own control.

## Main installation

The 0.1.6 flight used the player's existing KSP installation and its full mod stack, including Waterfall, Stock Waterfall Effects, Waterfall ReStock, Deferred and Scatterer. It ran from the pad in the separate `H3 Plume QA` sandbox. The LE-9 retained the pink and blue Vector jets and visible metal rims. The upper stage lit at T+113.3 s and the fairing opened at T+116.9 s. The LE-5B-3 glow extended inside the nozzle, and its blue-violet trail was visible in profile at 42.9 km during ascent and 80.7 km during the vacuum restart, both at 112 kN. [LE-9 ascent](Screenshots/H3%200.1.6%20LE-9%20ascent.png) · [LE-5B-3 in atmosphere](Screenshots/H3%200.1.6%20LE-5B-3%20atmospheric%20plume.png) · [LE-5B-3 at vacuum restart](Screenshots/H3%200.1.6%20LE-5B-3%20vacuum%20plume.png).

The 30S reached 79.9 × 86.7 km with 1,473 m/s in reserve. The detached Kiku Pathfinder acquired a CommNet link and turned 117.3° in the steering check. The launch, staging, restart and insertion used the vehicle's engines and standard flight controls without the cheat menu.

## Measured results

| Demonstrator | Payload | Pad mass | Liftoff TWR | Achieved orbit | Insertion reserve | Observed outcome |
|---|---:|---:|---:|---|---|---|
| H3-30S Kiku Pathfinder | 3.50 t | 49.350 t | 1.482 | 80.1 × 85.9 km | 1,470 m/s | Passed the 0.1.4 pad-to-orbit regression. Three LE-9s started before clamp release. Initial tilt was 0.09°. Verified core clearance, upper-stage ignition, fairing jettison, circularization, and independent payload control after separation. |
| H3-22S Kirameki Relay | 7.00 t | 69.295 t | 1.322 | 79.9 × 84.2 km | 979 m/s | Passed the 0.1.4 pad-to-orbit regression. Both SRBs separated at T+73.0 s. The core cleared, the upper stage lit and the fairing opened in order. The upper stage restarted for insertion and released Kirameki under independent control. |
| H3-22L Ibuki Observatory | 7.00 t target | Unmeasured | Unmeasured | Unverified | Unavailable | Craft generated and statically checked. |
| H3-24S Daichi Observatory | 11.00 t target | Unmeasured | Unmeasured | Unverified | Unavailable | Craft generated and statically checked. |
| H3-24L Daichi Observatory | 11.00 t target | Unmeasured | Unmeasured | Unverified | Unavailable | Earlier build loaded in the VAB, saved successfully and lifted off with two main engines and four boosters. |
| H3-24W Wide Cargo Demonstrator | 11.00 t target | Unmeasured | Unmeasured | Unverified | Unavailable | Craft generated and statically checked. |

Liftoff TWR is the ratio of measured running thrust to the vessel weight in the first few seconds after clamp release. Pad mass includes the clamps. At 10 km the 30S held 63.7° pitch against a target of 63.1°, with 2.6° angle of attack. The 30S insertion ended with 2.844 t of upper-stage propellant, 0.30° inclination and a peak dynamic pressure of 20.66 kPa. The 22S used a 14° climb during the early upper-stage burn at low dynamic pressure, then switched back to stock prograde SAS. Its insertion ended with 2.714 t of upper-stage propellant, 0.11° inclination and a peak dynamic pressure of 16.95 kPa. Both launchers reached orbit from the pad using their own staged propulsion and standard game controls.

## Payload models and fit

The static checks cover 23 part definitions, 23 original meshes, 14 craft and three original eight-second engine loops. The seven payload models have individual silhouettes, and the complete payload surfaces clear the fairing profile on each supplied craft. [Payload models rendered from the editable Blender file](Screenshots/H3%20demonstration%20payloads.png).

## Payload control and CommNet

The player replay shows Kiku Pathfinder separating in a 201.0 × 201.4 km orbit on the earlier build. Its part window shows a 5 k antenna and no reported CommNet signal. The revised probe catalog uses 5 M–15 G direct antennas, three-axis reaction wheels and onboard electric generation. The automated test save lacked the stock scenario that starts CommNet. After restoring it in the isolated test save, the detached, one-part Kiku connected to CommNet and turned 118.3° in five seconds using its 0.55 kN·m wheel. After the fresh pad launches, Kiku steered through 117.9° and Kirameki through 126.8°. Both detached probes had a CommNet link. [KSP CommNet modding notes](https://forum.kerbalspaceprogram.com/topic/156251-commnet-notes-for-modders/)

## Fairing staging

The 30S separated the core at T+111.7 s, staged the LE-5B-3 at T+113.3 s and jettisoned the fairing at T+114.9 s with 39.1 kN of upper-stage thrust. The 22S followed the same order at T+167.0, T+168.6 and T+170.2 s, with 39.2 kN at fairing release. KSP reported both payloads shielded before jettison and unshielded afterward. The test driver checks the stage index and shielding change before marking jettison successful.

## Upper-stage nozzle and exhaust

The original dark circle was visible during a 39 kN burn at 35.6 km. Turning off the inherited exhaust cylinders removed it. A separate capture with the exhaust off shows the recessed chamber face. A mesh check of the final bell and lip traced 1,296 rays from three aft viewpoints and found an opaque engine surface along each path. The revised violet plume filled the bell exit on the 22S at 37.1 km and on the 30S during restart at 81.0 km and 112 kN. [Atmospheric close-up](Screenshots/H3%20LE-5B-3%20plume%20at%2037%20km.png) · [Vacuum close-up](Screenshots/H3%20LE-5B-3%20plume%20in%20vacuum.png)

## Other checks

- The 30S and 22S payloads reported aerodynamically shielded at the pad and no longer shielded after fairing deployment. The 30S used the LE-5B-3 for ascent, coasted, and then resumed thrust for circularization.
- KSP loaded the nine custom audio assets. The LE-5B-3 has 112 kN configured vacuum thrust. The new running loop emphasizes broadband low-frequency exhaust and uses a nearly fixed playback pitch.
- An early run exposed missing decoupler effect groups, a Waterfall random controller binding and stock variant drag-cube messages. The configuration was corrected. The stock maneuver-tool UI also produced startup exceptions when invoked directly by the automated sandbox launcher. The driver disables that UI for its test flights.
- The initial 0.1.4 test driver started the 30S circularization too early and attempted a 22S fairing command too soon after upper-stage ignition for KSP to accept it. The follow-up flights verified the revised coast timing and staging interval.
- The player supplied a capture of Duna Surveyor and its upper stage in a 68.5 × 81.0 km Duna orbit, with the stage display showing 68 m/s remaining before payload release. This is a player flight. Orbital and interplanetary performance for Wide Duna Surveyor remains unverified.

The images in `Documentation/Screenshots` include KSP captures from the tests and a Blender render of the individual payload meshes.

