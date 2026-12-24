#!/bin/bash
# Run Blender on macOS with no network, and writes only in the work folder and in Blender's own cache folder.
# Reading is not limited: a scene can read every file that you can read, but cannot send it anywhere.
# Usage: blender_sandbox.sh <work folder> <Blender arguments...>
#        blender_sandbox.sh <work folder> --probe     prove the limits hold, and that the GPU works
# The work folder must exist and lie in a temp folder. Set BLENDER when Blender is not in /Applications.
# Only for scripts the agent wrote, and only where the owner has approved direct runs.
set -euo pipefail
die() { echo "blender_sandbox: $*" >&2; exit 2; }
[ $# -ge 2 ] || die "usage: blender_sandbox.sh <work folder> <Blender arguments...> | --probe"
[ -x /usr/bin/sandbox-exec ] || die "sandbox-exec not found: use a VM or container"
here=$(cd "$(dirname "$0")" && pwd -P)
blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
[ -x "$blender" ] || die "no Blender at $blender; set BLENDER"
blender=$(cd "$(dirname "$blender")" && pwd -P)/$(basename "$blender")
work=$(cd "$1" 2>/dev/null && pwd -P) || die "no folder $1"
shift
temp=$(cd "$(getconf DARWIN_USER_TEMP_DIR)" && pwd -P)
caches=$(cd "$(getconf DARWIN_USER_CACHE_DIR)" && pwd -P)
cache=$caches/org.blenderfoundation.blender
case "$work" in
  /private/tmp/?* | "$temp"/?*) ;;
  *) die "$work is not inside a temp folder" ;;
esac
export BLENDER_USER_RESOURCES="$work/.blender-user" TMPDIR="$work/.tmp" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$BLENDER_USER_RESOURCES" "$TMPDIR" "$cache"
run() { /usr/bin/sandbox-exec -D BLENDER="$blender" -D WORK="$work" -D CACHE="$cache" -f "$here/blender.sb" "$blender" "$@"; }
if [ "$1" = --probe ]; then
  run -b --factory-startup --python-exit-code 3 -P "$here/probe.py" -- "$work" "$temp" "$caches"
else
  run "$@"
fi
