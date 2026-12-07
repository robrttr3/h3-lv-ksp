# Running the in-game probes

These are test-only sources. Build the flight probe against the managed assemblies of a disposable KSP 1.12.5 installation. Build the optional Duna probe against that installation and MechJeb 2.15.3. Put the resulting assemblies in a separate test-only folder under the copy's GameData.

The flight probe accepts a UTF-8 `h3-qa-request.txt` at the game root with one H3 craft filename per line. Craft must be in `saves/default/Ships/VAB`. Open the isolated `default` sandbox at the Space Center for the queue to begin. An empty `h3-qa-autostart` marker allows the test agent to open that sandbox from the main menu. Remove the pending request file to prevent any further launch. Only the test game contains the probe. Drive the game with the usual player controls in an installation without either probe.

The driver logs launchpad mass, liftoff thrust and tilt, engine and separation events, steering response and the orbital result to `h3-flight-qa.log`. Successful parking-orbit runs create `h3-LKO-*.sfs` snapshots. The driver retains the Duna surveyors for the transfer test. For other demonstrations, it switches to the released payload and checks its CommNet link, controllability and response to pitch input. Screenshots appear under `H3Evidence`.

To repeat the payload check from a saved orbit, place the vessel name in `h3-qa-payload-check.txt` at the game root. The test opens the matching local orbit snapshot, stages the payload ring and checks for a link over one orbit.

An empty `h3-qa-daylight` file asks the driver to wait for daylight using stock time warp at the Space Center. The driver takes rear and side plume captures in flight and records the upper-stage Waterfall throttle value alongside actual thrust.

For a compatibility flight in the full mod stack, create an empty `h3-qa-personal-install` file before launching KSP with the temporary flight probe. The marker selects the separate `H3 Plume QA` sandbox. Put the test craft in `saves/H3 Plume QA/Ships/VAB` and add the `h3-qa-autostart` marker. The probe creates that sandbox on startup if needed. Remove the test DLL and the remaining `h3-qa-*` markers when finished.

The optional Duna probe uses MechJeb to plan and execute a maneuver with the loaded test craft's own propulsion. In the disposable test game, add the MechJebCore part module to `H3avionicsRcs` (or `H3avionics` for legacy craft) with a local ModuleManager patch. Put the name of a craft already in Kerbin parking orbit, exactly as shown in the Tracking Station, in `h3-duna-request.txt` at the game root. The probe consumes that request at the Space Center after the ascent queue has finished and logs the measured propellant use and patched-conics result to `h3-duna-qa.log`.
