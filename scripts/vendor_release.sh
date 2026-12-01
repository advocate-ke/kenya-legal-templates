#!/usr/bin/env bash
# Copy a tagged release into the advocates.ke app repo, verified file by file.
#
# Usage:
#   scripts/vendor_release.sh v0.1.0 ../corecounsel-clone
#   scripts/vendor_release.sh local  ../corecounsel-clone   # unreleased ./dist, development only
#
# The app serves only what is committed in its own repo, so deploys never depend on
# GitHub. The checksums that matter are the ones this script writes into the app repo.
set -euo pipefail

tag="${1:-}"
app="${2:-}"
repo="${KLT_REPO:-advocate-ke/kenya-legal-templates}"

if [[ -z "$tag" || -z "$app" ]]; then
  echo "usage: scripts/vendor_release.sh <tag|local> <path-to-app-repo>" >&2
  exit 2
fi
if [[ ! -f "$app/artisan" ]]; then
  echo "error: $app is not the Laravel app repo (no artisan file)" >&2
  exit 2
fi

root="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$tag" == "local" ]]; then
  source_commit="$(git -C "$root" rev-parse HEAD 2>/dev/null || true)"
else
  source_commit="$(git -C "$root" rev-parse "${tag}^{commit}" 2>/dev/null || true)"
fi
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

if [[ "$tag" == "local" ]]; then
  [[ -f "$root/dist/index.json" ]] || { echo "error: run scripts/build_docx.py first" >&2; exit 2; }
  cp "$root"/dist/* "$work"/
else
  gh release download "$tag" --repo "$repo" --dir "$work"
fi

dest="$app/resources/legal-templates"

python3 - "$work" "$dest" "$tag" "$repo" "$source_commit" <<'PY'
import hashlib, json, shutil, sys
from datetime import datetime, timezone
from pathlib import Path

work, dest, tag, repo = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
source_commit = sys.argv[5] if len(sys.argv) > 5 else ""
index = json.loads((work / "index.json").read_text(encoding="utf-8"))

files = {}
for entry in index["templates"]:
    for name, expected in entry["sha256"].items():
        actual = hashlib.sha256((work / name).read_bytes()).hexdigest()
        if actual != expected:
            sys.exit(f"error: {name} does not match index.json ({actual} != {expected})")
        files[name] = actual
files["index.json"] = hashlib.sha256((work / "index.json").read_bytes()).hexdigest()

if dest.exists():
    shutil.rmtree(dest)
dest.mkdir(parents=True)
for name in files:
    shutil.copyfile(work / name, dest / name)

release = {
    "tag": tag,
    "repository": repo,
    "source_commit": source_commit or None,
    "unreleased": tag == "local",
    "vendored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "files": dict(sorted(files.items())),
}
(dest / "release.json").write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
print(f"vendored {len(index['templates'])} template(s) from {tag} into {dest}")
PY
