# Building and editing

Use Python 3.12 with Pillow and NumPy. The exporter is the pure Python reader and writer from [taniwha/io_object_mu](https://github.com/taniwha/io_object_mu) at commit `ff04234928b2e66f92d2d1325225e9a29f0b415c`. Clone it into a sibling directory or set `KSP_MU` to the directory containing its `mu.py`.

Run the following scripts from the extracted project directory.

```text
python Source/Scripts/assets.py
python Source/Scripts/sound.py
python Source/Scripts/build.py
python Source/Scripts/validate.py
```

The model generator emits meshes, convex collision geometry, UV coordinates, material bindings and engine transforms directly in KSP format. The game textures are compressed DDS. The editable PNG maps and Blender library can be used to adjust the art. Rendered shell assets contain one half-shell per fairing. Simple Adjustable Fairings replicates the second half about the vehicle axis.

`Source/Scripts/plumes.py` holds the LE-9 and LE-5B-3 exhaust profiles. The color of each ring sets its emitted light. The adjacent radius controls the base geometry, and the Waterfall density curve controls downstream expansion. `build.py` regenerates both effect meshes and their ModuleManager configs.

To regenerate the Blender library, use Blender's Python environment or Python 3.11 with `bpy==4.5.11`. Run the following after building the meshes and textures.

```text
python Source/Scripts/blender_source.py
```

The library is a separate editable scene and uses relative links to the PNG sources. For hand edits, export the edited model through a KSP-compatible exporter and retain the generated part origin, attachment positions, and names like `gimbalPivot`, `thrustTransform` and `h3Shell`. The deterministic procedural source is authoritative when regenerating all models.

The fairing livery module is included in GameData. Compile `Source/Plugin/H3FairingLivery.cs` as a .NET Framework 4.x library named `H3FairingLivery.dll` with C# 5 or later. Reference `Assembly-CSharp.dll`, `UnityEngine.dll`, `UnityEngine.CoreModule.dll` and `UnityEngine.UI.dll` from KSP 1.12.5's `KSP_x64_Data/Managed` directory. Put the output in `GameData/H3LaunchVehicle/Plugins`. The module reads the stock variant choice and applies the matching texture to the shell renderers created by Simple Adjustable Fairings.

The test driver in `Tests` is separate from the distributable GameData. See its source and test notes for isolation requirements.

The ML5 plugin uses `Source/Plugin/H3GroundEquipment.cs`. Compile it into `GameData/H3LaunchVehicle/Plugins/H3GroundEquipment.dll` with the same C# compiler as the livery module. Reference `Assembly-CSharp.dll`, `UnityEngine.dll`, `UnityEngine.CoreModule.dll`, `UnityEngine.UI.dll` and `UnityEngine.PhysicsModule.dll` from the installed KSP 1.12.5 game's `KSP_x64_Data/Managed` folder. `Source/Scripts/ground.py` generates the platform, tower, hoses and scenery. `assets.py` exports the full part library and `build.py` regenerates both the VAB craft and the subassemblies.
