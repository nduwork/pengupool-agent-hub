"""Let Cycles use the GPU. Blender keeps that choice in its preferences, not in the file, so each render asks again.

Usage: <blender> -b scene.blend -P use_gpu.py <render arguments>. It changes nothing in a scene for another engine."""
import bpy


def use():
    scene = bpy.context.scene
    if scene.render.engine != "CYCLES":
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # not on this system
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return
    print("gpu: none found, so the processor renders: that is many times slower")


if __name__ == "__main__":
    use()
