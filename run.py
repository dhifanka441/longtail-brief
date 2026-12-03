#!/usr/bin/env python3
"""Longtail Brief entry point.

    python3 run.py [--out DIR] [--no-cache]

Writes out/<YYYY-MM-DD>/index.html (today's issue) and rebuilds
out/index.html (the archive). See README.md.
"""
from longtail_brief.cli import main

if __name__ == "__main__":
    main()
