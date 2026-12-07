"""Generate the two H3 Waterfall envelopes without touching part assets."""

from assets import Mu, MuMaterial, MuRenderer, skin, transform


# Distance is normalized along the exhaust axis. Radii are in game metres.
# Each ring carries linear-light emission, independent of the radius curve.
CORE_PROFILE = (
    (0.000, 0.000, (.05, .06, .08)),
    (0.004, 0.365, (.44, .31, .45)),
    (0.009, 0.525, (.77, .52, .66)),
    (0.017, 0.592, (.87, .62, .76)),
    (0.033, 0.620, (.82, .60, .75)),
    (0.051, 0.601, (.48, .40, .65)),
    (0.075, 0.579, (.38, .32, .75)),
    (0.104, 0.534, (.59, .54, .99)),
    (0.126, 0.501, (.37, .33, .76)),
    (0.174, 0.564, (.33, .25, .61)),
    (0.209, 0.551, (.41, .29, .72)),
    (0.251, 0.516, (.54, .39, .92)),
    (0.301, 0.555, (.42, .25, .63)),
    (0.349, 0.590, (.45, .22, .47)),
    (0.420, 0.609, (.53, .20, .34)),
    (0.495, 0.635, (.55, .19, .25)),
    (0.590, 0.659, (.43, .134, .16)),
    (0.725, 0.684, (.26, .080, .099)),
    (0.860, 0.712, (.110, .037, .048)),
    (1.000, 0.635, (.00, .00, .00)),
)

UPPER_PROFILE = (
    (0.000, 0.00, (.035, .045, .06)),
    (0.003, 0.32, (.26, .31, .48)),
    (0.008, 0.66, (.45, .55, .85)),
    (0.014, 0.87, (.57, .69, 1.00)),
    (0.027, 0.98, (.55, .68, 1.00)),
    (0.045, 1.00, (.48, .62, .97)),
    (0.066, 1.00, (.39, .54, .90)),
    (0.105, 1.02, (.29, .45, .81)),
    (0.165, 1.08, (.235, .37, .68)),
    (0.240, 1.14, (.17, .29, .55)),
    (0.330, 1.20, (.12, .21, .42)),
    (0.460, 1.27, (.075, .14, .29)),
    (0.610, 1.31, (.043, .085, .18)),
    (0.790, 1.34, (.017, .037, .08)),
    (1.000, 1.35, (.00, .00, .00)),
)


def write_mesh(path, profile):
    # Waterfall's Dynamic shader uses -Y in Unity for the axial UV coordinate.
    # The .mu writer swaps the modelling Z axis onto Unity Y.
    segments = 48
    rings = [(end, radius) for end, radius, _ in reversed(profile)]
    mesh = skin([(-distance, radius) for distance, radius in rings], segments)
    mesh.colors = [(*rgb, 1.0) for _, _, rgb in reversed(profile)
                   for _ in range(segments + 1)]
    model = Mu()
    model.name = path.stem
    model.obj = transform(path.stem)
    envelope = transform("ExhaustEnvelope")
    envelope.shared_mesh = mesh
    envelope.renderer = MuRenderer()
    envelope.renderer.materials = [0]
    envelope.renderer.castShadows = 0
    envelope.renderer.receiveShadows = 0
    model.obj.children.append(envelope)
    material = MuMaterial()
    material.name = "Exhaust"
    material.shaderName = "KSP/Unlit"
    model.materials = [material]
    model.textures = []
    model.write(str(path))


def make_plumes(mod_dir, block, lines, line, mod):
    waterfall = mod_dir / "Waterfall"
    models = waterfall / "Models"
    models.mkdir(parents=True, exist_ok=True)

    def curve(name, controller, field, keys, mode="REPLACE"):
        return block("FLOATMODIFIER", lines(name=name, controllerName=controller,
                     transformName="ExhaustEnvelope", combinationType=mode, floatName=field),
                     block("floatCurve", [f"key = {x} {y} 0 0" for x, y in keys]))

    for engine, profile in (("le9", CORE_PROFILE), ("le5b3", UPPER_PROFILE)):
        core = engine == "le9"
        template = "h3-" + engine + "-exhaust"
        if core:
            # Keep the lip and the first few centimetres fixed as the wake gets longer.
            join = .051
            profile = [(t * (10 / 14) if t <= join else join * (10 / 14) +
                        (t - join) * (1 - join * (10 / 14)) / (1 - join), r, rgb)
                       for t, r, rgb in profile]
        write_mesh(models / (engine + ".mu"), profile)
        material = block("MATERIAL", lines(transform="ExhaustEnvelope",
                         shader="Waterfall/Additive (Dynamic)", randomizeSeed="True"),
                         block("TEXTURE", lines(textureSlotName="_MainTex", texturePath="Waterfall/FX/fx-noise-1",
                               textureScale=(1, 1), textureOffset=(0, 0))),
                         [block("COLOR", lines(colorName=c, colorValue=(1, 1, 1, 1)))
                          for c in ("_StartTint", "_EndTint")],
                         [block("FLOAT", lines(floatName=key, value=value)) for key, value in {
                             "_FadeIn": .00857143 if core else .012, "_FadeOut": .57 if core else .66, "_Falloff": .45,
                             "_Fresnel": 2.0 if core else 1.65, "_TintFalloff": 1,
                             "_Noise": .42 if core else .27, "_SpeedY": 19,
                             "_TileY": 1.26, "_Brightness": 0, "_ExpandLinear": 0,
                         }.items()])
        model = block("MODEL", lines(path=f"H3LaunchVehicle/Waterfall/Models/{engine}",
                      positionOffset=(0, 0, -.26 if core else -.33), rotationOffset=(-90, 0, 0),
                      scaleOffset=(1, 14.0 if core else 11.6, 1)), material)
        effect = block("EFFECT", lines(name="exhaust", parentName="thrustTransform"), model,
                       curve("throttleEmission", "throttle", "_Brightness",
                             ((0, 0), (.1, .05), (.35, .17 if core else .12), (1, .46 if core else .39))),
                       curve("engineLit", "engineActivity", "_Brightness", ((0, 0), (1, 1)), "MULTIPLY"),
                       curve("densityExpansion", "atmosphereDepth", "_ExpandSquare",
                             ((0, 2.2 if core else 2.65), (.045, 1.42 if core else 1.77),
                              (.19, .74 if core else 1.03), (.48, .25 if core else .58),
                              (1.32, .07 if core else .29))),
                       curve("densityDiffuse", "atmosphereDepth", "_Fresnel",
                             ((0, 2.8), (.2, 1.92), (1.32, 1.25))),
                       curve("densityFalloff", "atmosphereDepth", "_Falloff",
                             ((0, .15), (.19, .39), (1.32, .68 if core else .51))))
        definition = block("EFFECTTEMPLATE", line("templateName", template), effect)

        controls = [block("CONTROLLER", lines(name="throttle", linkedTo="throttle", engineID=engine,
                                             responseRateUp=2.2, responseRateDown=3.8)),
                    block("ENGINEONOFFCONTROLLER", lines(name="engineActivity", engineID=engine,
                                                         responseRateUp=7, responseRateDown=12)),
                    block("CONTROLLER", lines(name="atmosphereDepth", linkedTo="atmosphere_density")),
                    block("TEMPLATE", lines(templateName=template, position=(0, 0, 0),
                                           rotation=(0, 0, 0), scale=(1, 1, 1)))]
        particles = ["!MODEL_MULTI_PARTICLE,* {}", "!MODEL_MULTI_SHURIKEN_PERSIST,* {}"]
        effect_patch = [block("@h3Running", particles)]
        engine_patch = []
        if core:
            effect_patch.append("!h3VectorShock {}")
            engine_patch.append(block("@MODULE[ModuleEnginesFX]:HAS[#engineID[le9]]", "!powerEffectName = DELETE"))
        part = block(f"@PART[H3{engine}]:NEEDS[Waterfall]:FOR[H3LaunchVehicle]",
                     block("@EFFECTS", effect_patch), engine_patch,
                     "!MODULE[ModuleWaterfallFX]:HAS[#engineID[" + engine + "]],* {}",
                     mod("ModuleWaterfallFX", controls, moduleID="H3" + engine, engineID=engine))
        if core:
            (waterfall / "le9.cfg").write_text(definition + "\n\n" + part + "\n", encoding="utf-8")
        else:
            (waterfall / "le5b3-colors.cfg").write_text(definition + "\n", encoding="utf-8")
            (waterfall / "le5b3.cfg").write_text(part + "\n", encoding="utf-8")
