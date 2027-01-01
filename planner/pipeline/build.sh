#!/bin/bash
# Rebuilds unit 242's model and light: bash pipeline/build.sh (Blender 5.3, python3 with numpy, opencv and OpenEXR; a GPU saves hours)
set -e
cd "$(dirname "$0")/.."
blender -b --python pipeline/units/u242.py -- pipeline/out bake
python3 scripts/tv_route.py pipeline/out 2.5
python3 scripts/pack_lightmaps.py pipeline/out public/model
blender -b --python pipeline/units/u242_outside.py -- public/model/outside.jpg
