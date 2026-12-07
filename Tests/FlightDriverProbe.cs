// Test-only flight controller with a dedicated save for full-stack compatibility checks.
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using KSP.UI.Screens;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.Instantly, true)]
public sealed class H3FlightDriverProbe : MonoBehaviour
{
    private Vessel vessel;
    private string active;
    private string safeName;
    private int phase;
    private double phaseTime;
    private double start;
    private double report;
    private double maxAoA;
    private double maxQ;
    private double afterResult;
    private string testSave;
    private Quaternion padRotation;
    private double menuSeen = -1;
    private bool boosterFlight;
    private bool upperClimbHold;
    private double fairingReleasedAt;
    private int fairingStage;
    private bool corePlumeCaptured;
    private bool upperPlumeCaptured;
    private bool upperProfileCaptured;
    private double nozzleCameraAt;
    private double vacuumCameraAt;
    private double profileCameraAt;
    private double vacuumProfileCameraAt;
    private double coreCameraAt;
    private bool plumeMatrix;
    private bool padPlumeCaptured;
    private bool midPlumeCaptured;
    private bool highPlumeCaptured;
    private bool coastPlumeCaptured;
    private double coreCloseAt;
    private double peakGimbal;
    private double peakAlignmentError;
    private Part releasedPayload;
    private Vessel probe;
    private Quaternion probeHeading;
    private double probeTurn;
    private const double TargetAp = 91000;
    private const string ComparisonStand = "H3 - Plume Comparison";
    private static string Root { get { return KSPUtil.ApplicationRootPath; } }
    private static double UT { get { return Planetarium.GetUniversalTime(); } }

    public void Awake()
    {
        DontDestroyOnLoad(this);
        testSave = File.Exists(Path.Combine(Root, "h3-qa-personal-install")) ? "H3 Plume QA" : "default";
        plumeMatrix = File.Exists(Path.Combine(Root, "h3-qa-plume-matrix"));
        Application.runInBackground = true;
    }

    public void Update()
    {
        string request = Path.Combine(Root, "h3-qa-request.txt");
        if (HighLogic.LoadedScene == GameScenes.MAINMENU && menuSeen < 0)
            menuSeen = Time.realtimeSinceStartup;
        if (HighLogic.LoadedScene == GameScenes.MAINMENU &&
            Time.realtimeSinceStartup - menuSeen > 4 &&
            File.Exists(request) && File.Exists(Path.Combine(Root, "h3-qa-autostart")))
        {
            string marker = Path.Combine(Root, "h3-qa-autostart");
            File.Move(marker, marker + "." + DateTime.UtcNow.Ticks);
            Game saved = GamePersistence.LoadGame("persistent", testSave, true, true);
            if (saved == null && testSave == "H3 Plume QA")
            {
                var mode = Game.Modes.SANDBOX;
                var parameters = GameParameters.GetDefaultParameters(mode, GameParameters.Preset.Normal);
                saved = GamePersistence.CreateNewGame(testSave, mode, parameters, "H3LaunchVehicle/Flags/Japan",
                                                       GameScenes.SPACECENTER, EditorFacility.VAB);
                GamePersistence.SaveGame(saved, "persistent", testSave, SaveMode.OVERWRITE);
            }
            if (saved != null)
            {
                HighLogic.SaveFolder = testSave;
                saved.startScene = GameScenes.SPACECENTER;
                HighLogic.CurrentGame = saved;
                saved.Start();
            }
            return;
        }
        if (HighLogic.SaveFolder != testSave) return;
        if (HighLogic.LoadedScene == GameScenes.SPACECENTER && active == null)
        {
            if (TryLoadPayloadCheck()) return;
            if (!File.Exists(request)) return;
            if (!ReadyForDaylightLaunch()) return;
            string[] pending = File.ReadAllLines(request).Select(x => x.Trim())
                                   .Where(x => x.Length != 0).ToArray();
            File.Move(request, request + "." + DateTime.UtcNow.Ticks);
            if (pending.Length == 0) return;
            string file = pending[0];
            if (pending.Length > 1) File.WriteAllLines(request, pending.Skip(1).ToArray());
            if (!file.StartsWith("H3-", StringComparison.Ordinal) || file != Path.GetFileName(file)
                || !file.EndsWith(".craft", StringComparison.Ordinal)) return;
            string path = Path.Combine(Root, "saves", testSave, "Ships", "VAB", file);
            if (!File.Exists(path)) return;
            active = file;
            safeName = file.Substring(0, file.Length - 6);
            phase = 0;
            vessel = null;
            Log("LAUNCH_REQUEST file={0}", file);
            FlightDriver.StartWithNewLaunch(path, "H3LaunchVehicle/Flags/Japan",
                                            "LaunchPad", new VesselCrewManifest());
        }
        else if (HighLogic.LoadedSceneIsFlight && active != null)
        {
            if (phase == 90 && Time.realtimeSinceStartup > afterResult)
            {
                active = null;
                HighLogic.LoadScene(GameScenes.SPACECENTER);
            }
        }
    }

    public void FixedUpdate()
    {
        if (active == null || phase == 90 || !HighLogic.LoadedSceneIsFlight || !FlightDriver.flightStarted)
            return;
        try { Advance(); }
        catch (Exception exception) { End("HARNESS_EXCEPTION " + exception); }
    }

    private void Advance()
    {
        if (safeName == ComparisonStand)
        {
            AdvanceStand();
            return;
        }
        if (phase == -1)
        {
            vessel = FlightGlobals.ActiveVessel;
            if (vessel == null || !vessel.loaded || vessel.packed || vessel.vesselName != safeName)
                return;
            start = UT;
            releasedPayload = FindPayload();
            if (releasedPayload == null || vessel.orbit.PeA < 75000 || !FlightGlobals.ready)
            {
                End("PAYLOAD_CHECK_ORBIT_OR_PROBE_UNAVAILABLE");
                return;
            }
            ManeuverTool maneuverUi = FindObjectOfType<ManeuverTool>();
            if (maneuverUi != null) maneuverUi.enabled = false;
            FlightInputHandler.state.mainThrottle = 0;
            Stage("PAYLOAD_RELEASE");
            SetPhase(10);
            return;
        }
        if (phase >= 10 && phase <= 12)
        {
            CheckReleasedPayload();
            return;
        }
        if (vessel == null && phase > 0) { End("VESSEL_LOST"); return; }
        if (phase == 0)
        {
            vessel = FlightGlobals.ActiveVessel;
            if (vessel == null || !vessel.loaded || vessel.packed || vessel.parts.Count < 7) return;
            if (!vessel.vesselName.StartsWith("H3-", StringComparison.Ordinal)) return;
            ManeuverTool maneuverUi = FindObjectOfType<ManeuverTool>();
            if (maneuverUi != null) maneuverUi.enabled = false;
            boosterFlight = Parts("H3srb3") > 0;
            upperClimbHold = false;
            start = UT;
            maxAoA = maxQ = 0;
            report = 0;
            fairingReleasedAt = -1;
            corePlumeCaptured = upperPlumeCaptured = false;
            coreCameraAt = 0;
            coreCloseAt = 0;
            coastCameraAt = 0;
            padPlumeCaptured = midPlumeCaptured = highPlumeCaptured = coastPlumeCaptured = false;
            peakGimbal = peakAlignmentError = 0;
            upperProfileCaptured = false;
            nozzleCameraAt = -1;
            vacuumCameraAt = -1;
            profileCameraAt = vacuumProfileCameraAt = 0;
            releasedPayload = null;
            probe = null;
            vessel.ActionGroups.SetGroup(KSPActionGroup.SAS, true);
            vessel.Autopilot.SetMode(VesselAutopilot.AutopilotMode.StabilityAssist);
            padRotation = vessel.ReferenceTransform.rotation;
            Log("PAD name={0} mass_t={1:F3} parts={2} boosters={3} payload={4}",
                vessel.vesselName, vessel.GetTotalMass(), vessel.parts.Count, Parts("H3srb3"),
                PayloadStatus());
            Capture("01-pad");
            SetPhase(1);
            return;
        }
        if (vessel.state == Vessel.State.DEAD || Parts("H3avionics") + Parts("H3avionicsRcs") != 1)
        {
            End("CONTROL_LOST");
            return;
        }
        if (UT - start > 1000)
        {
            End("TIME_LIMIT");
            return;
        }

        Vector3 up = (vessel.CoM - vessel.mainBody.position).normalized;
        Vector3 east = Vector3.Cross(up, vessel.mainBody.transform.up).normalized;
        Vector3 surface = vessel.srf_velocity.normalized;
        Vector3 forward = vessel.ReferenceTransform.up;
        float speed = (float)vessel.srfSpeed;
        double q = vessel.dynamicPressurekPa;
        double aoa = Vector3.Angle(forward, surface);
        if (speed > 50 && q > 1)
            maxAoA = Math.Max(maxAoA, aoa);
        maxQ = Math.Max(maxQ, q);
        double ap = vessel.orbit.ApA;
        double pe = vessel.orbit.PeA;
        double alt = vessel.altitude;
        if (plumeMatrix && phase <= 5) CheckCorePlume(alt);
        if (!corePlumeCaptured && phase == 4 && alt >= 5300)
        {
            corePlumeCaptured = true;
            var coreEngine = vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>())
                .First(m => m.engineID == "le9");
            Transform coreExit = coreEngine.part.FindModelTransform("thrustTransform");
            FlightCamera.fetch.TargetActiveVessel();
            FlightCamera.fetch.setModeImmediate(FlightCamera.Modes.FREE);
            FlightCamera.fetch.SetCamCoordsFromPosition(vessel.CoM + coreExit.forward * 23f -
                                                         coreExit.right * 36f - coreExit.up * 12f);
            FlightCamera.fetch.SetDistanceImmediate(44f);
            coreCameraAt = UT;
        }
        if (coreCameraAt > 0 && UT - coreCameraAt > 1.5)
        {
            Capture("02b-LE9-plume");
            coreCameraAt = -UT;
        }
        if (coreCameraAt < 0 && UT + coreCameraAt > 1)
        {
            RestoreFlightCamera();
            coreCameraAt = 0;
        }
        if (UT > report && phase >= 3)
        {
            report = UT + 20;
            Log("STATE t={0:F1} phase={1} alt_m={2:F0} ap_m={3:F0} pe_m={4:F0} speed={5:F0} q_kPa={6:F1} aoa={7:F1} stage={8} throttle={9:F2} fuel_t={10:F3} pitch={11:F1} target={12:F1} gimbal={13:F2}deg",
                  UT - start, phase, alt, ap, pe, speed, q, aoa, StageManager.CurrentStage,
                  FlightInputHandler.state.mainThrottle, FuelTonnes(),
                  90 - Vector3.Angle(up, forward), Pitch(alt,speed), GimbalTravel());
        }
        if (phase == 1)
        {
            vessel.Autopilot.SAS.LockRotation(padRotation);
            FlightInputHandler.state.mainThrottle = 1;
            if (UT - phaseTime < 1.0) return;
            Stage("LE9_IGNITION");
            SetPhase(2);
            return;
        }
        if (phase == 2)
        {
            vessel.Autopilot.SAS.LockRotation(padRotation);
            if (UT - phaseTime < (plumeMatrix && !boosterFlight ? 2.4 : 1.1)) return;
            Stage(boosterFlight ? "SRB_IGNITION_AND_CLAMP_RELEASE" : "CLAMP_RELEASE");
            SetPhase(3);
            return;
        }
        if (phase == 3 && UT - phaseTime < 4)
        {
            vessel.Autopilot.SAS.LockRotation(padRotation);
            double thrust = vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>())
                                  .Sum(m => m.finalThrust);
            if (UT - phaseTime > 2.3)
            {
                Log("LIFTOFF thrust_kN={0:F2} mass_t={1:F3} twr={2:F3} tilt_deg={3:F2} payload={4}",
                    thrust, vessel.GetTotalMass(), thrust / (vessel.GetTotalMass() * 9.81),
                    Vector3.Angle(up, forward), PayloadStatus());
                Capture("02-liftoff");
                SetPhase(4);
            }
            return;
        }
        if (phase == 3) SetPhase(4);
        if (phase <= 5 && vessel.altitude > 4200 && TimeWarp.CurrentRateIndex == 0)
        {
            TimeWarp.fetch.Mode = TimeWarp.Modes.LOW;
            TimeWarp.SetRate(1, true, false);
        }

        if (phase == 4 || phase == 5)
        {
            if (phase == 4 && boosterFlight && Fuel("SolidFuel", "H3srb3") < .15)
            {
                Stage("SRB_SEPARATION");
                Capture("03-booster-separation");
                SetPhase(5);
                return;
            }
            bool coreEmpty = Fuel("LiquidFuel", "H3core") < .3;
            bool coreThrottleCheck = plumeMatrix && !boosterFlight && alt >= 11500 && alt < 14300;
            FlightInputHandler.state.mainThrottle = ap >= TargetAp ? 0f : coreThrottleCheck ? .73f : q > 33 ? .73f : 1f;
            float pitch = Pitch(alt, speed);
            Vector3 desired = PitchVector(up, east, pitch);
            float flightPath = 90 - Vector3.Angle(up, surface);
            // Constrain the nose-down input. Permit a smooth correction above
            // prograde if the flight path is flattening early.
            if (speed > 105 && q > 3 && pitch < flightPath - 5)
                desired = PitchVector(up, east, flightPath - 5);
            if (speed < 65) vessel.Autopilot.SAS.LockRotation(padRotation);
            else Point(desired, vessel.ReferenceTransform.forward);
            bool coreOnly = !boosterFlight || phase == 5 && Parts("H3srb3") == 0;
            if (coreOnly && (coreEmpty || ap >= TargetAp))
            {
                TimeWarp.SetRate(0, true, false);
                FlightInputHandler.state.mainThrottle = 0;
                if (plumeMatrix)
                    Log("CORE_GIMBAL max_deflection_deg={0:F2} max_plume_axis_error_deg={1:F3}",
                        peakGimbal, peakAlignmentError);
                Stage("CORE_SEPARATION");
                SetPhase(7);
                Capture("04-core-separation");
            }
            else if (UT - start > 250 && ap < 35000)
                End("ASCENT_INSUFFICIENT_ENERGY");
            return;
        }
        if (phase == 7)
        {
            FlightInputHandler.state.mainThrottle = 0;
            if (UT - phaseTime < 1.6) return;
            Log("CORE_AFTER core={0} payload={1}", Parts("H3core"), PayloadStatus());
            if (Parts("H3core") != 0) { End("CORE_SEPARATION_NOT_CONFIRMED"); return; }
            vessel.Autopilot.SAS.ResetAllPIDS();
            vessel.Autopilot.SAS.AutoTuneReset();
            vessel.Autopilot.SetMode(VesselAutopilot.AutopilotMode.Prograde);
            Stage("UPPER_IGNITION");
            SetPhase(8);
            return;
        }
        if (phase != 8 && phase != 9) return;
        ModuleEngines engine = vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>())
                                     .FirstOrDefault(m => m.engineID == "le5b3");
        if (engine == null) { End("UPPER_ENGINE_LOST"); return; }
        if (coastCameraAt < 0 && UT + coastCameraAt > .5)
        {
            RestoreFlightCamera();
            coastCameraAt = 0;
        }
        if (plumeMatrix && !coastPlumeCaptured && upperProfileCaptured && phase == 8 &&
            alt > 58000 && engine.finalThrust < .1 && FlightInputHandler.state.mainThrottle == 0 &&
            PlumeThrottle(engine) < .02 && FrameAndCaptureCoast(engine))
            coastPlumeCaptured = true;
        if (fairingReleasedAt < 0 && UT - phaseTime > 1.6 && engine.finalThrust > 5 && alt > 33000 && q < 2)
        {
            Log("FAIRING_BEFORE upper_thrust_kN={0:F1} {1}", engine.finalThrust, PayloadStatus());
            fairingStage = StageManager.CurrentStage;
            Stage("FAIRING_DEPLOY");
            fairingReleasedAt = UT;
        }
        if (fairingReleasedAt > 0 && UT - fairingReleasedAt > 1.2)
        {
            Part payload = FindPayload();
            if (StageManager.CurrentStage == fairingStage)
                fairingReleasedAt = -1;
            else if (payload == null || !payload.ShieldedFromAirstream)
            {
                Log("FAIRING_AFTER {0}", PayloadStatus());
                Capture("05-fairing-separation");
                fairingReleasedAt = 0;
            }
            else if (UT - fairingReleasedAt > 5)
            {
                End("FAIRING_SHIELDING_NOT_CLEARED");
                return;
            }
        }
        if (nozzleCameraAt < 0 && !upperPlumeCaptured && engine.finalThrust > 8)
        {
            FrameNozzle(engine);
            nozzleCameraAt = UT;
        }
        if (!upperPlumeCaptured && nozzleCameraAt >= 0 && UT - nozzleCameraAt > 1.1 &&
            engine.finalThrust > 8)
        {
            upperPlumeCaptured = true;
            Capture("05b-LE5B3-nozzle");
            Log("UPPER_NOZZLE thrust_kN={0:F1} alt_m={1:F0} density={2:F6} plume_throttle={3:F2}",
                engine.finalThrust, alt, vessel.atmDensity, PlumeThrottle(engine));
        }
        if (upperPlumeCaptured && nozzleCameraAt > 0 && UT - nozzleCameraAt > 6)
        {
            FlightCamera.fetch.TargetActiveVessel();
            FlightCamera.fetch.SetDistanceImmediate(24f);
            nozzleCameraAt = 0;
        }
        if (!upperProfileCaptured && nozzleCameraAt == 0 && alt > 42000 &&
            alt < vessel.mainBody.atmosphereDepth && engine.finalThrust > 85)
        {
            upperProfileCaptured = true;
            FrameNozzle(engine, true);
            profileCameraAt = UT;
        }
        if (profileCameraAt > 0 && UT - profileCameraAt > 1.5)
        {
            Capture("05c-LE5B3-profile");
            Log("UPPER_PROFILE thrust_kN={0:F1} alt_m={1:F0} plume_throttle={2:F2}",
                engine.finalThrust, alt, PlumeThrottle(engine));
            profileCameraAt = -UT;
        }
        if (profileCameraAt < 0 && UT + profileCameraAt > 1)
        {
            profileCameraAt = 0;
            RestoreFlightCamera();
        }
        if (phase == 8 && upperProfileCaptured && alt > 45000 && q < 1 &&
            TimeWarp.CurrentRateIndex == 0)
        {
            TimeWarp.fetch.Mode = TimeWarp.Modes.LOW;
            TimeWarp.SetRate(1, true, false);
        }
        if (phase == 9 && alt > vessel.mainBody.atmosphereDepth && engine.finalThrust > 85)
        {
            if (vacuumCameraAt == -1)
            {
                FrameNozzle(engine);
                vacuumCameraAt = UT;
            }
            else if (vacuumCameraAt > 0 && UT - vacuumCameraAt > 1)
            {
                Capture("06b-LE5B3-vacuum-nozzle");
                Log("VACUUM_NOZZLE thrust_kN={0:F1} alt_m={1:F0} plume_throttle={2:F2}",
                    engine.finalThrust, alt, PlumeThrottle(engine));
                vacuumCameraAt = -UT;
            }
            else if (vacuumCameraAt < -1 && UT + vacuumCameraAt > 2)
            {
                FrameNozzle(engine, true);
                vacuumProfileCameraAt = UT;
                vacuumCameraAt = 0;
            }
        }
        if (vacuumProfileCameraAt > 0 && UT - vacuumProfileCameraAt > 1.5)
        {
            Capture("06c-LE5B3-vacuum-profile");
            Log("VACUUM_PROFILE thrust_kN={0:F1} alt_m={1:F0} plume_throttle={2:F2}",
                engine.finalThrust, alt, PlumeThrottle(engine));
            vacuumProfileCameraAt = -UT;
        }
        if (vacuumProfileCameraAt < 0 && UT + vacuumProfileCameraAt > 1)
        {
            vacuumProfileCameraAt = 0;
            RestoreFlightCamera();
        }
        Vector3 orbital = vessel.obt_velocity;
        Vector3 horizontal = Vector3.ProjectOnPlane(orbital, up).normalized;
        double radial = Vector3.Dot(orbital, up);
        double localCircular = Math.Sqrt(vessel.mainBody.gravParameter / (alt + vessel.mainBody.Radius));
        double horizontalSpeed = Vector3.Dot(orbital, horizontal);
        double lead = Math.Max(0, localCircular - horizontalSpeed) * vessel.GetTotalMass() /
                      Math.Max(1, engine.maxThrust) / 2;
        if (phase == 8 && boosterFlight && alt < 65000 && ap < 84000)
        {
            if (!upperClimbHold)
            {
                vessel.Autopilot.SetMode(VesselAutopilot.AutopilotMode.StabilityAssist);
                upperClimbHold = true;
            }
            float pathPitch = (float)(Math.Atan2(radial, horizontalSpeed) * Mathf.Rad2Deg);
            float climbPitch = Mathf.Clamp(14, pathPitch - 10, pathPitch + 10);
            Point(PitchVector(up, east, climbPitch), vessel.ReferenceTransform.forward);
        }
        else if (upperClimbHold)
        {
            vessel.Autopilot.SetMode(VesselAutopilot.AutopilotMode.Prograde);
            upperClimbHold = false;
        }
        if (pe >= 79900 && fairingReleasedAt == 0)
        {
            ReportResult(ap <= 111000 ? "LKO_PASS" : "ORBIT_PASS_HIGH_AP");
            releasedPayload = FindPayload();
            if (releasedPayload == null) { Finish(); return; }
            if (releasedPayload.partInfo.name == "H3Duna45" || releasedPayload.partInfo.name == "H3Cargo45")
            {
                Log("PAYLOAD_RETAINED_FOR_TRANSFER {0}", PayloadStatus());
                Finish();
                return;
            }
            Stage("PAYLOAD_RELEASE");
            SetPhase(10);
            return;
        }
        if (UpperFuel("LiquidFuel") < .25) { End("UPPER_PROPELLANT_EXHAUSTED"); return; }
        float orbitalAlignment = Vector3.Angle(orbital, forward);
        if (phase == 8 && UT - phaseTime < 8)
        {
            FlightInputHandler.state.mainThrottle = orbitalAlignment < 8 ? .35f : 0f;
            return;
        }
        if (phase == 8 && ap < 84000 && alt < 82000)
        {
            FlightInputHandler.state.mainThrottle = orbitalAlignment < 14 ? 1f : .26f;
            return;
        }
        if (phase == 8 && vessel.orbit.timeToAp > lead * .72 + 6 && pe < 60000)
        {
            FlightInputHandler.state.mainThrottle = 0;
            return;
        }
        if (phase == 8)
        {
            SetPhase(9);
            Capture("06-circularization");
            Log("CIRCULARIZATION_RESTART radial_mps={0:F1} lead_s={1:F1}", radial, lead);
        }
        FlightInputHandler.state.mainThrottle = orbitalAlignment > 12 ? .22f : pe > 72000 ? .37f : 1f;
    }

    private static void FrameNozzle(ModuleEngines engine, bool side = false)
    {
        Transform exit = engine.part.FindModelTransform("thrustTransform");
        FlightCamera.fetch.setModeImmediate(FlightCamera.Modes.FREE);
        FlightCamera.fetch.SetTargetTransform(exit);
        Vector3 offset = side ? exit.forward * 1.5f - exit.right * 11f - exit.up * 1.4f :
                         exit.forward * 6.7f - exit.right * 2.8f - exit.up * 1.4f;
        FlightCamera.fetch.SetCamCoordsFromPosition(exit.position + offset);
        FlightCamera.fetch.SetDistanceImmediate(side ? 12f : 7.5f);
    }

    private void AdvanceStand()
    {
        vessel = FlightGlobals.ActiveVessel;
        if (vessel == null || !vessel.loaded || vessel.packed || vessel.vesselName != ComparisonStand) return;
        var engines = vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>()).ToArray();
        if (engines.Length != 3 || vessel.situation != Vessel.Situations.PRELAUNCH)
        {
            Log("STAND_INVALID engines={0} situation={1}", engines.Length, vessel.situation);
            Finish();
            return;
        }
        double elapsed = UT - phaseTime;
        if (phase == 0)
        {
            var core = engines.Single(engine => engine.engineID == "le9");
            var upper = engines.Single(engine => engine.engineID == "le5b3");
            var vector = engines.Single(engine => engine != core && engine != upper);
            Transform target = core.part.FindModelTransform("thrustTransform");
            Vector3 up = (vessel.CoM - vessel.mainBody.position).normalized;
            Vector3 right = (vector.part.transform.position - upper.part.transform.position).normalized;
            Vector3 offset = (Vector3.Cross(up, right) * 28f + up * 2f);
            FlightCamera.fetch.setModeImmediate(FlightCamera.Modes.FREE);
            FlightCamera.fetch.SetTargetTransform(target);
            FlightCamera.fetch.SetCamCoordsFromPosition(target.position + offset);
            FlightCamera.fetch.SetDistanceImmediate(28f);
            FlightInputHandler.state.mainThrottle = 1;
            foreach (var engine in engines) engine.Activate();
            SetPhase(20);
        }
        else if (phase == 20 && elapsed > 7)
        {
            RecordStand("01-full", engines);
            FlightInputHandler.state.mainThrottle = .45f;
            SetPhase(21);
        }
        else if (phase == 21 && elapsed > 4)
        {
            RecordStand("02-partial", engines);
            foreach (var engine in engines) engine.Shutdown();
            FlightInputHandler.state.mainThrottle = 0;
            SetPhase(22);
        }
        else if (phase == 22 && elapsed > 3)
        {
            RecordStand("03-shutdown", engines);
            FlightInputHandler.state.mainThrottle = 1;
            foreach (var engine in engines) engine.Activate();
            SetPhase(23);
        }
        else if (phase == 23 && elapsed > 3)
        {
            RecordStand("04-restart", engines);
            foreach (var engine in engines) engine.Shutdown();
            FlightInputHandler.state.mainThrottle = 0;
            Finish();
        }
    }

    private void RecordStand(string label, ModuleEngines[] engines)
    {
        Capture(label);
        foreach (var engine in engines)
            Log("STAND stage={0} engine={1} thrust_kN={2:F1} throttle={3:F2} brightness={4:F3} operational={5}",
                label, engine.engineID, engine.finalThrust, PlumeThrottle(engine), PlumeBrightness(engine),
                engine.isOperational);
    }

    private void CheckCorePlume(double altitude)
    {
        if (coreCloseAt < 0 && UT + coreCloseAt > .55)
        {
            RestoreFlightCamera();
            coreCloseAt = 0;
        }
        var engines = vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>())
                            .Where(m => m.engineID == "le9").ToArray();
        if (engines.Length == 0) return;
        peakGimbal = Math.Max(peakGimbal, GimbalTravel());
        foreach (var engine in engines)
        {
            Transform exit = engine.part.FindModelTransform("thrustTransform");
            MeshRenderer envelope = PlumeRenderer(engine);
            if (envelope != null)
                peakAlignmentError = Math.Max(peakAlignmentError, Vector3.Angle(-envelope.transform.up, exit.forward));
        }
        if (phase == 2 && !padPlumeCaptured && UT - phaseTime > .55)
        {
            FrameNozzle(engines[0]);
            padPlumeCaptured = true;
            coreCloseAt = UT;
        }
        else if (phase >= 4 && !midPlumeCaptured && altitude > 12100)
        {
            FrameNozzle(engines[0]);
            midPlumeCaptured = true;
            coreCloseAt = UT;
        }
        else if (phase >= 4 && !highPlumeCaptured && altitude > 25300)
        {
            FrameNozzle(engines[0], true);
            highPlumeCaptured = true;
            coreCloseAt = UT;
        }
        if (coreCloseAt <= 0 || UT - coreCloseAt < .8) return;
        string point = phase == 2 ? "pad-firing" : highPlumeCaptured ? "high" : "mid";
        Capture("02-LE9-" + point);
        Log("CORE_PLUME point={0} altitude_m={1:F0} density={2:F4} engines={3} boosters={4} " +
            "throttle={5:F2} plume_throttle={6:F2} brightness={7:F3} booster_thrust_kN={8:F1}",
            point, altitude, vessel.atmDensity, engines.Length, Parts("H3srb3"),
            FlightInputHandler.state.mainThrottle, PlumeThrottle(engines[0]), PlumeBrightness(engines[0]),
            vessel.parts.SelectMany(p => p.Modules.OfType<ModuleEngines>())
                  .Where(m => m.engineID == "srb3").Sum(m => m.finalThrust));
        coreCloseAt = -UT;
    }

    private double coastCameraAt;

    private bool FrameAndCaptureCoast(ModuleEngines engine)
    {
        if (coastCameraAt <= 0)
        {
            FrameNozzle(engine, true);
            coastCameraAt = UT;
            return false;
        }
        if (UT - coastCameraAt < .9) return false;
        Capture("05d-LE5B3-coast");
        Log("UPPER_COAST alt_m={0:F0} thrust_kN={1:F2} plume_throttle={2:F2} brightness={3:F3}",
            vessel.altitude, engine.finalThrust, PlumeThrottle(engine), PlumeBrightness(engine));
        coastCameraAt = -UT;
        return true;
    }

    private static MeshRenderer PlumeRenderer(ModuleEngines engine)
    {
        Transform exit = engine.part.FindModelTransform("thrustTransform");
        return exit == null ? null : exit.GetComponentsInChildren<MeshRenderer>(true)
                                        .FirstOrDefault(r => r.name == "ExhaustEnvelope");
    }

    private static float PlumeBrightness(ModuleEngines engine)
    {
        MeshRenderer renderer = PlumeRenderer(engine);
        return renderer == null ? -1 : renderer.sharedMaterial.GetFloat("_Brightness");
    }

    private static void RestoreFlightCamera()
    {
        FlightCamera.fetch.TargetActiveVessel();
        FlightCamera.fetch.SetDistanceImmediate(24f);
    }

    private static bool ReadyForDaylightLaunch()
    {
        string marker = Path.Combine(Root, "h3-qa-daylight");
        if (!File.Exists(marker)) return true;
        CelestialBody home = FlightGlobals.GetHomeBody();
        if (home == null || home.referenceBody == null || TimeWarp.fetch == null) return false;
        Vector3d pad = home.GetWorldSurfacePosition(-.097, -74.56, 70);
        double light = Vector3d.Dot((pad - home.position).normalized,
                                    (home.referenceBody.position - pad).normalized);
        if (light < .55)
        {
            if (TimeWarp.CurrentRateIndex == 0)
            {
                TimeWarp.fetch.Mode = TimeWarp.Modes.HIGH;
                TimeWarp.SetRate(5, true, false);
            }
            return false;
        }
        TimeWarp.SetRate(0, true, false);
        File.Move(marker, marker + "." + DateTime.UtcNow.Ticks);
        Log("DAYLIGHT_LAUNCH sun_dot={0:F2}", light);
        return true;
    }

    private static float PlumeThrottle(ModuleEngines engine)
    {
        PartModule effect = engine.part.Modules.Cast<PartModule>()
            .FirstOrDefault(module => module.moduleName == "ModuleWaterfallFX");
        if (effect == null) return -1;
        var find = effect.GetType().GetMethod("FindController");
        object throttle = find == null ? null : find.Invoke(effect, new object[] { "throttle" });
        if (throttle == null) return -1;
        var get = throttle.GetType().GetMethod("Get", Type.EmptyTypes);
        var values = get == null ? null : get.Invoke(throttle, null) as float[];
        return values == null || values.Length == 0 ? -1 : values[0];
    }

    private float Pitch(double altitude, float speed)
    {
        if (speed < 65) return 90;
        if (altitude < 3000) return Mathf.Lerp(89,83,(float)altitude/3000);
        if (altitude < 6500) return Mathf.Lerp(83,73,(float)(altitude-3000)/3500);
        if (altitude < 14000) return Mathf.Lerp(73,52,(float)(altitude-6500)/7500);
        if (altitude < 24000) return Mathf.Lerp(52,30,(float)(altitude-14000)/10000);
        if (altitude < 41000) return Mathf.Lerp(30,12,(float)(altitude-24000)/17000);
        return 11;
    }

    private static Vector3 PitchVector(Vector3 up, Vector3 east, float pitch)
    {
        float angle = pitch * Mathf.Deg2Rad;
        return Mathf.Sin(angle) * up + Mathf.Cos(angle) * east;
    }

    private void Point(Vector3 up, Vector3 rollReference)
    {
        Vector3 f = Vector3.ProjectOnPlane(rollReference, up);
        if (f.sqrMagnitude < .01f) f = Vector3.ProjectOnPlane(vessel.ReferenceTransform.forward, up);
        if (f.sqrMagnitude > .0001f)
            vessel.Autopilot.SAS.LockRotation(Quaternion.LookRotation(f.normalized, up));
    }

    private int Parts(string name) { return vessel.parts.Count(p => p.partInfo.name == name); }

    private double Fuel(string resource, string name)
    {
        return vessel.parts.Where(p => p.partInfo.name == name)
                     .SelectMany(p => p.Resources.Cast<PartResource>())
                     .Where(r => r.resourceName == resource).Sum(r => r.amount);
    }

    private double FuelTonnes()
    {
        return (UpperFuel("LiquidFuel") + UpperFuel("Oxidizer")) * .005;
    }

    private double UpperFuel(string resource)
    {
        return Fuel(resource,"H3upper") + Fuel(resource,"H3upperOpen");
    }

    private float GimbalTravel()
    {
        return vessel.parts.SelectMany(p => p.Modules.OfType<ModuleGimbal>())
            .Where(m => m.gimbalTransforms != null && m.initRots != null)
            .SelectMany(m => m.gimbalTransforms.Zip(m.initRots,
                (tr, neutral) => Quaternion.Angle(tr.localRotation, neutral)))
            .DefaultIfEmpty(0f).Max();
    }

    private Part FindPayload()
    {
        return vessel.parts.FirstOrDefault(p => p.partInfo.name.StartsWith("H3Sat")
            || p.partInfo.name.StartsWith("H3Survey") || p.partInfo.name.StartsWith("H3Cargo")
            || p.partInfo.name.StartsWith("H3Duna"));
    }

    private bool TryLoadPayloadCheck()
    {
        string request = Path.Combine(Root, "h3-qa-payload-check.txt");
        if (!File.Exists(request)) return false;
        string name = File.ReadAllText(request).Trim();
        File.Move(request, request + "." + DateTime.UtcNow.Ticks);
        if (!name.StartsWith("H3-", StringComparison.Ordinal) || name != Path.GetFileName(name))
            return false;
        Game snapshot = GamePersistence.LoadGame("h3-LKO-" + name, HighLogic.SaveFolder, true, true);
        if (snapshot == null) return false;
        int index = snapshot.flightState.protoVessels.FindLastIndex(p => p.vesselName == name);
        if (index < 0) return false;
        active = name;
        safeName = name;
        phase = -1;
        vessel = null;
        Log("PAYLOAD_CHECK_ORBIT {0}", name);
        FlightDriver.StartAndFocusVessel(snapshot, index);
        return true;
    }

    private string PayloadStatus()
    {
        Part payload = FindPayload();
        return payload == null ? "missing" : string.Format(CultureInfo.InvariantCulture,
                 "{0}:{1:F2}t:shielded={2}", payload.partInfo.name, payload.mass, payload.ShieldedFromAirstream);
    }

    private void Stage(string tag)
    {
        Log("EVENT t={0:F1} stage={1} name={2} boosters={3} core={4}",
            UT - start, StageManager.CurrentStage, tag, Parts("H3srb3"), Parts("H3core"));
        StageManager.ActivateNextStage();
    }

    private void SetPhase(int value) { phase = value; phaseTime = UT; }

    private void End(string result)
    {
        ReportResult(result);
        Finish();
    }

    private void ReportResult(string result)
    {
        FlightInputHandler.state.mainThrottle = 0;
        TimeWarp.SetRate(0, true);
        if (vessel != null && vessel.orbit != null)
        {
            double fuel = FuelTonnes();
            double mass = vessel.GetTotalMass();
            double dv = mass > fuel ? 423 * 9.80665 * Math.Log(mass/(mass-fuel)) : 0;
            Log("RESULT {0} t={1:F1} ap_m={2:F0} pe_m={3:F0} inclination={4:F2} " +
                "remaining_dv={5:F0} upper_fuel_t={6:F3} max_q_kPa={7:F2} max_aoa_deg={8:F2} " +
                "parts={9} payload={10}",
                result, UT-start, vessel.orbit.ApA, vessel.orbit.PeA, vessel.orbit.inclination,
                dv, fuel, maxQ, maxAoA, vessel.parts.Count, PayloadStatus());
            Capture("07-result");
            if (result == "LKO_PASS" || result == "ORBIT_PASS_HIGH_AP")
                GamePersistence.SaveGame("h3-LKO-" + safeName, HighLogic.SaveFolder, SaveMode.OVERWRITE);
        }
        else Log("RESULT {0}", result);
    }

    private void CheckReleasedPayload()
    {
        if (releasedPayload == null || phase > 10 && (probe == null || probe.state == Vessel.State.DEAD))
        {
            Log("PAYLOAD_CONTROL_FAIL probe no longer available");
            Finish();
            return;
        }
        if (phase == 10 && UT - phaseTime > 2)
        {
            probe = releasedPayload.vessel;
            if (probe == null || probe == vessel)
            {
                Log("PAYLOAD_CONTROL_FAIL separation not confirmed");
                Finish();
                return;
            }
            FlightGlobals.ForceSetActiveVessel(probe);
            probe.ActionGroups.SetGroup(KSPActionGroup.SAS, false);
            probeHeading = probe.ReferenceTransform.rotation;
            probe.OnFlyByWire += PitchProbe;
            SetPhase(11);
        }
        if (phase == 11 && UT - phaseTime > 5)
        {
            probe.OnFlyByWire -= PitchProbe;
            probeTurn = Quaternion.Angle(probeHeading, probe.ReferenceTransform.rotation);
            Log("PAYLOAD_STEERING controllable={0} turn_deg={1:F1} connected={2} lat={3:F2} lon={4:F2}",
                probe.IsControllable, probeTurn, ProbeConnected(), probe.latitude, probe.longitude);
            Capture("08-independent-payload");
            SetPhase(12);
            return;
        }
        if (phase != 12) return;
        if (!ProbeConnected() && UT - phaseTime < probe.orbit.period)
        {
            if (TimeWarp.CurrentRateIndex == 0)
            {
                TimeWarp.fetch.Mode = TimeWarp.Modes.HIGH;
                TimeWarp.SetRate(2, true, false);
            }
            return;
        }
        TimeWarp.SetRate(0, true, false);
        ModuleReactionWheel wheel = releasedPayload.Modules.OfType<ModuleReactionWheel>().FirstOrDefault();
        var transmitter = releasedPayload.Modules.OfType<ModuleDataTransmitter>().FirstOrDefault();
        bool connected = ProbeConnected();
        bool passed = probe.parts.Count == 1 && wheel != null && transmitter != null &&
                      wheel.PitchTorque > 0 && probe.IsControllable && connected && probeTurn > 10;
        Log("PAYLOAD_CONTROL_{0} parts={1} controllable={2} connected={3} pitch_kNm={4:F2} " +
            "antenna={5:G} turn_deg={6:F1} lat={7:F2} lon={8:F2}", passed ? "PASS" : "FAIL", probe.parts.Count,
            probe.IsControllable, connected, wheel == null ? 0 : wheel.PitchTorque,
            transmitter == null ? 0 : transmitter.antennaPower, probeTurn, probe.latitude, probe.longitude);
        Capture("09-payload-commnet");
        Finish();
    }

    private static void PitchProbe(FlightCtrlState input) { input.pitch = .65f; }

    private bool ProbeConnected() { return probe.Connection != null && probe.Connection.IsConnected; }

    private void Finish()
    {
        SetPhase(90);
        afterResult = Time.realtimeSinceStartup + 4;
    }

    private void Capture(string suffix)
    {
        string dir = Path.Combine(Root, "H3Evidence");
        Directory.CreateDirectory(dir);
        ScreenCapture.CaptureScreenshot(Path.Combine(dir, safeName + "-" + suffix + ".png"));
    }

    private static void Log(string format, params object[] args)
    {
        string message = string.Format(CultureInfo.InvariantCulture, format, args);
        Debug.Log("[H3-QA] " + message);
        File.AppendAllText(Path.Combine(Root, "h3-flight-qa.log"), message + Environment.NewLine);
    }
}
