"""Write the KSP part catalogue and deterministic VAB craft assemblies."""

from dataclasses import dataclass, field
from math import cos, sin, pi
from pathlib import Path
import shutil
import sys

from assets import CORE_H, FAIRINGS, INTER_H, MOUNTS, PAYLOAD_HEIGHTS, PROPULSION_H, ROOT, R, SKIRT_H, UPPER_H
from ground import HIGH_HOSE, HOSE_X, LIGHTNING_SOCKETS, LOW_HOSE, PAD_DECK, PAD_TOWER_X
from plumes import make_plumes

MOD = ROOT / "GameData" / "H3LaunchVehicle"
VAB = ROOT / "Ships" / "VAB"
PREFIX = "H3"
APP = "H3LaunchVehicle"
FLAG = APP + "/Flags/Japan"
LOC = {}
AVIONICS = .40
FAIR_BASE = .14
ADAPTER = .58
PAF = .17
ENGINE2_NODE = -2.15
STOCK_MASS = {"core": 5.2, "mount2": .98, "mount3": 1.14, "le9": 1.10,
              "interstage": .52, "upper": 1.68, "le5b3": .67, "avionics": .32,
              "upperOpen": 1.46, "propulsion": .17, "avionicsRcs": .32, "interstageTall": .52,
              "adapter125": .15, "adapter187": .20, "payloadsep": .12, "radial": .18,
              "srb3": 2.92, "fairings": .25, "fairingl": .28, "fairingw": .31}
CONFIGS = ((3,0,"S"),(2,2,"S"),(2,2,"L"),(2,4,"S"),(2,4,"L"),(2,4,"W"))
PROPELLANTS = {"core":[("LiquidFuel",2340),("Oxidizer",2860)],
               "upper":[("LiquidFuel",540),("Oxidizer",660)],"srb3":[("SolidFuel",767)],
               "propulsion":[("MonoPropellant",12.5)]}
PROPELLANTS["upperOpen"] = PROPELLANTS["upper"]
PAYLOADS = {
    "Sat35": ("kiku", "Kiku Pathfinder", 3.5, .55, 5_000_000),
    "Sat70": ("kirameki", "Kirameki Relay", 7.0, .85, 10_000_000),
    "Survey70": ("ibuki", "Ibuki Observatory", 7.0, .85, 5_000_000),
    "Survey110": ("daichi", "Daichi Observatory", 11.0, 1.15, 5_000_000),
    "Cargo110": ("wide-cargo", "Wide Cargo Demonstrator", 11.0, 1.2, 5_000_000),
    "Duna45": ("duna-surveyor", "Duna Surveyor", 4.5, .9, 15_000_000_000),
    "Cargo45": ("wide-duna-surveyor", "Wide Duna Surveyor", 4.5, 1.3, 15_000_000_000),
}


def fmt(value):
    if isinstance(value, (tuple,list)):
        return ",".join(fmt(x) for x in value)
    if isinstance(value,float):
        return f"{value:.8f}".rstrip("0").rstrip(".") or "0"
    return str(value)


def line(key,value):
    return f"{key} = {fmt(value)}"


def lines(**values):
    return [line(k,v) for k,v in values.items()]


def block(kind, *body):
    contents=[]
    for item in body:
        contents.extend(item if isinstance(item,list) else [item])
    return kind+"\n{\n"+"\n".join("\t"+s for element in contents
                                 for s in element.splitlines())+"\n}"


def mod(name,*body,**values):
    return block("MODULE",line("name",name),lines(**values),*body)


def resource(name,amount):
    return block("RESOURCE",lines(name=name,amount=amount,maxAmount=amount))


def stack(name, z, direction, size, x=0, side=0):
    return line("node_stack_"+name,(x,z,side,0,direction,0,size))


def standard_nodes(height,size=3):
    return [stack("top",height/2,1,size),stack("bottom",-height/2,-1,size)]


def loc(key,value):
    LOC[key]=value
    return "#LOC_H3_"+key


def part(folder, name, model, title, description, mass, category, nodes, *content, **extra):
    base = dict(module="Part",author="H3 Launch Vehicle contributors",rescaleFactor=1,
                TechRequired="highPerformanceFuelSystems",entryCost=12500,cost=3800,
                category=category,subcategory=0,attachRules=(1,0,1,1,0),
                mass=mass,bulkheadProfiles="size3",crashTolerance=12,maxTemp=2200,
                breakingForce=480,breakingTorque=480,dragModelType="default",
                maximum_drag=.2,minimum_drag=.2,angularDrag=1)
    base.update(extra)
    base.update(title=loc(name+"_title",title),description=loc(name+"_desc",description),
                manufacturer="#LOC_H3_maker",tags="h3 jaxa mhi japan tanegashima "+title.lower().replace("/"," "))
    cfg=block("PART",line("name",PREFIX+name),lines(**base),nodes,
              block("MODEL",line("model",f"{APP}/Assets/{model}")),*content)
    path=MOD/"Parts"/folder/(name+".cfg")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(cfg+"\n",encoding="utf-8")


def variant_module(options, default, name_prefix, material=None):
    variants=[]
    for ident,label,texture,color in options:
        tex=block("TEXTURE",lines(materialName=material,_MainTex=f"{APP}/Assets/{texture}")) if material else []
        variants.append(block("VARIANT",lines(name=ident,displayName=loc(name_prefix+ident,label),
                                               primaryColor=color,secondaryColor="#D3CFBB"),tex))
    return mod("ModulePartVariants",variants,baseVariant=default,useMultipleDragCubes="False")


def engine_effect(kind):
    audio=f"{APP}/Sounds/{kind}"
    plume={"srb3":"SRB_Large","le9":"hydroLOXFlame","le5b3":"exhaustFlames_blue"}[kind]
    curve=["emission = 0 0","emission = 0.06 0.15","emission = 1 1",
           "speed = 0 0.46","speed = 1 1","localOffset = 0,0,0",
           "localRotation = 0,0,0","localScale = "+("0.66,0.66,0.66" if kind=="srb3" else "0.76,0.76,0.76")]
    flame_point="thrustTransform"
    if kind=="le9":
        flame_point="thrustPoint"
        curve=["emission = 0 0","emission = .1 .5","emission = 1 1",
               "speed = 0 .8","speed = 1 1","localPosition = 0,0,.08","localScale = .9,.9,.9"]
    flame=block("MODEL_MULTI_PARTICLE",lines(modelName="Squad/FX/"+plume,
                                             transformName=flame_point),curve)
    peak={"le9":.63,"le5b3":.44,"srb3":.55}[kind]
    pitch=(.99,1) if kind=="le5b3" else (.90,1.02)
    run_audio=block("AUDIO",lines(channel="Ship",clip=audio+"-running",loop="true"),
                    "volume = 0 0",f"volume = .12 {peak*.27:.3f}",f"volume = 1 {peak}",
                    f"pitch = 0 {pitch[0]}",f"pitch = 1 {pitch[1]}")
    fire=block("AUDIO",lines(channel="Ship",clip=audio+"-ignition",volume=peak,pitch=1,loop="false"))
    stop=block("AUDIO",lines(channel="Ship",clip=audio+"-cutoff",volume=peak*.70,pitch=1,loop="false"))
    running=[run_audio,flame]
    additional=[]
    if kind=="le9":
        additional.append(block("h3VectorShock",block("PREFAB_PARTICLE",
                          lines(prefabName="fx_exhaustFlame_blue_small",transformName="thrustTransformYup"),
                          "emission = 0 0","emission = .05 1","emission = .5 3.5",
                          "emission = 1 5","speed = 0 .5","speed = 1 .8")))
    if kind=="srb3":
        running.extend([block("PREFAB_PARTICLE",lines(prefabName="fx_smokeTrail_veryLarge",
                         transformName="thrustTransform"),"emission = 0 0","emission = .08 .12",
                         "emission = 1 .84","speed = 0 .25","speed = 1 .96","localOffset = 0,0,.65"),
                        block("MODEL_PARTICLE",lines(modelName="Squad/FX/SRB_LargeSparks",
                         transformName="thrustTransform"),"emission = 0 0","emission = 1 .60",
                         "speed = 0 .5","speed = 1 1.18")])
    return block("EFFECTS",block("h3Running",running),block("h3Ignition",fire),
                 block("h3Cutoff",stop),additional)


def engine(kind, thrust, vac, sl):
    solid=kind=="srb3"
    props=[block("PROPELLANT",lines(name=n,ratio=v,DrawGauge=str(g)))
           for n,v,g in ([("SolidFuel",1,True)] if solid else
                         [("LiquidFuel",.9,True),("Oxidizer",1.1,False)])]
    settings=dict(engineID=kind,thrustVectorTransformName="thrustTransform",minThrust=0,
                  maxThrust=thrust,heatProduction=100 if solid else 64,
                  EngineType="SolidBooster" if solid else "LiquidFuel",
                  exhaustDamage="True",ignitionThreshold=.035,
                  runningEffectName="h3Running",engageEffectName="h3Ignition",
                  disengageEffectName="h3Cutoff",flameoutEffectName="h3Cutoff")
    if solid:
        keys=[(0,.22),(.035,.67),(.15,.80),(.32,.91),(.64,.99),(.91,1),(1,.89)]
        props.append(block("thrustCurve",[line("key",f"{a} {b}") for a,b in keys]))
        settings.update(throttleLocked="True",allowShutdown="False",allowRestart="False",
                        useThrustCurve="True",curveResource="SolidFuel",exhaustDamageDistanceOffset=.45)
    else:
        settings.update(allowShutdown="True",allowRestart="True")
    if kind=="le9":
        settings["powerEffectName"]="h3VectorShock"
    props.append(block("atmosphereCurve",f"key = 0 {vac}",f"key = 1 {sl}","key = 6 0.001"))
    return mod("ModuleEnginesFX",props,**settings)


def fairing_module(code):
    l,r,o=FAIRINGS[code]
    mass={"S":.30,"L":.47,"W":.52}[code]
    shell=block("CONE",lines(transformName="h3Shell",mass=mass/2,CoM=(.95,l*.41,0),
                            rootOffset=(0,0,0)))
    return mod("ModuleSimpleAdjustableFairing",shell,numSlices=2,maxSegments=0,
               deploySpeed=12,deployAngularSpeed=.45,deployOnStage="True",
               autoDeploy="False",transparentEditor="False",editorOpenOffset=(1.87,0,0),
               shieldingCenter=(0,l*.46,0),shieldingBaseRadius=l*.565,
               stagingToggleEnabledEditor="True")


def electricity_draw(rate):
    return block("RESOURCE", lines(name="ElectricCharge", rate=rate))


def guidance(sas=2, antenna_power=5000, antenna_type="INTERNAL"):
    return [mod("ModuleCommand",electricity_draw(.034),minimumCrew=0),
            mod("ModuleSAS",SASServiceLevel=sas),mod("ModuleDataTransmitter",
            antennaType=antenna_type,packetInterval=.55,packetSize=2,packetResourceCost=8,
            requiredResource="ElectricCharge",antennaPower=antenna_power,antennaCombinable="False")]


def make_cfgs():
    LOC["maker"]="Mitsubishi Heavy Industries / JAXA"
    mass=STOCK_MASS
    colors=("#AF874C","#C7284F","#342925","#B6A781")
    core_options=[(key,label,"core-"+key.lower(),color) for (key,label),color in zip(
        (("Japan","Japan lettering + flag"),("Flag","Japan flag"),("Text","Japan lettering"),
         ("Plain","Unmarked insulation")),colors)]
    part("FirstStage","core","core","H3 First Stage Propellant Tank",
         "Full-length 3.125 m core tank with exposed insulation, ribbed structure and longitudinal raceways.",
         mass["core"],"FuelTank",standard_nodes(CORE_H),variant_module(core_options,"Japan","core_","core-japan"),
         [resource(n,a) for n,a in PROPELLANTS["core"]])
    for count, positions in MOUNTS.items():
        nodes=[stack("top",SKIRT_H/2,1,3),stack("ground",-SKIRT_H/2,-1,3)]
        nodes += [stack("engine"+str(i),-SKIRT_H/2,-1,1,x,y)
                  for i,(x,y) in enumerate(positions,1)]
        part("FirstStage","mount"+str(count),"mount"+str(count),f"H3 {count}-Engine Thrust Structure",
             f"Metallic aft skirt with {count} separate mounts for gimballed LE-9 engines.",
             mass["mount"+str(count)],"Structural",nodes,cost=1870)
    for vac in (False,True):
        kind="le5b3" if vac else "le9"
        nodes=[stack("top",0,1,2 if vac else 1)]
        if vac:
            nodes.append(stack("bottom",ENGINE2_NODE,-1,2))
        part("SecondStage" if vac else "FirstStage",kind,kind,
             "LE-5B-3 Vacuum Engine" if vac else "LE-9 Main Engine",
             "Restartable upper-stage engine. Its lower node mates to the H3 interstage." if vac
             else "A single independently throttleable, gimballed engine for the H3 core stage.",
             mass[kind],"Engine",nodes,engine_effect(kind),engine(kind,112,423,93) if vac else
             engine(kind,298,388,304),mod("ModuleGimbal",gimbalTransformName="gimbalPivot",
             gimbalRange=2.3 if vac else 4.2,enableRoll="False" if vac else "True",
             useGimbalResponseSpeed="True",gimbalResponseSpeed=7),
             TechRequired="veryHeavyRocketry",cost=4700,bulkheadProfiles="size1,size2",
             stagingIcon="LIQUID_ENGINE")
    part("SecondStage","upper","upper","H3 Second Stage Propellant Tank",
         "Upper-stage tank sized for the LE-5B-3 with separate stack interfaces for avionics and propulsion.",
         mass["upper"],"FuelTank",standard_nodes(UPPER_H),[resource(n,a) for n,a in PROPELLANTS["upper"]])
    part("SecondStage","upperOpen","upperOpen","H3 Second Stage Tank (Open Aft)",
         "Shortened tank section for the separate LOX dome and thrust frame. Carries the same liquid propellant as the original tank.",
         mass["upperOpen"],"FuelTank",standard_nodes(UPPER_H-PROPULSION_H),
         [resource(n,a) for n,a in PROPELLANTS["upperOpen"]])
    part("SecondStage","propulsion","propulsion","H3 Upper-Stage Propulsion Structure",
         "Open LOX dome, thrust frame, feedlines and eight attitude-only gas jets. Enable RCS after core separation.",
         mass["propulsion"],"Control",standard_nodes(PROPULSION_H),
         mod("ModuleRCSFX",block("atmosphereCurve","key = 0 220","key = 1 95"),
             thrusterTransformName="h3GasJet",useZaxis="True",thrusterPower=.16,
             resourceName="MonoPropellant",resourceFlowMode="STAGE_PRIORITY_FLOW",
             enablePitch="true",enableYaw="true",enableRoll="true",
             enableX="false",enableY="false",enableZ="false",stagingEnabled="False"),
         resource("MonoPropellant",12.5),cost=2200)
    for key,label in (("interstage","H3 Interstage and Stage Separator"),
                      ("interstageTall","H3 Interstage (Propulsion Frame)")):
        part("SecondStage",key,key,label,
             "Hollow interstage. Fit its upper node to the lower LE-5B-3 node so the engine sits inside the skirt.",
             mass[key],"Coupling",[stack("top",INTER_H/2+ENGINE2_NODE,1,2),
                                   stack("bottom",-INTER_H/2,-1,3)],
             lines(fx_gasBurst_white="0,-.69,0,0,1,0,decouple",sound_vent_large="decouple"),
             mod("ModuleDecouple",ejectionForce=75,explosiveNodeID="top",stagingEnabled="True"),
             stagingIcon="DECOUPLER_VERT",stageOffset=1,childStageOffset=1,
             fuelCrossFeed="False",cost=1680)
    part("SecondStage","avionics","avionics","H3 Avionics and Guidance Ring",
         "Vehicle guidance, telemetry and backup attitude authority.",
         mass["avionics"],"Pods",standard_nodes(AVIONICS),guidance(3),
         mod("ModuleReactionWheel",electricity_draw(.09),
             PitchTorque=1.6,YawTorque=1.6,RollTorque=1.35),resource("ElectricCharge",240),
         vesselType="Probe",cost=2600)
    part("SecondStage","avionicsRcs","avionics","H3 Avionics Ring (Gas-Jet Stage)",
         "Guidance ring with light backup torque. Use the propulsion structure's gas jets for coast attitude control.",
         mass["avionicsRcs"],"Pods",standard_nodes(AVIONICS),guidance(3),
         mod("ModuleReactionWheel",electricity_draw(.035),PitchTorque=.18,YawTorque=.18,RollTorque=.15),
         resource("ElectricCharge",240),vesselType="Probe",cost=2600)
    part("Boosters","srb3","srb3","SRB-3 Solid Rocket Booster",
         "A strap-on booster with an integral nose cap and a tailoff near burnout.",
         mass["srb3"],"Engine",[line("node_stack_mount",(-.77,.65,0,-1,0,0,1)),
                               line("node_attach",(-.77,.65,0,-1,0,0,1))],
         engine_effect("srb3"),engine("srb3",236,264,248),resource("SolidFuel",767),
         attachRules=(1,1,1,1,0),stagingIcon="SOLID_BOOSTER",bulkheadProfiles="srf,size1",
         TechRequired="veryHeavyRocketry",cost=3300)
    part("Boosters","radial","radial","H3 SRB-3 Radial Separation Hardware",
         "Two saddles on a common radial separator. Fit the SRB-3 stack node to the outboard node.",
         mass["radial"],"Coupling",[line("node_attach",(-.075,0,0,-1,0,0,1)),
                                   line("node_stack_out",(.145,0,0,1,0,0,1))],
         lines(fx_gasBurst_white="-.075,0,0,1,0,0,decouple",sound_vent_large="decouple"),
         mod("ModuleAnchoredDecoupler",anchorName="anchor",ejectionForce=210,explosiveNodeID="srf"),
         stageOffset=1,childStageOffset=1,stagingIcon="DECOUPLER_HOR",fuelCrossFeed="False",
         attachRules=(0,1,1,1,0),bulkheadProfiles="srf,size1",cost=580)
    for code,(l,r,o) in FAIRINGS.items():
        lower=code.lower()
        names=[("standard","Operational H3"),("flag","Japan flag"),("blank","Unmarked white")]
        if code=="S":
            names.extend([("tf1","Test Flight 1 tribute"),("tf2","Test Flight 2 tribute"),
                          ("eval","H3-30S evaluation tribute")])
        elif code=="L":
            names.append(("mmx","MMX tribute"))
        else:
            names.append(("htvx","HTV-X tribute"))
        swatches={"standard":"#214F86","flag":"#BC1636","blank":"#E1E5E4",
                  "tf1":"#A72C29","tf2":"#276FAD","eval":"#4D6096","mmx":"#8F394B","htvx":"#4C849C"}
        texture_prefix="fair-"+lower+"-"
        options=[(ident,label,texture_prefix+ident,swatches[ident]) for ident,label in names]
        kind={"S":"Short","L":"Long","W":"Wide"}[code]
        part("Fairings","fairing"+lower,"fairing"+lower,f"H3 {kind} Fairing ({code})",
             "Two-piece payload enclosure with custom half-shells and a shielded payload bay.",
             mass["fairing"+lower],"Payload",standard_nodes(FAIR_BASE*2),
             fairing_module(code),mod("ModuleCargoBay",DeployModuleIndex=0,closedPosition=0,
             lookupRadius=l*.56,nodeInnerForeID="top",nodeOuterAftID="bottom"),
             variant_module(options,"standard","fair_"+lower+"_"),
             mod("H3FairingLivery",liveryPath=f"{APP}/Assets/{texture_prefix}",
                 shellRenderer=texture_prefix+"standard_mesh"),
             stageOffset=1,childStageOffset=1,
             stagingIcon="FUEL_TANK",TechRequired="advConstruction",cost=2260)
    for a,size,depth in (("adapter125",1,1.25),("adapter187",2,1.875)):
        part("Structural",a,a,f"H3 Payload Adapter ({depth} m)",
             "Conical payload support for use inside an H3 enclosure.",mass[a],"Structural",
             [stack("top",ADAPTER/2,1,size),stack("bottom",-ADAPTER/2,-1,3)],cost=390)
    part("Structural","payloadsep","payloadsep","H3 Payload Separation Ring",
         "Low-impulse 1.25 m payload separator. The ring remains with the launcher.",
         mass["payloadsep"],"Coupling",standard_nodes(PAF,1),
         lines(fx_gasBurst_white="0,.085,0,0,1,0,decouple",sound_vent_large="decouple"),
         mod("ModuleDecouple",ejectionForce=13,explosiveNodeID="top",stagingEnabled="True"),
         stagingIcon="DECOUPLER_VERT",stageOffset=1,childStageOffset=1,bulkheadProfiles="size1",
         fuelCrossFeed="False",cost=360)
    for key,(model,title,mass,torque,antenna) in PAYLOADS.items():
        power=mod("ModuleGenerator",block("OUTPUT_RESOURCE",lines(name="ElectricCharge",rate=.13)),
                  isAlwaysActive="true")
        wheel=mod("ModuleReactionWheel",electricity_draw(.045),
                  PitchTorque=torque,YawTorque=torque,RollTorque=torque)
        part("Demonstration",key,model,title,
             f"{mass:g} tonne H3 demonstration payload with onboard power, SAS, three-axis reaction wheels and a direct CommNet antenna.",
             mass,"Pods",[stack("bottom",-PAYLOAD_HEIGHTS[model]/2,-1,1)],
             guidance(3 if antenna > 10_000_000 else 2, antenna, "DIRECT"),power,wheel,
             resource("ElectricCharge",220),vesselType="Probe",cost=1550,bulkheadProfiles="size1")
    make_ground_cfgs()
    locfile=MOD/"Localization"/"en-us.cfg"
    locfile.parent.mkdir(exist_ok=True)
    locfile.write_text(block("Localization",block("en-us",
                           [line("#LOC_H3_"+key,value) for key,value in LOC.items()]))+"\n",encoding="utf-8")
    make_plumes(MOD, block, lines, line, mod)
    make_gas_jet_fx()


def make_ground_cfgs():
    pad_nodes=[stack("top",0,1,3),stack("service",PAD_DECK,1,3,PAD_TOWER_X),stack("duct",-1.10,-1,3),
               stack("yard",PAD_DECK,1,2,-5.12)]
    pad_nodes.extend(stack("light"+str(i),PAD_DECK,1,2,x,z)
                     for i,(x,z) in enumerate(LIGHTNING_SOCKETS,1))
    layouts=mod("ModulePartVariants",[
        block("VARIANT",lines(name=name,displayName=label,primaryColor="#C4D0DC",secondaryColor="#2C4E7A"),
              block("GAMEOBJECTS",lines(ml5LayoutStandard=on,ml5LayoutTwo=off)))
        for name,label,on,off in (("Standard","Zero or four boosters","true","false"),
                                  ("TwoBoosters","Two boosters","false","true"))],
        baseVariant="Standard",useMultipleDragCubes="False")
    part("Ground","ml5","ml5","H3 ML5 Movable Launcher",
         "Yoshinobu launch deck with four retracting hold-downs and an open exhaust bay. Use its part action window to load LiquidFuel and Oxidizer, supply ground power, and retract the umbilicals. Stage the platform after LE-9 ignition to release the vehicle. Select the hold-down layout for the installed boosters.",
         16.0,"Structural",pad_nodes,layouts,
         mod("H3GroundPad",trf_towerPivot_name="ml5Pivot",trf_towerStretch_name="ml5Stretch",
             trf_anchor_name="ml5Anchor",trf_animationRoot_name="ml5Animation",anim_decouple_name="",
             fuelingRate=194,powerRate=32),
         attachRules=(1,0,1,1,0),stagingIcon="CLAMP",maxTemp=3600,skinMaxTemp=3600,
         crashTolerance=170,breakingForce=1800,breakingTorque=1800,bulkheadProfiles="size3",cost=12100)
    for key,label in (("mast","ML5 Umbilical Service Mast (JAXA)"),("mastBare","ML5 Umbilical Service Mast (Unmarked)")):
        part("Ground",key,key,label,
             "Stationary service mast with access decks, ladders, and upper and lower umbilical sockets. Attach it to the Movable Launcher's Service node. The mast remains on the deck as the hoses retract and the vehicle lifts off.",
             4.0,"Structural",[stack("bottom",0,-1,3),stack("upper",HIGH_HOSE,1,1,HOSE_X),
             stack("lower",LOW_HOSE,1,1,HOSE_X)],crashTolerance=125,maxTemp=3300,skinMaxTemp=3300,cost=8400)
    for key,label,description,sag,radius in (
            ("hoseUpper","ML5 Upper Umbilical (Fairing)",
             "Orange service hose for the mast's upper socket, aligned with the fairing. The connector withdraws toward the mast when the Movable Launcher disconnects services.",1.28,.074),
            ("hoseLower","ML5 Lower Umbilical (Upper Stage)",
             "Orange service hose for the mast's lower socket, aligned with the upper stage. The connector withdraws toward the mast when the Movable Launcher disconnects fuel and electrical service.",1.02,.091)):
        part("Ground",key,key,label,description,
             .09,"Utility",[stack("bottom",0,-1,1)],mod("H3GroundHose",reach=2.06,sag=sag,radius=radius),
             maxTemp=3250,skinMaxTemp=3250,cost=500)
    part("Ground","lightning","lightning","Yoshinobu Lightning Protection Tower",
         "Red-and-white lattice tower with an air terminal and concrete footing. Mount one at either Lightning socket on the Movable Launcher. The tower stays with the platform after vehicle release.",
         .64,"Structural",[stack("bottom",0,-1,2)],maxTemp=2700,cost=820)
    part("Ground","serviceYard","serviceYard","Yoshinobu Service Yard",
         "Compact pump house with storage vessels, manifold pipes, and access railings. Fits the Movable Launcher's outboard Yard node. The platform controls the connected vehicle's fuel and power supply.",
         .90,"Structural",[stack("bottom",0,-1,2)],maxTemp=2700,cost=780)
    part("Ground","trench","trench","Yoshinobu Flame Trench Walls",
         "Concrete sidewalls for the ML5 exhaust bay. Attach them to the Duct node under the deck. The open centre and ends leave clearance for the LE-9 and SRB-3 exhaust paths.",
         4.5,"Structural",[stack("top",0,1,3)],maxTemp=3600,skinMaxTemp=3600,
         crashTolerance=165,cost=1250)


def make_gas_jet_fx():
    mesh = "Cylinder"
    material = block("MATERIAL", lines(transform=mesh,shader="Waterfall/Additive (Dynamic)"),
                     block("COLOR",lines(colorName="_StartTint",colorValue=(.66,.77,.85,1))),
                     block("COLOR",lines(colorName="_EndTint",colorValue=(.18,.27,.39,1))),
                     [block("FLOAT",lines(floatName=key,value=value)) for key,value in {
                         "_Brightness":0,"_FadeIn":.02,"_FadeOut":.68,"_Falloff":1.8,
                         "_Fresnel":2.1,"_TintFalloff":1.2}.items()])
    model = block("MODEL",lines(path="Waterfall/FX/fx-cylinder",positionOffset=(0,0,-.018),
                                rotationOffset=(-90,0,0),scaleOffset=(.113,.54,.113)),material)
    def modifier(name, controller, field, *keys):
        return block("FLOATMODIFIER",lines(name=name,controllerName=controller,transformName=mesh,
                     combinationType="REPLACE",floatName=field),block("floatCurve",list(keys)))
    effect = block("EFFECT",lines(name="gasJet",parentName="h3GasJet"),model,
                   modifier("pulse","pulse","_Brightness","key = 0 0","key = .25 .025","key = 1 .13"),
                   modifier("spread","air","_ExpandLinear","key = 0 1.25 0 0","key = 1.12 .22 0 0"))
    controllers = [block("CONTROLLER",lines(name="pulse",linkedTo="rcs",
                   thrusterTransformName="h3GasJet",responseRateUp=26,responseRateDown=21)),
                   block("CONTROLLER",lines(name="air",linkedTo="atmosphere_density"))]
    config = block("@PART[H3propulsion]:NEEDS[Waterfall]:FOR[H3LaunchVehicle]",
                   mod("ModuleWaterfallFX",controllers,effect,moduleID="H3gasJetVisual"))
    (MOD/"Waterfall"/"gas-jet.cfg").write_text(config+"\n",encoding="utf-8")


@dataclass
class CraftPart:
    key: str
    pos: tuple
    number: int
    angle: float = 0
    stage: int = -1
    parent: object = None
    linked: list = field(default_factory=list)
    nodes: list = field(default_factory=list)
    symmetry: list = field(default_factory=list)
    modules: list = field(default_factory=list)
    uses_surface: bool = False

    @property
    def id(self):
        internal = self.key if self.key=="launchClamp1" else PREFIX+self.key
        return f"{internal}_{4287600000-self.number}"

    def attach(self,parent,own,parent_node,local,parent_local,surface=False):
        self.parent=parent
        self.uses_surface=surface
        parent.linked.append(self)
        self.nodes.append((own,parent,local,"srfN" if surface else "attN"))
        if not surface:
            parent.nodes.append((parent_node,self,parent_local,"attN"))
        return self

    def write(self):
        q=(0,-sin(self.angle/2),0,cos(self.angle/2))
        p=self.pos
        values=lines(part=self.id,partName="Part",persistentId=2214000000+self.number,
                     pos=p,attPos=(0,0,0),attPos0=p,rot=q,attRot=(0,0,0,1),attRot0=q,
                     mir=(1,1,1),symMethod="Radial",autostrutMode="Off",rigidAttachment="False",
                     istg=self.stage,resPri=0,dstg=max(0,self.stage),sidx=-1,sqor=-1,sepI=-1,
                     attm=1 if self.uses_surface else 0,modCost=0,modMass=0,modSize=(0,0,0))
        refs=[line("link",x.id) for x in self.linked]+[line("sym",x.id) for x in self.symmetry]
        for node,target,local,ty in self.nodes:
            p=fmt(local).replace(",","|")
            if ty=="srfN":
                normal="0|0|-1" if self.key=="launchClamp1" else "-1|0|0"
                refs.append(line(ty,f"{node},{target.id},collision,{p},{normal},{p}"))
            else:
                up_nodes={"top","service","yard","light1","light2","upper","lower"}
                direction = "1|0|0" if node=="out" else "-1|0|0" if node=="mount" else (
                    "0|1|0" if node in up_nodes else "0|-1|0")
                refs.append(line(ty,f"{node},{target.id}_{p}_{direction}_{p}_{direction}"))
        resources=[block("RESOURCE",lines(name=n,amount=a,maxAmount=a,flowState="True",
                    isTweakable="True",hideFlow="False",isVisible="True",flowMode="Both"))
                   for n,a in PROPELLANTS.get(self.key,())]
        return block("PART",values,refs,block("EVENTS"),block("ACTIONS"),block("PARTDATA"),
                     self.modules,resources)


def craft(count, boost, code, payload="", variant="standard", infrastructure=False):
    name=f"H3-{count}{boost}{code}"
    if payload:
        name+=" - "+PAYLOADS[payload][1]
    if infrastructure:
        name+=" - ML5"
    step=0
    parts=[]
    def new(key,y,x=0,z=0,a=0,stage=-1):
        nonlocal step
        step+=1
        p=CraftPart(key,(x,y,z),step,a,stage)
        parts.append(p)
        return p
    def attach_stack(child,parent,child_node,parent_node,cl,pl,x=0,z=0):
        return child.attach(parent,child_node,parent_node,(0,cl,0),(x,pl,z))
    root=new("avionicsRcs",17)
    tank_length=UPPER_H-PROPULSION_H
    upper=attach_stack(new("upperOpen",17-AVIONICS/2-tank_length/2),root,"top","bottom",tank_length/2,-AVIONICS/2)
    tank_bottom=upper.pos[1]-tank_length/2
    mount_frame=attach_stack(new("propulsion",tank_bottom-PROPULSION_H/2),upper,
                             "top","bottom",PROPULSION_H/2,-tank_length/2)
    ub=mount_frame.pos[1]-PROPULSION_H/2
    # Stages are ordered from highest index at ignition to zero at payload release.
    secondary=attach_stack(new("le5b3",ub,stage=2),mount_frame,"top","bottom",0,-PROPULSION_H/2)
    inter=attach_stack(new("interstageTall",ub-INTER_H/2,stage=3),secondary,
                       "top","bottom",INTER_H/2+ENGINE2_NODE,ENGINE2_NODE)
    core=attach_stack(new("core",ub-INTER_H-CORE_H/2),inter,"top","bottom",CORE_H/2,-INTER_H/2)
    mount=attach_stack(new("mount"+str(count),core.pos[1]-CORE_H/2-SKIRT_H/2),core,
                       "top","bottom",SKIRT_H/2,-CORE_H/2)
    engines=[]
    for i,(x,z) in enumerate(MOUNTS[count],1):
        engines.append(attach_stack(new("le9",mount.pos[1]-SKIRT_H/2,x,z,
                                       stage=6 if boost else 5),mount,"top","engine"+str(i),0,-SKIRT_H/2,x,z))
    for p in engines:
        p.symmetry=[q for q in engines if q is not p]
    radials, boosters=[],[]
    for i in range(boost):
        a=i*2*pi/boost+(pi/4 if boost==4 else pi/2)
        c,s=cos(a),sin(a)
        yr=core.pos[1]-6.70
        dist=R+.075
        radial=new("radial",yr,dist*c,dist*s,a,4)
        radial.attach(core,"srfAttach","",(-.075,0,0),(R*c,-6.70,R*s),surface=True)
        dist+=.145+.77
        booster=new("srb3",yr-.65,dist*c,dist*s,a,5)
        booster.attach(radial,"mount","out",(-.77,.65,0),(.145,0,0))
        radials.append(radial)
        boosters.append(booster)
    for group in (radials,boosters):
        for p in group:
            p.symmetry=[q for q in group if q is not p]
    if infrastructure:
        pad=new("ml5",mount.pos[1]-SKIRT_H/2,stage=5 if boost else 4)
        attach_stack(pad,mount,"top","ground",0,-SKIRT_H/2)
        pad.modules.append(mod("ModulePartVariants",selectedVariant="TwoBoosters" if boost==2 else "Standard"))
        add_ground(new,attach_stack,pad)
    else:
        clamps=[]
        clamp_lug=(0,1.354437,.8069194)
        clamp_z=core.pos[1]-CORE_H/2+1.50
        for sign in (-1,1):
            x=sign*(R+clamp_lug[2])
            clamp=new("launchClamp1",clamp_z-clamp_lug[1],x,0,sign*pi/2,5 if boost else 4)
            clamp.attach(core,"srfAttach","",clamp_lug,(sign*R,clamp_z-core.pos[1],0),surface=True)
            clamp.modules.append(mod("LaunchClamp",isEnabled="True",height=3.10,scaleFactor=1.22,
                                     towerRot=(0,sin(sign*pi/4),0,cos(sign*pi/4)),stagingEnabled="True"))
            clamps.append(clamp)
        for p in clamps:
            p.symmetry=[q for q in clamps if q is not p]
    fair=attach_stack(new("fairing"+code.lower(),17+AVIONICS/2+FAIR_BASE,stage=1),
                      root,"bottom","top",-FAIR_BASE,AVIONICS/2)
    fair.modules.append(mod("ModuleSimpleAdjustableFairing",block("ACTIONS",block("DeployAction",
                            lines(actionGroup="Custom01",wasActiveBeforePartWasAdjusted="False"))),
                            deployed="False",numSegments=0,
                            transparentEditor="False",openFairing="False",autoDeploy="False",
                            stagingEnabled="True"))
    fair.modules.append(mod("ModuleCargoBay",stagingEnabled="True"))
    fair.modules.append(mod("ModulePartVariants",selectedVariant=variant,stagingEnabled="True"))
    adapter=attach_stack(new("adapter125",fair.pos[1]+FAIR_BASE+ADAPTER/2),fair,
                         "bottom","top",-ADAPTER/2,FAIR_BASE)
    paf=attach_stack(new("payloadsep",adapter.pos[1]+ADAPTER/2+PAF/2,stage=0),adapter,
                     "bottom","top",-PAF/2,ADAPTER/2)
    if payload:
        height=PAYLOAD_HEIGHTS[PAYLOADS[payload][0]]
        attach_stack(new(payload,paf.pos[1]+PAF/2+height/2),paf,"bottom","top",-height/2,PAF/2)
    description=("H3 modular launcher with "+(PAYLOADS[payload][1]+"." if payload else
                 "an empty 1.25 m payload interface."))
    width=6.9 if boost==2 else 5.05 if boost==4 else 3.19
    size=(width,34.36 if code=="S" else 37.96,width)
    if infrastructure:
        add_ground_scenery(new,attach_stack,pad)
        size=(15.1,41.4,15.4)
        description += " Includes the ML5 launch deck, service mast, retracting umbilicals, two lightning towers, service yard, and flame trench. Retract the umbilicals, then stage the LE-9s before releasing the platform."
    header=lines(ship=name,version="1.12.5",description=description,type="VAB",
                 size=size,steamPublishedFileId=0,
                 persistentId=2315000000+100*count+10*boost+ord(code),rot=(0,0,0,1),
                 missionFlag=FLAG,vesselType="Probe")
    return name,"\n".join(header+[p.write() for p in parts])+"\n",parts


def add_ground(new,attach_stack,pad):
    tower_y=pad.pos[1]+PAD_DECK
    tower=new("mast",tower_y,PAD_TOWER_X)
    attach_stack(tower,pad,"bottom","service",0,PAD_DECK,PAD_TOWER_X)
    for key,height,port in (("hoseUpper",HIGH_HOSE,"upper"),("hoseLower",LOW_HOSE,"lower")):
        hose=new(key,tower_y+height,PAD_TOWER_X+HOSE_X)
        attach_stack(hose,tower,"bottom",port,0,height,HOSE_X)


def add_ground_scenery(new,attach_stack,pad):
    deck_y=pad.pos[1]+PAD_DECK
    for i,(x,z) in enumerate(LIGHTNING_SOCKETS,1):
        attach_stack(new("lightning",deck_y,x,z),pad,"bottom","light"+str(i),0,PAD_DECK,x,z)
    attach_stack(new("serviceYard",deck_y,-5.12),pad,"bottom","yard",0,PAD_DECK,-5.12)
    attach_stack(new("trench",pad.pos[1]-1.10),pad,"top","duct",0,-1.10)


def make_subassemblies():
    subassembly=ROOT/"Ships"/"Subassemblies"
    subassembly.mkdir(parents=True,exist_ok=True)
    for name,mode in (("H3 ML5 Minimal","minimal"),("H3 ML5 and Service Tower","standard"),
                      ("H3 Yoshinobu Full Ground Set","full"),("H3 Lightning Protection Tower","light")):
        parts=[]
        def new(key,y,x=0,z=0):
            part=CraftPart(key,(x,y,z),len(parts)+1)
            parts.append(part)
            return part
        def attach_stack(child,parent,child_node,parent_node,cl,pl,x=0,z=0):
            child.attach(parent,child_node,parent_node,(0,cl,0),(x,pl,z))
        pad=new("lightning" if mode=="light" else "ml5",0)
        if mode in ("standard","full"):
            add_ground(new,attach_stack,pad)
        if mode=="full":
            add_ground_scenery(new,attach_stack,pad)
        header=lines(ship=name,version="1.12.5",description="H3 modular ground equipment",type="VAB",
                     size=(15.1,38,15.1),steamPublishedFileId=0,persistentId=2315000900+len(parts),
                     rot=(0,0,0,1),missionFlag=FLAG,vesselType="Base")
        (subassembly/(name+".craft")).write_text("\n".join(header+[p.write() for p in parts])+"\n",encoding="utf-8")


def demo_for(count,boost,c):
    return {(3,0,"S"):"Sat35",(2,2,"S"):"Sat70",(2,2,"L"):"Survey70",
            (2,4,"S"):"Survey110",(2,4,"L"):"Duna45",(2,4,"W"):"Cargo110"}[(count,boost,c)]


def make_crafts():
    VAB.mkdir(parents=True,exist_ok=True)
    requests=[]
    for count,boost,code in CONFIGS:
        requests.append((count,boost,code,"","standard"))
        variant="eval" if count==3 else "htvx" if code=="W" else "mmx" if code=="L" and boost==4 else "standard"
        requests.append((count,boost,code,demo_for(count,boost,code),variant))
    requests.extend(((2,4,"L","Survey110","mmx"),(2,4,"W","Cargo45","htvx")))
    for request in requests:
        name,body,parts=craft(*request)
        assert len({p.id for p in parts})==len(parts)
        assert all(p.parent is not None for p in parts[1:])
        (VAB/(name+".craft")).write_text(body,encoding="utf-8")
        name,body,_=craft(*request,infrastructure=True)
        (VAB/(name+".craft")).write_text(body,encoding="utf-8")
    make_subassemblies()


def make_manifest():
    import json
    (MOD/"H3LaunchVehicle.version").write_text(json.dumps({
        "NAME":"H3 Launch Vehicle","VERSION":{"MAJOR":0,"MINOR":2,"PATCH":1,"BUILD":0},
        "KSP_VERSION":{"MAJOR":1,"MINOR":12,"PATCH":5},
    },indent=2)+"\n",encoding="utf-8")
    from PIL import Image,ImageDraw
    flag=Image.new("RGB",(384,256),(250,250,249))
    ImageDraw.Draw(flag).ellipse((115,51,269,205),fill=(188,0,45))
    path=MOD/"Flags"
    path.mkdir(exist_ok=True)
    flag.save(path/"Japan.png")


if __name__=="__main__":
    make_cfgs()
    make_crafts()
    make_manifest()
