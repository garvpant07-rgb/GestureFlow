"""Generate THIRD_PARTY_NOTICES.txt with full licensing & corresponding-source notices."""
from __future__ import annotations

import importlib.metadata as meta
from pathlib import Path

BUILD_ONLY = {
    "pip",
    "pyinstaller",
    "pyinstaller-hooks-contrib",
    "altgraph",
    "pefile",
    "pywin32-ctypes",
    "setuptools",
    "packaging",
}

HEADER = """GestureFlow v1.0.0 — License & Third-Party Notices
==================================================

Project License
---------------
GestureFlow is free, open-source software licensed under the GNU General Public
License v3.0 or later (GPL-3.0-or-later).
Copyright (C) 2026 Garv Pant.

Full project license text is provided in LICENSE and licenses/GPL-3.0.txt.

Corresponding Source & Written Offer
------------------------------------
GestureFlow source code (including the exact v1.0.0 tag, build scripts, and
PySide6 UI):
  https://github.com/garvpant07-rgb/GestureFlow/tree/v1.0.0

In accordance with GPL-3.0 Section 6 and LGPL-3.0 Section 4, corresponding source
code for GestureFlow and its copyleft dependencies is publicly available at the
official upstream repositories listed below. In addition, the author offers to
provide a machine-readable copy of the corresponding source code for at least
three (3) years from distribution via GitHub Issues:
  https://github.com/garvpant07-rgb/GestureFlow/issues

Dynamic Library Replacement (PyInstaller --onedir)
--------------------------------------------------
GestureFlow is packaged in PyInstaller --onedir mode so that dynamically linked
libraries (including Qt6 / PySide6 / shiboken6 DLLs and Python extension modules)
remain separate, replaceable files inside the `_internal` directory. Unused
Qt Virtual Keyboard components are excluded from the distribution.

Key Third-Party & Model Redistribution Terms
--------------------------------------------
1. Qt / PySide6 / shiboken6 (6.12.1) — LGPL-3.0-only (or GPL-2.0 / GPL-3.0)
   Copyright (C) The Qt Company Ltd and contributors.
   Full texts: licenses/LGPL-3.0.txt and licenses/GPL-3.0.txt
   Upstream source:
     - PySide6 / shiboken6: https://download.qt.io/official_releases/QtForPython/pyside6/
     - Qt 6:                https://download.qt.io/official_releases/qt/
     - Source mirrors:      https://code.qt.io/cgit/pyside/pyside-setup.git
   Note: PySide6_Pdf and PySide6_WebEngine are excluded from the GestureFlow
   desktop bundle. Qt Virtual Keyboard DLLs and plugins are removed during build.

2. Google MediaPipe (1.4.0) & Hand Landmarker Model (hand_landmarker.task)
   License: Apache License 2.0 (full text: licenses/Apache-2.0.txt)
   Model:   hand_landmarker.task (float16, v1), redistributed unmodified for
            strictly local, on-device inference.
   Model URL:
     https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
   Source:
     https://github.com/google-ai-edge/mediapipe
   Trademark notice: "MediaPipe" and "Google" are trademarks of Google LLC;
   their mention does not imply endorsement of GestureFlow.

3. OpenCV (opencv-contrib-python 5.1.0.95) & Bundled FFmpeg
   - OpenCV library:     Apache License 2.0 (licenses/Apache-2.0.txt)
   - Python wheel build: MIT License (Copyright Olli-Pekka Heinisuo)
   - Bundled FFmpeg:     LGPL-2.1-or-later (full text: licenses/LGPL-2.1.txt)
   - Full bundled codec & third-party notices:
       licenses/OpenCV-LICENSE-3RD-PARTY.txt
       _internal/cv2/LICENSE-3RD-PARTY.txt
   Source:
     - https://github.com/opencv/opencv
     - https://github.com/opencv/opencv-python
     - https://ffmpeg.org/download.html

4. MouseInfo (0.1.3) — GPL-3.0-or-later
   Transitive dependency of PyAutoGUI. Full text: licenses/GPL-3.0.txt
   Source: https://github.com/asweigart/mouseinfo

5. PyMsgBox (2.0.1)
   Note: PyPI package metadata declares GPLv3+, while the upstream GitHub
   repository (https://github.com/asweigart/PyMsgBox) specifies BSD-3-Clause.
   Because GestureFlow itself is licensed GPL-3.0-or-later, redistribution is
   compliant under either interpretation.

6. certifi (2026.11.20) — MPL-2.0
   Unmodified Mozilla CA root bundle. Full text: licenses/MPL-2.0.txt
   Source: https://github.com/certifi/python-certifi

7. PyInstaller (6.22.3) — GPL-2.0-or-later WITH Bootloader Exception
   Build tool whose bootloader is embedded in GestureFlow.exe. The Bootloader
   Exception permits distributing combined executables without restriction.
   Full text: licenses/PyInstaller-COPYING.txt

8. Inno Setup (6.7.3) — Inno Setup License
   Copyright (C) 1997-2026 Jordan Russell. Portions Copyright (C) 2000-2026
   Martijn Laan. All rights reserved. https://jrsoftware.org/
   Full text: licenses/Inno-Setup-LICENSE.txt
   Note: Inno Setup permits use for any purpose (free, open-source, or
   commercial) provided original copyright/website notices remain intact.

All Installed Python Packages in Release Build Environment
----------------------------------------------------------
"""


def _detect_license(dist: meta.Distribution) -> str:
    md = dist.metadata
    expr = md.get("License-Expression")
    if expr and expr.strip():
        return expr.strip()
    lic = md.get("License")
    if lic and lic.strip() and len(lic.strip()) <= 80 and "\n" not in lic.strip():
        return lic.strip()
    classifiers = md.get_all("Classifier") or []
    lic_cls = [c.split("::")[-1].strip() for c in classifiers if c.startswith("License ::")]
    if lic_cls:
        return "; ".join(lic_cls)
    return "See upstream repository / bundled license file"


def _detect_url(dist: meta.Distribution) -> str:
    md = dist.metadata
    hp = md.get("Home-page")
    if hp and hp.strip() and hp.strip().upper() != "UNKNOWN":
        return hp.strip()
    for entry in md.get_all("Project-URL") or []:
        if "," in entry:
            _, url = entry.split(",", 1)
            url = url.strip()
            if url:
                return url
    return ""


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out_path = root / "THIRD_PARTY_NOTICES.txt"

    dists = sorted(meta.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower())
    lines = [HEADER.rstrip(), ""]

    for dist in dists:
        name = (dist.metadata.get("Name") or "").strip()
        if not name or name.lower() in BUILD_ONLY:
            continue
        version = (dist.metadata.get("Version") or "").strip()
        lic = _detect_license(dist)
        url = _detect_url(dist)
        note = ""
        if name.lower() in ("pyside6_webengine", "pyside6_pdf"):
            note = " [excluded from GestureFlow desktop bundle]"
        lines.append(f"* {name} {version}{note}")
        lines.append(f"  License: {lic}")
        if url:
            lines.append(f"  Source:  {url}")
        lines.append("")

    out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
