"""
batch_export_mp3.py
-------------------
Batch exports a folder of Audacity .aup3 projects to MP3.

SETUP (do this once):
  1. In Audacity: Edit > Preferences > Modules
     Set mod-script-pipe to "Enabled", then restart Audacity.
  2. Edit INPUT_FOLDER and OUTPUT_FOLDER below.
  3. Make sure Audacity is open and showing an empty window before running.

USAGE:
  python batch_export_mp3.py
"""

import os
import sys
import time

# ── CONFIGURE THESE ───────────────────────────────────────────────────────────
INPUT_FOLDER  = "/home/mmccrum/Documents/MechEng Y3 Docs/Project/Recordings"   # folder containing your .aup3 files
OUTPUT_FOLDER = "/home/mmccrum/Documents/MechEng Y3 Docs/Project/Recordings"       # where MP3s will be saved

# Tweak these if Audacity still crashes (larger = slower but safer)
LOAD_WAIT    = 3.0   # seconds to wait after opening a project
EXPORT_WAIT  = 2.0   # seconds to wait after exporting
CLOSE_WAIT   = 1.5   # seconds to wait after closing
# ──────────────────────────────────────────────────────────────────────────────


# --- Pipe setup (cross-platform) ---------------------------------------------

if sys.platform == "win32":
    TONAME   = r"\\.\pipe\ToSrvPipe"
    FROMNAME = r"\\.\pipe\FromSrvPipe"
    EOL      = "\r\n\0"
else:
    uid      = str(os.getuid())
    TONAME   = f"/tmp/audacity_script_pipe.to.{uid}"
    FROMNAME = f"/tmp/audacity_script_pipe.from.{uid}"
    EOL      = "\n"


def open_pipes():
    if not os.path.exists(TONAME):
        print(f"ERROR: Pipe not found: {TONAME}")
        print("Make sure Audacity is open with mod-script-pipe enabled.")
        sys.exit(1)
    if not os.path.exists(FROMNAME):
        print(f"ERROR: Pipe not found: {FROMNAME}")
        print("Make sure Audacity is open with mod-script-pipe enabled.")
        sys.exit(1)

    to_pipe   = open(TONAME,   "w")
    from_pipe = open(FROMNAME, "rt")
    print("✓ Connected to Audacity.\n")
    return to_pipe, from_pipe


def send_command(to_pipe, command):
    to_pipe.write(command + EOL)
    to_pipe.flush()


def get_response(from_pipe):
    result, line = "", ""
    while True:
        result += line
        line = from_pipe.readline()
        if line == "\n" and result:
            break
    return result.strip()


def do_command(to_pipe, from_pipe, command, wait=0):
    send_command(to_pipe, command)
    response = get_response(from_pipe)
    if wait:
        time.sleep(wait)
    if "BatchCommand finished: Failed" in response:
        print(f"  ⚠  Command failed: {command}")
        print(f"     Response: {response}")
    return response


# --- Main batch logic ---------------------------------------------------------

def batch_export():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    aup3_files = sorted([
        f for f in os.listdir(INPUT_FOLDER)
        if f.lower().endswith(".aup3")
    ])

    if not aup3_files:
        print(f"No .aup3 files found in: {INPUT_FOLDER}")
        return

    print(f"Found {len(aup3_files)} .aup3 file(s) to export.\n")

    to_pipe, from_pipe = open_pipes()

    failed = []

    for i, filename in enumerate(aup3_files, 1):
        stem     = os.path.splitext(filename)[0]
        in_path  = os.path.join(INPUT_FOLDER,  filename).replace("\\", "/")
        out_path = os.path.join(OUTPUT_FOLDER, stem + ".mp3").replace("\\", "/")

        print(f"[{i}/{len(aup3_files)}] {filename}")

        # Open project — wait for it to fully load before sending more commands
        resp = do_command(to_pipe, from_pipe,
                          f'OpenProject2: Filename="{in_path}"',
                          wait=LOAD_WAIT)

        if "Failed" in resp:
            print(f"  ✗ Could not open — skipping.\n")
            failed.append(filename)
            continue

        # Select everything
        do_command(to_pipe, from_pipe, "SelectAll")

        # Export as MP3 (format inferred from .mp3 extension)
        do_command(to_pipe, from_pipe,
                   f'Export2: Filename="{out_path}" NumChannels=2',
                   wait=EXPORT_WAIT)

        # Close without saving
        do_command(to_pipe, from_pipe, "Close:", wait=CLOSE_WAIT)

        print(f"  ✓  → {out_path}\n")

    to_pipe.close()
    from_pipe.close()

    print("─" * 50)
    print(f"Done. {len(aup3_files) - len(failed)}/{len(aup3_files)} exported.")
    if failed:
        print(f"\nFailed ({len(failed)}):")
        for f in failed:
            print(f"  • {f}")


if __name__ == "__main__":
    batch_export()