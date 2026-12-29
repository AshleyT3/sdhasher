#!/usr/bin/env python3
# set-tutorial-07-file-times.py - give the tutorial 07 files fixed modified times
# Copyright (c) 2026 Ashley R. Thomas. Licensed under the MIT License.
#
# sdhasher records each file's modified time. A git clone or a copy gives
# files new times, so your results would differ from the video's. Run this
# first, and `sdhasher.py create` then gives exactly the values in the video:
#
#   cd video-tutorial-examples\07-sdhasher-hashset
#   py ..\..\set-tutorial-07-file-times.py
#   py ..\..\sdhasher.py create .\my-files\ -o .\hashset --seed 0
#
# The top hash should be d725d9fbf180dc24fa59fb55bd5410eedc2c52851e1d074f40ac723c636ff28e
#
# It changes only the three files below, in the tutorial 07 folder next to
# this script, wherever you run it from.
#
# Times are set in UTC, the same time zone sdhasher records. (Your file
# browser shows them in your local time.) Never use --seed 0 for real files:
# leave --seed out and sdhasher picks a random one.

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

DOCS = Path(__file__).resolve().parent / "video-tutorial-examples" / "07-sdhasher-hashset" / "my-files" / "docs"

# file name -> modified time (UTC)
TIMES = {
    "file1.txt": datetime(2021, 1, 1, 12, 1, 1, tzinfo=timezone.utc),
    "file2.txt": datetime(2022, 2, 2, 12, 2, 2, tzinfo=timezone.utc),
    "file3.txt": datetime(2023, 3, 3, 12, 3, 3, tzinfo=timezone.utc),
}


def main():
    missing = [name for name in TIMES if not (DOCS / name).is_file()]
    if missing:
        sys.exit(f"Not found in {DOCS}: {', '.join(missing)}")

    for name, when in TIMES.items():
        path = DOCS / name
        t = when.timestamp()
        os.utime(path, (t, t))
        print(f"{when:%Y%m%d-%H%M%S} UTC  {path}")


if __name__ == "__main__":
    main()
