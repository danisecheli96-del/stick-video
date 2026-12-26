"""Set up the current folder as a stick video project (once per folder).

    python <skill>/scripts/new_project.py

Copies the Remotion template here and makes stories/. Then run: npm install
"""
import os
import shutil

from common import PROJECT, SKILL, die

src = os.path.join(SKILL, "template")
if os.path.exists(os.path.join(PROJECT, "package.json")):
    die("this folder already has a package.json. Use an empty folder, or keep working in this one.")
for root, dirs, files in os.walk(src):
    rel = os.path.relpath(root, src)
    os.makedirs(os.path.join(PROJECT, rel), exist_ok=True)
    for f in files:
        shutil.copy2(os.path.join(root, f), os.path.join(PROJECT, rel, f))
os.makedirs(os.path.join(PROJECT, "stories"), exist_ok=True)
print(f"project ready in {PROJECT}. Next: npm install")
