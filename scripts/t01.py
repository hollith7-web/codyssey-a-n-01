"""Shared paths and file formats for the scene-card workflow."""

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

SCENES = tuple(f"scene_{number:02d}" for number in range(1, 7))
VERSIONS = ("v1", "v2", "v3")
ASSETS = {
    f"{scene}__prompt_{version}": (scene, version)
    for scene in SCENES
    for version in VERSIONS
}
STYLE = ("palette", "lighting", "density", "texture")
BRIEFS = Path("fixtures/t01_briefs.json")
CANDIDATES = Path("fixtures/t01_candidates")
MANIFEST = Path("fixtures/t01_candidates_manifest.json")
SPEC = Path("reports/spec_check.json")
RECORDS = Path("reviews/review_records.json")
SUMMARY = Path("reports/review_summary.json")
FINAL = Path("outputs/final")
AI_SUMMARY = Path("reports/ai_evaluation/review_summary.json")
AI_FINAL = Path("outputs/ai_evaluation/final")
REPORT = Path("reports/QUALITY_REPORT.md")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    pending_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as pending:
            pending_path = Path(pending.name)
            data = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
            pending.write(data.encode("utf-8"))
        os.replace(pending_path, path)
    finally:
        if pending_path is not None:
            pending_path.unlink(missing_ok=True)


def indexed(rows, key, expected, label):
    if not isinstance(rows, list):
        raise ValueError(f"{label}: JSON 배열이 필요합니다.")
    result = {}
    for row in rows:
        name = row.get(key) if isinstance(row, dict) else None
        if not isinstance(name, str) or name not in expected:
            raise ValueError(f"{label}: 알 수 없는 {key} {name!r}")
        if name in result:
            raise ValueError(f"{label}: 중복 {key} {name}")
        result[name] = row
    missing = set(expected) - result.keys()
    if missing:
        raise ValueError(f"{label}: 누락 {', '.join(sorted(missing))}")
    return result


def load_briefs(root):
    return indexed(read_json(root / BRIEFS), "scene_id", SCENES, BRIEFS)


def load_manifest(root):
    manifest = indexed(read_json(root / MANIFEST), "asset_id", ASSETS, MANIFEST)
    for asset, row in manifest.items():
        scene, version = ASSETS[asset]
        if (row.get("scene_id"), row.get("prompt_version")) != (scene, version):
            raise ValueError(f"{asset}: 장면 또는 프롬프트 버전 불일치")
        if row.get("filename") != (CANDIDATES / f"{asset}.png").as_posix():
            raise ValueError(f"{asset}: 매니페스트 파일 경로 불일치")
    return manifest


def read_prompt(path, variables=None):
    source = path.read_text(encoding="utf-8-sig")
    lines = source.splitlines()
    headers = [i for i, line in enumerate(lines) if line.strip() == "[render]"]
    if len(headers) != 1:
        raise ValueError(f"{path}: [render] 줄이 하나 필요합니다.")
    split = headers[0]
    body = "\n".join(lines[:split]).strip()
    if variables is not None:
        names = set(re.findall(r"\{([a-z_]+)\}", body))
        if not body or not names or not names <= set(variables):
            raise ValueError(f"{path}: 브리프 변수만 사용할 수 있습니다.")
        body = body.format_map(variables)
    instructions = {}
    for line in lines[split + 1:]:
        if not line.strip():
            continue
        key, separator, value = (part.strip() for part in line.partition("="))
        if not separator or not value or key in instructions:
            raise ValueError(f"{path}: 잘못된 렌더 지시 {line!r}")
        instructions[key] = value
    return body, instructions


def prompt_variables(brief):
    purpose = brief["purpose"]
    return {
        "scene_id": brief["scene_id"],
        "theme": purpose["theme"],
        "palette": ", ".join(purpose["palette"]),
        "center_shape": purpose["center_shape"],
        "required_elements": ", ".join(item["name"] for item in brief["required_elements"]),
        "forbidden_elements": ", ".join(brief["forbidden_elements"]),
        **{f"style_{key}": value for key, value in brief["style_rules"].items()},
    }
