#!/bin/bash
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
source "${OPENFOAM_BASHRC:-$ROOT/openfoam-unpack/OpenFOAM-v2406.app/Contents/Resources/etc/bashrc}"
CASE="$ROOT/tests/openfoam-cavity"
mkdir -p "$CASE"
cp -R "$FOAM_TUTORIALS/incompressible/icoFoam/cavity/cavity/." "$CASE/"
cd "$CASE"
blockMesh > blockMesh.log 2>&1
icoFoam > solve.log 2>&1
grep -E 'Time =|Courant Number|^End' solve.log | tail -8
foamToVTK -latestTime > vtk.log 2>&1
test -d VTK
printf 'OPENFOAM_VERIFIED\n'
