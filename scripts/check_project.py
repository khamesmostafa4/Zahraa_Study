#!/usr/bin/env python3
"""Lightweight, platform-independent checks for the Android/WebView source."""
from html.parser import HTMLParser
from pathlib import Path
import re
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "app/src/main"
ASSETS = MAIN / "assets"
GRADLE = ROOT / "app/build.gradle"
ANDROID = "{http://schemas.android.com/apk/res/android}"


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.scripts = []
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and "src" not in dict(attrs):
            self.active = True
            self.buffer = []

    def handle_data(self, data):
        if self.active:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.active:
            self.scripts.append("".join(self.buffer))
            self.active = False


def main():
    manifest = ET.parse(MAIN / "AndroidManifest.xml").getroot()
    java = MAIN / "java/com/study/corner"
    components = manifest.findall(".//activity") + manifest.findall(".//receiver")
    for component in components:
        name = component.attrib[ANDROID + "name"]
        if name.startswith("."):
            assert (java / (name[1:] + ".java")).is_file(), f"Missing component: {name}"
    xml_files = list((MAIN / "res").rglob("*.xml"))
    for path in xml_files:
        ET.parse(path)
    html = (ASSETS / "index.html").read_text(encoding="utf-8")
    version = re.search(r"versionName\s+['\"]([^'\"]+)['\"]", GRADLE.read_text()).group(1)
    ui_version = re.search(r"APP_VERSION\s*=\s*['\"]([^'\"]+)['\"]", html).group(1)
    assert version == ui_version, f"Version mismatch: Android {version}, UI {ui_version}"
    parser = Scripts()
    parser.feed(html)
    assert parser.scripts, "No inline JavaScript found"
    with tempfile.TemporaryDirectory() as folder:
        for n, script in enumerate(parser.scripts):
            path = Path(folder) / f"script-{n}.js"
            path.write_text(script, encoding="utf-8")
            subprocess.run(["node", "--check", str(path)], check=True)
    subprocess.run(["node", str(ROOT / "scripts/test_stability.js")], check=True)
    browsers = [shutil.which(name) for name in ("google-chrome", "chromium", "chromium-browser")]
    browser = next((b for b in browsers if b and subprocess.run([b, "--version"],
                         capture_output=True).returncode == 0), None)
    if browser:
        subprocess.run(["node", str(ROOT / "scripts/test_layout.js"), browser], check=True, timeout=100)
    elif os.getenv("GITHUB_ACTIONS") == "true":
        raise RuntimeError("Chrome is required for the CI layout regression test")
    else:
        print("SKIP: no local Chrome executable; browser layout checks run in CI.")
    print(f"OK: {len(components)} Android components, {len(xml_files)} resource XML files, "
          f"{len(parser.scripts)} JavaScript blocks; version {version} matches.")


if __name__ == "__main__":
    main()
