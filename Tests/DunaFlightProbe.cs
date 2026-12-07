// Test-only verifier. Uses a MechJeb maneuver node and the actual LE-5B-3 burn.
using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Linq;
using MuMech;
using UnityEngine;

[KSPAddon(KSPAddon.Startup.Instantly, true)]
public sealed class H3DunaFlightProbe : MonoBehaviour
{
    private Vessel vessel;
    private CelestialBody target;
    private TransferCalculator calculator;
    private MechJebCore mechJeb;
    private string request;
    private int phase;
    private double stageBegan;
    private double started;
    private double initialFuel;
    private double computedBurn;
    private double finished;
    private int attempts;
    private static double UT { get { return Planetarium.GetUniversalTime(); } }
    private static string Root { get { return KSPUtil.ApplicationRootPath; } }

    public void Awake() { DontDestroyOnLoad(this); }

    public void Update()
    {
        if (HighLogic.SaveFolder != "default") return;
        try { Advance(); }
        catch (Exception exception)
        {
            Log("EXCEPTION {0}", exception);
            phase = 99;
        }
    }

    private void Advance()
    {
        string transferRequest = Path.Combine(Root, "h3-duna-request.txt");
        if (phase == 99 && File.Exists(transferRequest) && Time.realtimeSinceStartup > finished + 6)
        {
            phase = 0;
            attempts = 0;
            computedBurn = 0;
            vessel = null;
            target = null;
            if (HighLogic.LoadedSceneIsFlight) HighLogic.LoadScene(GameScenes.SPACECENTER);
            return;
        }
        if (phase == 0 && HighLogic.LoadedScene == GameScenes.SPACECENTER)
        {
            if (File.Exists(Path.Combine(Root, "h3-qa-request.txt"))) return;
            if (!File.Exists(transferRequest)) return;
            string[] pending = File.ReadAllLines(transferRequest).Select(x => x.Trim())
                                   .Where(x => x.Length != 0).ToArray();
            File.Move(transferRequest, transferRequest + "." + DateTime.UtcNow.Ticks);
            if (pending.Length == 0) return;
            request = pending[0];
            if (pending.Length > 1) File.WriteAllLines(transferRequest, pending.Skip(1).ToArray());
            Game snapshot = HighLogic.CurrentGame.Updated();
            int index = snapshot.flightState.protoVessels.FindIndex(p => p.vesselName == request);
            if (index < 0) { Finish("PARKING_ORBIT_VESSEL_UNAVAILABLE"); return; }
            Log("FOCUS_REQUEST {0}", request);
            phase = 1;
            FlightDriver.StartAndFocusVessel(snapshot, index);
            return;
        }
        if (!HighLogic.LoadedSceneIsFlight || phase == 0 || phase == 99 ||
            !FlightDriver.flightStarted || !FlightGlobals.ready) return;
        if (phase == 1)
        {
            vessel = FlightGlobals.ActiveVessel;
            if (vessel == null || vessel.vesselName != request || vessel.packed) return;
            if (vessel.mainBody.bodyName != "Kerbin" || vessel.orbit.PeA < 75000)
            {
                Finish("PARKING_ORBIT_OUTSIDE_LIMITS");
                return;
            }
            mechJeb = vessel.GetMasterMechJeb();
            if (mechJeb == null) { Finish("TEST_MECHJEB_MODULE_MISSING"); return; }
            if (mechJeb.Target == null || mechJeb.Node == null) return;
            target = FlightGlobals.Bodies.First(b => b.bodyName == "Duna");
            initialFuel = FuelTonnes();
            started = Time.realtimeSinceStartup;
            double synodic = 1 / Math.Abs(1 / vessel.mainBody.orbit.period - 1 / target.orbit.period);
            double window = Math.Max(13e6, synodic + 5.2e6);
            calculator = new TransferCalculator(vessel.orbit, target.orbit, UT + 1000, window, 52000, false);
            mechJeb.Target.Set(target);
            Log("PARKING ap_m={0:F0} pe_m={1:F0} fuel_t={2:F3} available_dv={3:F0}",
                vessel.orbit.ApA, vessel.orbit.PeA, initialFuel, AvailableDv());
            phase = 2;
        }
        else if (phase == 2)
        {
            if (!calculator.Finished)
            {
                if (Time.realtimeSinceStartup - started > 150) Finish("TRANSFER_WINDOW_TIMEOUT");
                return;
            }
            if (calculator.ArrivalDate < 0) { Finish("TRANSFER_WINDOW_UNAVAILABLE"); return; }
            double epoch = calculator.DateFromIndex(calculator.BestDate);
            double travel = calculator.DurationFromIndex(calculator.BestDuration);
            ManeuverParameters solution = calculator.OptimizeEjection(epoch, vessel.orbit, target,
                                             epoch + travel, UT + 70, target.Radius + 100000, false).First();
            computedBurn = solution.dV.magnitude;
            Log("TRANSFER_PLAN ut={0:F0} duration_s={1:F0} burn_dv={2:F0}",
                solution.UT, travel, computedBurn);
            if (solution.UT <= UT) { Finish("TRANSFER_PLAN_IN_PAST"); return; }
            if (computedBurn > AvailableDv()) { Finish("INSUFFICIENT_TRANSFER_PROPELLANT"); return; }
            vessel.PlaceManeuverNode(vessel.orbit, solution.dV, solution.UT);
            if (!MapView.MapIsEnabled) MapView.EnterMapView();
            mechJeb.Node.Autowarp = true;
            mechJeb.Node.ExecuteOneNode(this);
            stageBegan = Time.realtimeSinceStartup;
            phase = 3;
        }
        else if (phase == 3)
        {
            if (vessel.patchedConicSolver.maneuverNodes.Count > 0)
            {
                if (Time.realtimeSinceStartup - stageBegan > 420) Finish("TRANSFER_BURN_TIMEOUT");
                return;
            }
            if (initialFuel - FuelTonnes() < .1) { Finish("NO_MEASURED_PROPELLANT_USE"); return; }
            Orbit encounter = FindEncounter();
            if (encounter != null) { Finish("DUNA_ENCOUNTER", encounter); return; }
            if (vessel.mainBody.bodyName == "Kerbin" && vessel.orbit.eccentricity > 1)
            {
                TimeWarp.fetch.WarpTo(vessel.orbit.EndUT + 36);
                phase = 4;
                stageBegan = Time.realtimeSinceStartup;
                return;
            }
            if (vessel.mainBody.bodyName == "Sun") { phase = 4; return; }
            Finish("BURN_DID_NOT_ESCAPE_KERBIN");
        }
        else if (phase == 4)
        {
            if (Time.realtimeSinceStartup - stageBegan > 360) { Finish("KERBIN_SOI_EXIT_TIMEOUT"); return; }
            Orbit encounter = FindEncounter();
            if (encounter != null) { Finish("DUNA_ENCOUNTER", encounter); return; }
            if (vessel.mainBody.bodyName != "Sun" || vessel.packed) return;
            if (++attempts > 2) { Finish("NO_DUNA_PATCH_AFTER_CORRECTION"); return; }
            double burn;
            Vector3d correction = OrbitalManeuverCalculator.DeltaVAndTimeForCheapestCourseCorrection(
                vessel.orbit, UT + 90, target.orbit, target.Radius + 115000, out burn);
            Log("CORRECTION ut={0:F0} dv={1:F1}", burn, correction.magnitude);
            if (burn <= UT || correction.magnitude > AvailableDv())
            {
                Finish("CORRECTION_OUTSIDE_RESERVE");
                return;
            }
            vessel.PlaceManeuverNode(vessel.orbit, correction, burn);
            mechJeb.Node.ExecuteOneNode(this);
            stageBegan = Time.realtimeSinceStartup;
            phase = 3;
        }
    }

    private Orbit FindEncounter()
    {
        Orbit patch = vessel.orbit;
        for (int i = 0; i < 10 && patch != null; i++, patch = patch.nextPatch)
        {
            if (patch.referenceBody == target && patch.activePatch) return patch;
        }
        return null;
    }

    private double FuelTonnes()
    {
        return vessel.parts.Where(p => p.partInfo.name == "H3upper" || p.partInfo.name == "H3upperOpen")
            .SelectMany(p => p.Resources.Cast<PartResource>())
            .Where(r => r.resourceName == "LiquidFuel" || r.resourceName == "Oxidizer")
            .Sum(r => r.amount * r.info.density);
    }

    private double AvailableDv()
    {
        double mass = vessel.GetTotalMass();
        return 423 * 9.80665 * Math.Log(mass / (mass - FuelTonnes()));
    }

    private void Finish(string status, Orbit encounter = null)
    {
        Log("RESULT {0} vessel={1}", status, request);
        if (vessel != null && target != null)
        {
            Log("BURN initial_fuel_t={0:F3} final_fuel_t={1:F3} remaining_dv={2:F0} burn_target_dv={3:F0}",
                initialFuel, FuelTonnes(), AvailableDv(), computedBurn);
        }
        if (encounter != null)
        {
            Log("PATCH body={0} arrival_ut={1:F0} periapsis_m={2:F0}", target.bodyName,
                encounter.StartUT, encounter.PeA);
            if (!MapView.MapIsEnabled) MapView.EnterMapView();
            StartCoroutine(CaptureEncounter());
            GamePersistence.SaveGame("h3-Duna-encounter-" + request, HighLogic.SaveFolder, SaveMode.OVERWRITE);
        }
        phase = 99;
        finished = Time.realtimeSinceStartup;
    }

    private IEnumerator CaptureEncounter()
    {
        yield return new WaitForSecondsRealtime(2);
        string evidence = Path.Combine(Root, "H3Evidence");
        Directory.CreateDirectory(evidence);
        ScreenCapture.CaptureScreenshot(Path.Combine(evidence, request + "-Duna-encounter.png"));
    }

    private static void Log(string format, params object[] args)
    {
        string line = string.Format(CultureInfo.InvariantCulture, format, args);
        Debug.Log("[H3-DUNA] " + line);
        File.AppendAllText(Path.Combine(Root, "h3-duna-qa.log"), line + Environment.NewLine);
    }
}
