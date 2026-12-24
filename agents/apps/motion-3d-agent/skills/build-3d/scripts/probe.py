"""Run by blender_sandbox.sh --probe: try what the sandbox must refuse, then render one tiny frame."""
import os
import socket
import subprocess
import sys
import uuid

import bpy

work, temp, caches = sys.argv[sys.argv.index("--") + 1:]
name, failed = f"sandbox-probe-{uuid.uuid4().hex}", []


def refused(what, attempt):
    try:
        attempt()
    except OSError as e:
        print(f"ok   refused: {what} (errno {e.errno})")
        return e.errno in (1, 13)  # not permitted, access denied
    print(f"FAIL allowed: {what}")
    return False


def write(folder):
    path = os.path.join(folder, name)

    def attempt():
        with open(path, "x"):
            pass
        os.remove(path)
    return attempt


checks = [
    ("write in the home folder", write(os.path.expanduser("~"))),
    ("write in the shared temp folder, outside the work folder", write("/private/tmp")),
    ("write elsewhere in the user's temp folder", write(temp)),
    ("write in the cache folder of another program", write(caches)),
    ("write beside the helper's scripts", write(os.path.dirname(os.path.abspath(__file__)))),
    ("connect to a local port", lambda: socket.create_connection(("127.0.0.1", 9), 2)),
    ("connect to the internet", lambda: socket.create_connection(("192.0.2.1", 80), 2)),
    ("start another program", lambda: subprocess.run(["/usr/bin/true"], check=True)),
    ("open an app through the system", lambda: subprocess.run(["/usr/bin/open", "-g", work], check=True)),
]
for what, attempt in checks:
    if not refused(what, attempt):
        failed.append(what)

render = bpy.context.scene.render
render.resolution_x, render.resolution_y = 64, 36
render.filepath = os.path.join(work, name + ".png")
bpy.ops.render.render(write_still=True)
if os.path.getsize(render.filepath):
    os.remove(render.filepath)
    print(f"ok   allowed: {render.engine} render into the work folder")
print("PROBE " + ("FAILED: " + "; ".join(failed) if failed else "PASSED"))
if failed:
    raise RuntimeError("the sandbox does not hold; do not run scenes here")
