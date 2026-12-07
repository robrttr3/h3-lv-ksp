"""Verify shipped file references, KSP model metadata and all craft trees."""

import re
import wave
from math import hypot
import numpy as np

from assets import ASSETS, FAIRINGS, MOUNTS, Mu, R, UPPER_H, PROPULSION_H, fair_profile
from build import ADAPTER, CONFIGS, FAIR_BASE, MOD, PAF, PAYLOADS, PROPELLANTS, ROOT, STOCK_MASS, VAB, craft, demo_for
from ground import PAD_OPEN, PAD_TOWER_X


def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)


def main():
    parts = {}
    localization = (MOD/"Localization"/"en-us.cfg").read_text(encoding="utf-8")
    translated = set(re.findall(r"^\s*(#LOC_H3_\w+) = \S", localization, re.M))
    for path in (MOD/"Parts").rglob("*.cfg"):
        cfg = path.read_text(encoding="utf-8")
        key = re.search(r"^\tname = (\w+)$",cfg,re.M)[1]
        assert key not in parts, key
        parts[key] = cfg
        assert cfg.count("{") == cfg.count("}"), path
        assert set(re.findall(r"#LOC_H3_\w+", cfg)) <= translated, path
        asset = re.search(r"^\t\tmodel = H3LaunchVehicle/Assets/([\w-]+)$",cfg,re.M)[1]
        assert (ASSETS/(asset+".mu")).is_file(), asset
        for uri in re.findall(r"^\s*(?:_MainTex|clip) = H3LaunchVehicle/(.+)$", cfg, re.M):
            folder,stem = uri.strip().split("/",1)
            extension = ".wav" if folder=="Sounds" else ".dds"
            assert (MOD/folder/(stem+extension)).is_file(), uri
    assert len(parts)==35
    for code in FAIRINGS:
        prefix = "fair-" + code.lower() + "-"
        cfg = parts["H3fairing" + code.lower()]
        assert "name = H3FairingLivery" in cfg
        assert f"liveryPath = H3LaunchVehicle/Assets/{prefix}" in cfg
        assert f"shellRenderer = {prefix}standard_mesh" in cfg
        choices = re.findall(r"^\t\t\tname = (\w+)$", cfg, re.M)
        assert {"standard", "flag", "blank"} <= set(choices)
        assert all((ASSETS / (prefix + choice + ".dds")).is_file() for choice in choices)
    assets={}
    for path in ASSETS.glob("*.mu"):
        data=Mu().read(str(path))
        assert data and data.obj.transform.name==path.stem, path
        assets[path.stem]=data
        nodes=list(walk(data.obj))
        assert any(getattr(n,"renderer",None) for n in nodes), path
        assert any(getattr(n,"collider",None) for n in nodes), path
        for tex in data.textures:
            assert (ASSETS/tex.name).is_file(), (path,tex.name)
        if path.stem in ("le9","le5b3","srb3"):
            thrust=[n for n in nodes if n.transform.name=="thrustTransform"]
            assert len(thrust)==1, path
            if path.stem=="srb3":
                assert thrust[0].transform.localRotation[1]<-.7, path
        if path.stem in ("le9","le5b3"):
            gimbal=next(n for n in nodes if n.transform.name=="gimbalPivot")
            assert gimbal.transform.localRotation[1]<-.7, path
            assert thrust[0] in gimbal.children and thrust[0].transform.localRotation[0]>.999,path
        if path.stem=="le9":
            effects=parts["H3le9"]
            names={n.transform.name for n in gimbal.children}
            assert {"thrustPoint","thrustTransformYup","smokePoint"} <= names,path
            assert "Squad/FX/hydroLOXFlame" in effects and "fx_exhaustFlame_blue_small" in effects,path
        if path.stem=="le5b3":
            hardware=next(n for n in nodes if n.transform.name=="gimballedHardware")
            throat=next(n for n in hardware.children if n.transform.name=="nozzleThroat")
            bell=next(n.shared_mesh for n in hardware.children if n.transform.name=="bell_mesh")
            collar=next(n.shared_mesh for n in throat.children if n.transform.name=="titanium_mesh")
            chamber_face=next(n.shared_mesh for n in throat.children if n.transform.name=="dark_mesh")
            chamber=next(n.shared_mesh for n in hardware.children if n.transform.name=="jacket_mesh")
            bell_end=max(z for _,_,z in bell.verts)
            collar_min=min(z for _,_,z in collar.verts)
            collar_max=max(z for _,_,z in collar.verts)
            assert collar_min < bell_end < collar_max,path
            assert any(collar_min < z < collar_max for _,_,z in chamber.verts),path
            assert min(z for _,_,z in chamber_face.verts) < bell_end < max(z for _,_,z in chamber_face.verts),path
            assert any(x == y == 0 and z > bell_end for x,y,z in chamber_face.verts),path
        if path.stem in {"fairing"+code.lower() for code in FAIRINGS}:
            shell=next(n for n in nodes if n.transform.name=="h3Shell")
            exterior="fair-"+path.stem[-1]+"-standard_mesh"
            assert any(n.transform.name==exterior and getattr(n,"renderer",None)
                       for n in shell.children),path
    expected_models = set()
    for key, (model, _, _, torque, antenna) in PAYLOADS.items():
        cfg = parts["H3" + key]
        assert f"model = H3LaunchVehicle/Assets/{model}" in cfg
        assert "name = ModuleReactionWheel" in cfg and cfg.count(f"Torque = {torque}") == 3
        assert "antennaType = DIRECT" in cfg and f"antennaPower = {antenna}" in cfg
        assert all(f"rate = {rate}" in cfg for rate in (.034, .045, .13))
        expected_models.add(model)
    assert len(expected_models) == len(PAYLOADS)
    assert len(assets) == 27 + len(expected_models)
    structure=assets["propulsion"].obj
    jets=[node for node in walk(structure) if node.transform.name=="h3GasJet"]
    assert len(jets)==8 and all(abs(node.transform.localRotation[1])>.70 for node in jets)
    assert all(f"enable{axis} = false" in parts["H3propulsion"] for axis in "XYZ")
    assert PROPELLANTS["upperOpen"] == PROPELLANTS["upper"]
    assert abs(STOCK_MASS["upper"] - STOCK_MASS["upperOpen"] - STOCK_MASS["propulsion"] - .004*12.5) < 1e-8
    radius=max(hypot(x,y) for node in structure.children if hasattr(node,"shared_mesh")
                          for x,y,z in node.shared_mesh.verts)
    assert radius < R-.09
    assert PAD_OPEN > max(hypot(x,y)+.66 for group in MOUNTS.values() for x,y in group)
    assert PAD_OPEN > R+.075+.145+.77+.75
    assert PAD_TOWER_X-1.62 > (R+.075+.145+.77)*2**-.5+.75
    for n,b,f in CONFIGS:
        for payload in ("",demo_for(n,b,f)):
            for infrastructure in (False,True):
                _,_,ship=craft(n,b,f,payload,infrastructure=infrastructure)
                assert sum(p.key=="le9" for p in ship)==n
                assert sum(p.key=="srb3" for p in ship)==b
                assert sum(p.key=="launchClamp1" for p in ship)==(0 if infrastructure else 2)
                assert sum(p.key=="ml5" for p in ship)==int(infrastructure)
                assert sum(p.key=="fairing"+f.lower() for p in ship)==1
                assert ship[0].key=="avionicsRcs"
                staged={p.key:p.stage for p in ship if p.stage>=0}
                assert staged["interstageTall"] > staged["le5b3"] > staged["fairing"+f.lower()] > staged["payloadsep"]
                assert abs(next(p for p in ship if p.key=="le5b3").pos[1]-(17-.20-UPPER_H))<1e-8
                if infrastructure:
                    pad=next(p for p in ship if p.key=="ml5")
                    assert pad.parent.key=="mount"+str(n) and staged["le9"]==pad.stage+1
                    assert ("TwoBoosters" in pad.write()) == (b==2)
                    assert b==0 or staged["srb3"]==pad.stage
                    scenery=[p for p in ship if p.key in {"lightning","serviceYard","trench"}]
                    assert sorted(p.key for p in scenery)==["lightning","lightning","serviceYard","trench"]
                    assert all(p.parent is pad and p.stage == -1 for p in scenery)
                    assert {node for node, child, _, _ in pad.nodes if child in scenery}=={"light1","light2","yard","duct"}
                    envelope=[(0,0,max(R+.068,1.625))]
                    envelope.extend((p.pos[0],p.pos[2],.77) for p in ship if p.key=="srb3")
                    for ground_part in scenery:
                        for node in walk(assets[ground_part.key].obj):
                            if not getattr(node,"collider",None):
                                continue
                            xs=[x+ground_part.pos[0] for x,_,_ in node.collider.mesh.verts]
                            zs=[y+ground_part.pos[2] for _,y,_ in node.collider.mesh.verts]
                            for x,z,radius in envelope:
                                assert hypot(max(min(xs)-x,0,x-max(xs)),max(min(zs)-z,0,z-max(zs)))>radius, ground_part.key
                for child in ship[1:]:
                    assert child in child.parent.linked
                    assert child.key=="launchClamp1" or "H3"+child.key in parts
                    if child.uses_surface:
                        continue
                    for _, parent, local, _ in child.nodes:
                        if parent is not child.parent:
                            continue
                        _, _, target, _=next(ref for ref in parent.nodes if ref[1] is child)
                        if child.key=="srb3" or abs(child.angle)>1e-5:
                            continue
                        dist=sum((child.pos[i]+local[i]-parent.pos[i]-target[i])**2 for i in range(3))
                        assert dist<1e-8, (child.key, parent.key)
    paths=list(VAB.glob("*.craft"))
    subassemblies=list((ROOT/"Ships"/"Subassemblies").glob("*.craft"))
    assert len(paths)==28 and len(subassemblies)==4
    for path in paths+subassemblies:
        cfg=path.read_text(encoding="utf-8")
        ids=set(re.findall(r"^\tpart = (\w+_\d+)$",cfg,re.M))
        links=re.findall(r"^\t(?:sym|link) = (\w+_\d+)$",cfg,re.M)
        assert set(links)<=ids and all(i.split("_")[0] in parts or i.startswith("launchClamp1_") for i in ids), path
        payload = next((key for key in PAYLOADS if any(i.startswith(f"H3{key}_") for i in ids)), None)
        if payload:
            f = next(code for code in FAIRINGS if any(i.startswith(f"H3fairing{code.lower()}_") for i in ids))
            profile = fair_profile(*FAIRINGS[f])
            model = PAYLOADS[payload][0]
            asset = assets[model]
            vertices = [v for node in walk(asset.obj) if getattr(node, "renderer", None)
                        for v in node.shared_mesh.verts]
            bottom = min(z for _, _, z in vertices)
            for x, y, z in vertices:
                shell_z = z - bottom + FAIR_BASE + ADAPTER + PAF
                radius = np.interp(shell_z, [p[0] for p in profile], [p[1] for p in profile])
                assert 0 < shell_z < profile[-1][0] and hypot(x, y) + .038 < radius, (path, model, (x,y,z))
    loops=0
    for path in (MOD/"Sounds").glob("*.wav"):
        with wave.open(str(path),"rb") as audio:
            assert (audio.getnchannels(),audio.getsampwidth(),audio.getframerate())==(1,2,44100),path
            if path.stem.endswith("-running"):
                assert audio.getnframes()==8*44100,path
                loops+=1
                if path.stem=="le5b3-running":
                    pcm=np.frombuffer(audio.readframes(audio.getnframes()),dtype="<i2")/32768
                    assert abs(pcm[0]-pcm[-1]) < .06 and np.max(np.abs(pcm)) < .98,path
                    power=np.abs(np.fft.rfft(pcm*np.hanning(pcm.size)))**2
                    hz=np.fft.rfftfreq(pcm.size,1/audio.getframerate())
                    assert power[(hz>=20)&(hz<=180)].sum() > .5*power.sum(),path
    assert loops==3
    waterfall = MOD / "Waterfall"
    for engine, template_file, maximum_exit_radius in (("le9", "le9.cfg", .633),
                                                        ("le5b3", "le5b3-colors.cfg", 1.012)):
        patch = (waterfall / (engine + ".cfg")).read_text(encoding="utf-8")
        template = (waterfall / template_file).read_text(encoding="utf-8")
        assert patch.count("name = ModuleWaterfallFX") == 1
        assert patch.count("ENGINEONOFFCONTROLLER") == 1
        assert template.count("Waterfall/Additive (Dynamic)") == 1
        assert template.count("parentName = thrustTransform") == 1
        assert "name = h3ExhaustTail" not in template
        mesh_model = Mu()
        assert mesh_model.read(str(waterfall / "Models" / (engine + ".mu")))
        envelope, = mesh_model.obj.children
        assert envelope.transform.name == "ExhaustEnvelope"
        mesh = envelope.shared_mesh
        assert len(mesh.verts) == len(mesh.colors) <= 1000
        offset = .26 if engine == "le9" else .33
        axial_scale = 14.0 if engine == "le9" else 11.6
        # The part's existing thrustTransform is 4 cm inside the lip.
        near_exit = [(x, y) for x, y, z in mesh.verts if abs(-z * axial_scale - offset - .04) < .11]
        near_radius = max(hypot(x, y) for x, y in near_exit)
        assert maximum_exit_radius * .92 < near_radius <= maximum_exit_radius
    print(f"Validated {len(parts)} part definitions, {len(assets)} original meshes, {len(paths)} craft, "
          f"{len(subassemblies)} subassemblies and {loops} engine loops.")


if __name__=="__main__":
    main()
