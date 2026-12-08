#!/bin/sh
# Local FreeCAD CLI adapter; no installation or global permission changes.
set -eu
exec flatpak run --command=/app/freecad/bin/FreeCADCmd org.freecad.FreeCAD "$@"
