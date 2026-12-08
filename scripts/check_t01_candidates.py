"""Check candidate files without using manifest issue annotations."""

import argparse
from pathlib import Path

from PIL import Image

from t01 import ASSETS, SPEC, load_manifest, write_json


def inspect_image(path):
    with Image.open(path) as image:
        image.load()
        size, mode, file_format = image.size, image.mode, image.format
    reasons = []
    if file_format != "PNG":
        reasons.append("format_mismatch")
    if size != (1024, 1024):
        reasons.append("size_mismatch")
    if mode not in ("RGB", "RGBA"):
        reasons.append("color_mode_mismatch")
    return {"spec_pass": not reasons, "reasons": reasons,
            "format": file_format, "size": list(size), "color_mode": mode}


def check_candidates(root):
    manifest = load_manifest(root)
    results = []
    errors = 0
    for asset in ASSETS:
        path = root / manifest[asset]["filename"]
        try:
            results.append({"asset_id": asset, **inspect_image(path)})
        except OSError as error:
            errors += 1
            print(f"[Fail] {manifest[asset]['filename']} {error}")
            continue
        entry = results[-1]
        label = "Pass" if entry["spec_pass"] else "Reject"
        details = " ".join(entry["reasons"])
        print(f"[{label}] {asset} {details}".rstrip())
    write_json(root / SPEC, results)
    passed = sum(row["spec_pass"] for row in results)
    print(f"후보 {len(ASSETS)} / 규격 통과 {passed} / 규격 탈락 {len(results) - passed}")
    return int(errors > 0)


def main():
    parser = argparse.ArgumentParser(description="후보 이미지의 형식, 크기, 색상 모드를 검사한다")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    try:
        return check_candidates(Path(args.root))
    except (OSError, ValueError, KeyError) as error:
        print(f"[Fail] {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
