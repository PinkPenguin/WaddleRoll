# WaddleRoll.spec
#
# Deliberately does NOT --add-data the whole modules/ folder -- that
# would copy each module's .py source as loose data files sitting
# alongside the PYZ-bundled version of the same code, which can
# confuse Python's frozen import resolution about which copy is
# authoritative. Only each module's config/ subfolder gets bundled as
# data.
#
# hiddenimports is built explicitly rather than via collect_submodules()
# -- that was tried first and, on the actual build, every single module
# still failed with "No module named 'modules.<name>.module'" (the
# package itself resolved fine, just not the individual .py files
# inside it) even with collect_submodules("modules") specified. Rather
# than keep debugging exactly why that recursive walk isn't finding
# them, this builds an explicit list instead -- no recursion, no
# ambiguity, just "include exactly these." The list itself is still
# generated dynamically, using the exact same pkgutil enumeration
# core/discovery.py already uses successfully in non-frozen mode (this
# .spec file runs as ordinary, non-frozen Python during the build
# itself), so a new module folder still doesn't need this file touched
# by hand.
#
# console=False -- windowed, no console window. Was True while
# debugging the discovery/import issue; that's resolved now.

import glob
import os
import pkgutil
import sys

sys.path.insert(0, SPECPATH)
import modules as modules_pkg

module_names = [name for _, name, is_pkg in pkgutil.iter_modules(modules_pkg.__path__) if is_pkg]
hidden_imports = [f"modules.{name}.module" for name in module_names]
print(f"[spec] discovered modules for hiddenimports: {module_names}")

# Listed file by file, not folder by folder, so that the developer's own
# roll data (which lives in the config folders) never ships in a release.
PERSONAL_FILES = {"last_roll.yaml", "roll_history.yaml"}

datas = [
    (os.path.join(folder, name), folder)
    for pattern in ["assets", "modules/*/config", "modules/*/assets"]
    for resource_dir in glob.glob(pattern)
    for folder, _, names in os.walk(resource_dir)
    for name in names
    if name not in PERSONAL_FILES
]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WaddleRoll",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlement_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="WaddleRoll",
)
