"""Prepare review records, then select candidates from completed reviews."""

import argparse
import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from t01 import (
    AI_FINAL, AI_SUMMARY, ASSETS, CANDIDATES, FINAL, RECORDS, SCENES, SPEC, STYLE, SUMMARY, VERSIONS,
    indexed, load_briefs, load_manifest, read_json, write_json,
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def palette_score(path, codes):
    start, end = [tuple(bytes.fromhex(code[1:])) for code in codes]
    span = tuple(b - a for a, b in zip(start, end))
    span_squared = sum(channel * channel for channel in span)
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        total = rgb.width * rgb.height
        colors = rgb.getcolors(maxcolors=total)
    similar = 0
    for count, color in colors:
        offset = tuple(channel - origin for channel, origin in zip(color, start))
        projection = sum(a * b for a, b in zip(offset, span)) / span_squared if span_squared else 0
        projection = min(1.0, max(0.0, projection))
        distance_squared = sum((a - projection * b) ** 2 for a, b in zip(offset, span))
        if distance_squared <= 58 ** 2:
            similar += count
    fraction = similar / total
    score = 2 if fraction >= 0.8 else int(fraction >= 0.6)
    return score, fraction


def prepare_reviews(root):
    briefs = load_briefs(root)
    manifest = load_manifest(root)
    record_path = root / RECORDS
    previous = indexed(read_json(record_path), "asset_id", ASSETS, RECORDS) if record_path.exists() else {}
    records = []
    for asset, row in manifest.items():
        path = root / row["filename"]
        file_hash = digest(path)
        score, fraction = palette_score(path, briefs[row["scene_id"]]["purpose"]["palette"])
        saved = previous.get(asset)
        if saved and saved.get("image_sha256") == file_hash:
            saved["style_scores"]["palette"] = score
            saved["style_metrics"]["palette"] = fraction
            records.append(saved)
            continue
        records.append({
            "asset_id": asset,
            "image_sha256": file_hash,
            "mode": {"spec": "auto", "required_elements": "human", "forbidden_elements": "human",
                     "style": {name: ("auto" if name == "palette" else "human") for name in STYLE}},
            "required_met": None,
            "required_total": 2,
            "forbidden_found": None,
            "content_rationale": {"required_elements": None, "forbidden_elements": None},
            "style_scores": {name: (score if name == "palette" else None) for name in STYLE},
            "style_metrics": {"palette": fraction},
            "human_style_scores": {"palette": None},
            "style_rationale": {name: None for name in STYLE},
        })
    write_json(record_path, records)
    print(f"후보 {len(records)}건의 팔레트 지표와 검수 기록을 준비했습니다. {RECORDS}")


def valid_score(value):
    return type(value) is int and 0 <= value <= 2


def has_reason(value):
    return isinstance(value, str) and bool(value.strip())


def review_is_complete(record, brief):
    scores = record.get("style_scores", {})
    mode = record.get("mode", {})
    style_mode = mode.get("style", {})
    rationale = record.get("style_rationale", {})
    human_scores = record.get("human_style_scores", {})
    metrics = record.get("style_metrics", {})
    required = record.get("required_met")
    forbidden = record.get("forbidden_found")
    required_names = [item["name"] for item in brief["required_elements"]]
    if not isinstance(required, list) or not all(name in required_names for name in required):
        return False
    if len(required) != len(set(required)) or record.get("required_total") != len(required_names):
        return False
    if not isinstance(forbidden, list) or not all(has_reason(name) for name in forbidden):
        return False
    if mode.get("spec") != "auto" or "auto" not in style_mode.values():
        return False
    content_rationale = record.get("content_rationale", {})
    for name in ("required_elements", "forbidden_elements"):
        if mode.get(name) not in ("human", "auto"):
            return False
        if mode[name] == "human" and not has_reason(content_rationale.get(name)):
            return False
    for name in STYLE:
        if not valid_score(scores.get(name)):
            return False
        if style_mode.get(name) == "human" and has_reason(rationale.get(name)):
            continue
        if (style_mode.get(name) == "auto" and metrics.get(name) is not None
                and valid_score(human_scores.get(name)) and has_reason(rationale.get(name))):
            continue
        return False
    return True


def ai_review_is_complete(draft, brief):
    if not isinstance(draft, dict):
        return False
    required = draft.get("required_met")
    forbidden = draft.get("forbidden_found")
    scores = draft.get("style_scores", {})
    rationale = draft.get("style_rationale", {})
    names = [item["name"] for item in brief["required_elements"]]
    return (
        isinstance(required, list) and all(name in names for name in required)
        and len(required) == len(set(required))
        and isinstance(forbidden, list) and all(has_reason(name) for name in forbidden)
        and all(valid_score(scores.get(name)) and has_reason(rationale.get(name)) for name in STYLE)
    )


def score_reviews(root, style_min, ai_evaluation=False):
    manifest = load_manifest(root)
    briefs = load_briefs(root)
    specs = indexed(read_json(root / SPEC), "asset_id", ASSETS, SPEC)
    reviews = indexed(read_json(root / RECORDS), "asset_id", ASSETS, RECORDS)
    results = []
    incomplete = []
    for asset, (scene, version) in ASSETS.items():
        record = reviews[asset]
        if record.get("image_sha256") != digest(root / manifest[asset]["filename"]):
            incomplete.append(asset)
            continue
        human_review = review_is_complete(record, briefs[scene])
        observation = record if human_review else record.get("ai_review_draft")
        if not human_review and (not ai_evaluation or not ai_review_is_complete(observation, briefs[scene])):
            incomplete.append(asset)
            continue
        required_met = observation["required_met"]
        required_total = len(briefs[scene]["required_elements"])
        forbidden_found = observation["forbidden_found"]
        style_scores = observation["style_scores"].copy()
        style_scores["palette"] = record["style_scores"]["palette"]
        score = sum(style_scores[name] for name in STYLE)
        checks = {
            "spec": specs[asset].get("spec_pass") is True,
            "required_elements": len(required_met) == required_total,
            "forbidden_elements": not forbidden_found,
            "style": score >= style_min,
        }
        result = {
            "asset_id": asset, "scene_id": scene, "prompt_version": version,
            "style_score": score, "checks": checks,
            "required_met_count": len(required_met),
            "required_total": required_total, "forbidden_found": forbidden_found,
        }
        if ai_evaluation:
            result["visual_review_source"] = "human" if human_review else "ai"
        results.append(result)
    if incomplete:
        raise ValueError(f"검수 미완료 또는 이미지 변경 {len(incomplete)}건: {', '.join(incomplete)}")
    return manifest, results


def decide(results, style_min):
    selected = {}
    for scene in SCENES:
        eligible = [row for row in results if row["scene_id"] == scene and all(row["checks"].values())]
        if eligible:
            winner = max(eligible, key=lambda row: (row["style_score"], VERSIONS.index(row["prompt_version"])))
            selected[scene] = winner["asset_id"]

    labels = {"spec": "규격 불일치", "required_elements": "필수 요소 누락",
              "forbidden_elements": "금지 요소 발견", "style": f"스타일 {style_min}점 미달"}
    for row in results:
        winner = selected.get(row["scene_id"])
        failures = [labels[name] for name, passed in row["checks"].items() if not passed]
        if winner is None:
            row["decision"] = "regenerate"
            row["reason"] = f"장면에 합격 후보가 없어 재생성이 필요합니다 ({', '.join(failures)})."
        elif row["asset_id"] == winner:
            row["decision"] = "select"
            row["reason"] = f"네 조건을 충족하고 장면 내 순위가 가장 높습니다 ({row['style_score']}점)."
        else:
            row["decision"] = "reject"
            detail = ", ".join(failures) if failures else f"선별 규칙에 따라 {winner} 선택"
            row["reason"] = f"{detail} 사유로 탈락했습니다."
    return selected


def copy_final(root, final_dir, manifest, selected):
    if final_dir.resolve() == (root / CANDIDATES).resolve():
        raise ValueError("최종 폴더는 후보 폴더와 달라야 합니다.")
    final_dir.mkdir(parents=True, exist_ok=True)
    keep = set(selected.values())
    with TemporaryDirectory(dir=final_dir) as directory:
        stage = Path(directory)
        for asset in keep:
            shutil.copyfile(root / manifest[asset]["filename"], stage / f"{asset}.png")
        for asset in keep:
            (stage / f"{asset}.png").replace(final_dir / f"{asset}.png")
        for asset in ASSETS.keys() - keep:
            (final_dir / f"{asset}.png").unlink(missing_ok=True)


def run_review(root, style_min, output, final_dir, ai_evaluation=False):
    if ai_evaluation and (
        output.resolve() == (root / SUMMARY).resolve() or final_dir.resolve() == (root / FINAL).resolve()
    ):
        raise ValueError("AI 평가에는 별도 요약 파일과 이미지 폴더를 지정해야 합니다.")
    manifest, results = score_reviews(root, style_min, ai_evaluation)
    selected = decide(results, style_min)
    if output.resolve() in {(root / path).resolve() for path in (SPEC, RECORDS)}:
        raise ValueError("판정 요약 출력은 규격·검수 입력 파일과 달라야 합니다.")
    copy_final(root, final_dir, manifest, selected)
    counts = {key: sum(not row["checks"][key] for row in results) for key in results[0]["checks"]}
    summary = {
        "style_min": style_min, "candidates": results, "selected_by_scene": selected, "failure_counts": counts,
    }
    if ai_evaluation:
        summary["evaluation"] = "ai_assisted"
    write_json(output, summary)
    for row in results:
        checks = row["checks"]
        status = "pass" if checks["spec"] else "reject"
        forbidden = ", ".join(row["forbidden_found"]) or "none"
        print(f"asset_id: {row['asset_id']} spec_check: {status} "
              f"required_elements: {row['required_met_count']}/{row['required_total']} "
              f"forbidden_elements: {forbidden} style_score: {row['style_score']} "
              f"decision: {row['decision']} reason: {row['reason']}")
    print(f"후보 {len(results)} / 규격 탈락 {counts['spec']} / 금지 요소 탈락 {counts['forbidden_elements']} "
          f"/ 필수 요소 누락 {counts['required_elements']} / 스타일 합계 미달 {counts['style']} / 최종 {len(selected)}")
    return int(len(selected) < len(SCENES))


def main():
    parser = argparse.ArgumentParser(description="검수 기록으로 장면마다 최종 후보 한 장을 선별한다")
    parser.add_argument("--style-min", type=int, choices=range(9), default=6)
    parser.add_argument("--output")
    parser.add_argument("--final-dir")
    parser.add_argument("--prepare", action="store_true", help="팔레트 자동 점수와 작성용 검수 기록을 준비한다")
    parser.add_argument("--ai-evaluation", action="store_true", help="AI 관찰 기록을 포함해 별도의 선별 결과를 만든다")
    args = parser.parse_args()
    try:
        if args.prepare:
            prepare_reviews(Path.cwd())
            return 0
        output = Path(args.output) if args.output else (AI_SUMMARY if args.ai_evaluation else SUMMARY)
        final_dir = Path(args.final_dir) if args.final_dir else (AI_FINAL if args.ai_evaluation else FINAL)
        return run_review(Path.cwd(), args.style_min, output, final_dir, args.ai_evaluation)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"[Fail] {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
