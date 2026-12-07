using System;
using UnityEngine;

public sealed class H3GroundPad : LaunchClamp
{
    [KSPField] public float fuelingRate = 194f;
    [KSPField] public float powerRate = 32f;
    [KSPField(isPersistant = true)] public bool hosesDisconnected;
    [KSPField(isPersistant = true)] public bool vehicleReleased;
    [KSPField(guiActive = true, guiName = "Ground services")]
    public string serviceStatus = "Connected";

    private bool fueling;
    private bool power;
    private bool stagePending;
    private float jawPosition;
    private Transform[] jaws;
    private Quaternion[] jawRest;
    private const float HoseStowSeconds = 1.15f;

    internal float HosePosition { get; private set; }
    private bool Attached
    {
        get
        {
            return HighLogic.LoadedSceneIsFlight && !vehicleReleased && part.parent != null &&
                   part.parent.vessel == vessel && vessel != null &&
                   (vessel.situation == Vessel.Situations.PRELAUNCH || vessel.situation == Vessel.Situations.LANDED);
        }
    }

    public override void OnStart(StartState state)
    {
        base.OnStart(state);
        jaws = new Transform[4];
        jawRest = new Quaternion[jaws.Length];
        for (int i = 0; i < jaws.Length; ++i)
        {
            Transform standard = part.FindModelTransform("ml5Jaw" + i);
            jaws[i] = standard != null && standard.gameObject.activeInHierarchy ? standard :
                      part.FindModelTransform("ml5JawTwo" + i);
            if (jaws[i] != null) jawRest[i] = jaws[i].localRotation;
        }
        HosePosition = hosesDisconnected || vehicleReleased ? 1f : 0f;
        jawPosition = vehicleReleased ? 1f : 0f;
        if (HighLogic.LoadedSceneIsFlight)
            UpdateActions();
    }

    public override void OnActive()
    {
        if (vehicleReleased || stagePending) return;
        Disconnect();
        if (HosePosition >= 1f || !HasServiceMast())
            ReleaseVehicle();
        else
            stagePending = true;
    }

    public override void OnUpdate()
    {
        base.OnUpdate();
        if (!HighLogic.LoadedSceneIsFlight || jaws == null) return;
        if (HosePosition < 1f && hosesDisconnected)
            HosePosition = Mathf.MoveTowards(HosePosition, 1f, Time.deltaTime / HoseStowSeconds);
        if (stagePending && HosePosition >= 1f && vessel != null && !vessel.packed)
            ReleaseVehicle();
        if (vehicleReleased)
            jawPosition = Mathf.MoveTowards(jawPosition, 1f, Time.deltaTime / .63f);
        float angle = Mathf.SmoothStep(0f, 92f, jawPosition);
        for (int i = 0; i < jaws.Length; i++)
            if (jaws[i] != null) jaws[i].localRotation = jawRest[i] * Quaternion.AngleAxis(-angle, Vector3.forward);
        UpdateActions();
    }

    public void FixedUpdate()
    {
        if (!Attached || hosesDisconnected || (!fueling && !power) || vessel.packed) return;
        double chargeBudget = power ? powerRate * TimeWarp.fixedDeltaTime : 0;
        bool tankStillFilling = false;
        foreach (Part destination in vessel.parts)
        {
            string partName = destination.partInfo.name;
            if (fueling && (partName == "H3core" || partName == "H3upper" || partName == "H3upperOpen"))
            {
                double share = partName == "H3core" ? .8125 : .1875;
                double amount = fuelingRate * TimeWarp.fixedDeltaTime * share;
                var fuel = Resource(destination,"LiquidFuel");
                var oxidizer = Resource(destination,"Oxidizer");
                Fill(fuel, amount * .45);
                Fill(oxidizer, amount * .55);
                tankStillFilling |= HasRoom(fuel) || HasRoom(oxidizer);
            }
            if (chargeBudget > 0 && !IsGroundPart(partName))
                chargeBudget -= Fill(Resource(destination,"ElectricCharge"), chargeBudget);
        }
        if (!tankStillFilling) fueling = false;
    }

    [KSPEvent(guiActive = true, guiName = "Start Fueling")]
    public void StartFueling() { if (Attached && !hosesDisconnected) fueling = true; }

    [KSPEvent(guiActive = true, guiName = "Stop Fueling")]
    public void StopFueling() { fueling = false; }

    [KSPEvent(guiActive = true, guiName = "Enable Ground Power")]
    public void EnablePower() { if (Attached && !hosesDisconnected) power = true; }

    [KSPEvent(guiActive = true, guiName = "Disable Ground Power")]
    public void DisablePower() { power = false; }

    [KSPEvent(guiActive = true, guiName = "Disconnect and Retract Umbilicals")]
    public void RetractUmbilicals() { if (Attached) Disconnect(); }

    [KSPAction("Toggle Ground Fueling")]
    public void ToggleFueling(KSPActionParam _) { if (fueling) StopFueling(); else StartFueling(); }

    [KSPAction("Toggle Ground Power")]
    public void TogglePower(KSPActionParam _) { if (power) DisablePower(); else EnablePower(); }

    [KSPAction("Disconnect and Retract Umbilicals")]
    public void RetractAction(KSPActionParam _) { RetractUmbilicals(); }

    private void Disconnect()
    {
        hosesDisconnected = true;
        fueling = false;
        power = false;
    }

    private void ReleaseVehicle()
    {
        stagePending = false;
        vehicleReleased = true;
        Disconnect();
        base.OnActive();
    }

    private bool HasServiceMast()
    {
        foreach (Part child in part.children)
            if (child.partInfo.name == "H3mast" || child.partInfo.name == "H3mastBare") return true;
        return false;
    }

    private void UpdateActions()
    {
        bool online = Attached && !hosesDisconnected;
        Events["StartFueling"].active = online && !fueling;
        Events["StopFueling"].active = online && fueling;
        Events["EnablePower"].active = online && !power;
        Events["DisablePower"].active = online && power;
        Events["RetractUmbilicals"].active = online;
        BaseEvent release = Events["ReleaseClamp"];
        if (release != null) release.guiActive = false;
        serviceStatus = vehicleReleased ? "Released" : hosesDisconnected ?
            (HosePosition < 1f ? "Retracting" : "Stowed") : online ?
            (fueling ? "Fueling" : "Connected") + (power ? " / Power on" : " / Power off") : "Offline";
    }

    private static bool IsGroundPart(string partName)
    {
        return partName == "H3ml5" || partName == "H3mast" || partName == "H3mastBare" ||
               partName == "H3hoseUpper" || partName == "H3hoseLower" || partName == "H3lightning" ||
               partName == "H3serviceYard" || partName == "H3trench";
    }

    private static PartResource Resource(Part destination, string name)
    {
        return destination.Resources.Contains(name) ? destination.Resources[name] : null;
    }

    private static bool HasRoom(PartResource resource)
    {
        return resource != null && resource.maxAmount - resource.amount > .0001;
    }

    private static double Fill(PartResource resource, double budget)
    {
        if (!HasRoom(resource)) return 0;
        double amount = Math.Min(resource.maxAmount - resource.amount, budget);
        resource.amount += amount;
        return amount;
    }
}

public sealed class H3GroundHose : PartModule
{
    [KSPField] public float reach = 2.06f;
    [KSPField] public float sag = 1.15f;
    [KSPField] public float radius = .08f;

    private const int Rings = 25;
    private const int Sides = 10;
    private Mesh mesh;
    private Transform plug;
    private H3GroundPad platform;
    private Vector3[] vertices;
    private float previous = -1f;
    private Quaternion plugRest;

    public override void OnStart(StartState state)
    {
        base.OnStart(state);
        if (!HighLogic.LoadedSceneIsFlight) return;
        Transform hose = part.FindModelTransform("h3Hose");
        plug = part.FindModelTransform("h3Plug");
        if (hose == null || plug == null) return;
        MeshFilter filter = hose.GetComponentInChildren<MeshFilter>();
        if (filter == null || filter.sharedMesh == null || filter.sharedMesh.vertexCount != Rings * Sides) return;
        mesh = filter.mesh;
        mesh.MarkDynamic();
        vertices = new Vector3[Rings * Sides];
        plugRest = plug.localRotation;
    }

    public override void OnUpdate()
    {
        if (mesh == null) return;
        if (platform == null && part.parent != null && part.parent.parent != null)
            platform = part.parent.parent.FindModuleImplementing<H3GroundPad>();
        float raw = platform == null ? 0f : platform.HosePosition;
        if (Mathf.Approximately(previous, raw)) return;
        previous = raw;
        float position = Mathf.SmoothStep(0f, 1f, raw);
        Vector3 p1 = Vector3.Lerp(new Vector3(-reach / 3, -4 * sag / 3, 0), new Vector3(-.69f, -.62f, .17f), position);
        Vector3 p2 = Vector3.Lerp(new Vector3(-2 * reach / 3, -4 * sag / 3, 0), new Vector3(-.68f, -1.08f, .50f), position);
        Vector3 end = Vector3.Lerp(new Vector3(-reach, 0, 0), new Vector3(-.44f, -.43f, .65f), position);
        for (int i = 0; i < Rings; ++i)
        {
            float t = i / (Rings - 1f);
            float s = 1f - t;
            Vector3 center = 3f * s * s * t * p1 + 3f * s * t * t * p2 + t * t * t * end;
            Vector3 direction = (s * s * p1 + 2f * s * t * (p2 - p1) + t * t * (end - p2)).normalized;
            Vector3 first = Vector3.Cross(direction, Vector3.forward).normalized;
            Vector3 second = Vector3.Cross(direction, first);
            // Preserve the imported ring winding when populating its reflected coordinates.
            for (int side = 0; side < Sides; ++side)
            {
                float angle = side * Mathf.PI * 2f / Sides;
                vertices[i * Sides + side] = center + radius * (first * Mathf.Cos(angle) - second * Mathf.Sin(angle));
            }
        }
        mesh.vertices = vertices;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        plug.localPosition = end;
        plug.localRotation = plugRest * Quaternion.Euler(0, -48f * position, -64f * position);
    }

    public void OnDestroy()
    {
        if (mesh != null) Destroy(mesh);
    }
}
