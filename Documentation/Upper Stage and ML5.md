# H3 upper stage and ML5

## Upper-stage propulsion and guidance

The open-aft propellant tank joins the separate propulsion structure above the unchanged LE-5B-3. The frame carries the exposed insulated LOX dome, thrust collar, diagonal braces, feedlines, valves and two groups of four gas jets. The enlarged interstage skirt encloses the equipment on the pad and separates using the original decoupler attachment and staging. Its upper extension ends below the new tank flange.

JAXA photographs show the insulated gas-jet tank being installed. The public investigation appendix identifies hydrazine and diagrams eight thrusters. The mod uses stock Monopropellant and approximates the installed nozzle orientations where the references do not show them. The gas jets are tuned for gameplay at 0.16 kN per jet, 220 seconds of vacuum specific impulse and 12.5 units of propellant. [JAXA installation photo](https://www.rocket.jaxa.jp/rocket/h3/pickupPhoto/detail_20230204.html) · [JAXA cutaway](https://global.jaxa.jp/activity/pr/brochure/files/rocket09.pdf#page=2) · [JAXA technical appendix](https://www.mext.go.jp/content/20221111-mxt_uchukai01-000025925_2.pdf#page=25) · [MHI structure and captive-firing photographs](https://www.mhi.com/jp/technology/review/sites/g/files/jwhtju2326/files/tr/pdf/e584/e584040.pdf#page=5).

After core separation, press **R** to enable the attitude jets. Stock SAS and manual rotation can use the jets even with the LE-5B-3 shut down. Translation commands are disabled. The stock RCS allocation can produce a small lateral impulse during pitch or yaw, depending on payload and center of mass. The gas-jet avionics ring retains 0.18/0.18/0.15 kN·m of backup wheel authority. Each Waterfall effect follows its own nozzle's actual thrust and uses no smoke particles.

The open tank still holds 540 LiquidFuel and 660 Oxidizer. The tank and frame total 1.63 t dry. A full Monopropellant supply brings them to 1.68 t, matching the original tank's mass before liquid propellant. The LE-5B-3 part, 112 kN vacuum thrust, attachment height, and 0.1.7 plume are preserved. Flight performance with the changed mass distribution remains to be verified.

### Migrating a custom craft

Existing craft can continue using the original `H3upper`, `H3interstage` and `H3avionics` parts. To upgrade a copy in the VAB, fit the new gas-jet avionics ring, open-aft tank, propulsion structure and LE-5B-3 in that order. Mate the new Propulsion Frame interstage to the LE-5B-3's bottom node. The series totals the previous stack height and uses the same outer interfaces. Set core separation first, upper-stage ignition next, then fairing deployment and payload release. The premade craft already use that arrangement.

## Launch platform and tower

ML5 follows the supplied H3-30S launch reference, the photos and the manufacturer’s explanation of the open deck and four retracting hold-downs. The mod's pivoting jaws, hose travel and service-panel placement are visual approximations. The rocket sits within the deck opening. The white mast, blue band, pipework and lattice tops remain on the platform as the two flexible hoses withdraw. [H3-30S footage](https://youtu.be/EFElTQhFrdw?t=13) · [JAXA ground equipment photos](https://www.rocket.jaxa.jp/rocket/h3/groundEquipment.html) · [MHI ML5 overview](https://www.mhi.com/group/mhims/research/site/story/column_0004.html) · [Modular Launch Pads technical reference](https://spacedock.info/mod/1767/AlphaMensae%27s%20Modular%20Launch%20Pads).

Install the included `GameData/H3LaunchVehicle` folder. Copy `Ships/VAB` and `Ships/Subassemblies` into the corresponding folders for the sandbox save where you want the new craft. The **- ML5** editions include two red-and-white lightning towers at the Lightning sockets, a service yard at the outboard Yard node and flame-trench walls at the Duct node. All six configurations also have tower-free editions. To place the infrastructure on a custom H3, use a subassembly and align the platform's top node with the thrust skirt's center ground node. Choose **Two boosters** on ML5 for a 22-series configuration or **Zero or four boosters** for a 30- or 24-series configuration.

1. In the VAB, adjust the core and upper liquid tanks and batteries to the desired starting amounts. Leave booster SolidFuel at its launch amount.
2. On the pad, open ML5's part action window. **Enable Ground Power** charges the connected rocket. **Start Fueling** fills the two H3 liquid tanks across the interstage. Both controls can operate independently and each has a stop control.
3. Use **Disconnect and Retract Umbilicals** before staging. Fuel and power stop immediately. Wait for **Stowed**. Fueling, power and retraction also have assignable actions.
4. Stage the LE-9s while the stock-derived clamp is holding the vehicle. Confirm the engines are running before staging ML5. On equipped craft that next stage starts the SRB-3s as the platform releases. There is no added release impulse. Keep the rocket as the active vessel.

The included `H3GroundEquipment.dll` uses the stock LaunchClamp class for attachment and release. It fills only tanks and batteries on the connected vessel and stops supplying resources on disconnection. The plugin also animates the hose meshes and hold-downs. The launch uses normal staging. There is no additional countdown controller or dedicated deluge plume. Existing installed ground effects can handle pad steam without duplicating an engine plume. Modular Launch Pads is a reference and does not have to be installed.

## Verification for 0.2.0

The package was built against the main KSP 1.12.5 installation. The asset checks cover 35 parts, 34 part meshes, eight gas-jet transforms, 28 craft and four ground subassemblies. The attachment and staging checks preserve the LE-5B-3 position and confirm distinct ML5 layouts. The comparison against 0.1.7 confirms the upper-stage plume assets and main engine definitions are byte-identical. The personal graphics reference remains FoxLukewarm Experimental in the full installed mod stack.

No autonomous in-game tests were run for 0.2.0. The enclosed model previews are offline renders. VAB loading, live fueling, cutoff, launch release, collisions and exhaust heating, SAS and jet pulses, heavy-payload steering, powered restart and Trans-Duna performance remain unverified in-game. The development flight evidence in the earlier report applies to those earlier builds only.
