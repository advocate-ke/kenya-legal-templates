#!/usr/bin/env python3
"""Print the review checksum for a template, for use in reviewed_checksum.

The checksum covers the template body, its README, its example and the legal metadata
(statutes, summary, when_to_use, not_for, distribution and the section 34
fields), so any of those changing after sign-off breaks the lock.

Usage:
    python3 scripts/checksum.py templates/mutual-nda
"""

from __future__ import annotations

import sys
from pathlib import Path

from validate import read_template, review_digest


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python3 scripts/checksum.py templates/<slug>", file=sys.stderr)
        return 2
    folder = Path(sys.argv[1])
    if folder.name == "template.md":
        folder = folder.parent
    print(review_digest(*read_template(folder)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
