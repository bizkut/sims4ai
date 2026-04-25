"""
build.py — Package the mod into a .ts4script file for The Sims 4.

Run this with regular Python (NOT inside the game):
    python build.py

It creates: SimAI.ts4script
Drop that file into your Sims 4 Mods folder.
"""

import zipfile
import os

MOD_NAME = "SimAI"
SOURCE_DIR = "ai_sim_mod"
OUTPUT_FILE = f"{MOD_NAME}.ts4script"

def build():
    # Remove old build
    if os.path.exists(OUTPUT_FILE):
        os.remove(OUTPUT_FILE)
        print(f"Removed old {OUTPUT_FILE}")

    # Create the .ts4script (it's just a .zip)
    file_count = 0
    with zipfile.ZipFile(OUTPUT_FILE, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(SOURCE_DIR):
            for filename in files:
                if filename.endswith('.py'):
                    filepath = os.path.join(root, filename)
                    # Archive path keeps the package structure
                    arcname = os.path.relpath(filepath, '.')
                    zf.write(filepath, arcname)
                    file_count += 1
                    print(f"  Added: {arcname}")

    print(f"\n✅ Built {OUTPUT_FILE} ({file_count} files)")
    print(f"\nNext steps:")
    print(f"  1. Open ai_sim_mod/config.py and paste your Claude API key")
    print(f"  2. Run this script again after editing the key")
    print(f"  3. Copy {OUTPUT_FILE} to your Sims 4 Mods folder:")
    print(f"     Windows: Documents\\Electronic Arts\\The Sims 4\\Mods\\")
    print(f"     Mac:     ~/Documents/Electronic Arts/The Sims 4/Mods/")
    print(f"  4. Enable script mods in Game Options > Other > Script Mods")
    print(f"  5. Restart The Sims 4")
    print(f"  6. In-game: Ctrl+Shift+C → type: ai.hey")

if __name__ == "__main__":
    build()
