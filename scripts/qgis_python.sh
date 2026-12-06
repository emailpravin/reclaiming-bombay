#!/bin/sh
# Run a script with the Python bundled inside QGIS-LTR.app (Homebrew cask qgis@ltr).
Q=/Applications/QGIS-LTR.app/Contents
export PYTHONHOME=$Q/Resources/python3.11/..
export PYTHONPATH=$Q/Resources/python3.11:$Q/Resources/python3.11/site-packages:$Q/Resources/python3.11/lib-dynload
export QGIS_PREFIX_PATH=$Q/MacOS
export PROJ_DATA=$Q/Resources/qgis/proj
export GDAL_DATA=$Q/Resources/qgis/gdal
export QT_QPA_PLATFORM=${QT_QPA_PLATFORM:-offscreen}
exec $Q/MacOS/python3.12 "$@"
