"""Run inside Blender: lists the graphics cards Cycles can use."""
import bpy, sys
print('BLENDER', bpy.app.version_string, flush=True)
try: prefs = bpy.context.preferences.addons['cycles'].preferences
except KeyError:
    bpy.ops.preferences.addon_enable(module='cycles'); prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: prefs.compute_device_type = kind
    except TypeError: continue
    try: prefs.refresh_devices()
    except AttributeError: prefs.get_devices()
    for d in prefs.devices:
        if d.type == kind: print('GPU', kind, d.name, flush=True)
