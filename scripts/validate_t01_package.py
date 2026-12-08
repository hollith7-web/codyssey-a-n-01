"""Validate the package from actual files and recorded decisions."""

import argparse
import re
from pathlib import Path

from check_t01_candidates import inspect_image
from review_t01_candidates import decide, score_reviews
from t01 import (
    AI_FINAL, AI_SUMMARY, ASSETS, CANDIDATES, FINAL, REPORT, SCENES, STYLE, SUMMARY, VERSIONS,
    load_briefs, load_manifest, prompt_variables, read_json, read_prompt,
)

REPORT_HEADINGS = {"검수 기준", "버전 비교", "선택 근거", "실패 분석", "AI 제안 검증"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def briefs_check(root):
    briefs = load_briefs(root)
    keys = {"scene_id", "purpose", "required_elements", "forbidden_elements", "style_rules"}
    shared_style = briefs[SCENES[0]]["style_rules"]
    require(set(shared_style) == set(STYLE) and all(shared_style.values()), "공통 스타일 규칙 네 개가 필요합니다.")
    for scene, brief in briefs.items():
        require(set(brief) == keys, f"{scene}: 브리프 필드가 다섯 개여야 합니다.")
        require(brief["style_rules"] == shared_style, f"{scene}: 공통 스타일 규칙 불일치")
        purpose = brief["purpose"]
        require(
            len(purpose["palette"]) == 2
            and all(re.fullmatch(r"#[0-9A-Fa-f]{6}", code) for code in purpose["palette"])
            and purpose.get("theme") and purpose.get("center_shape"),
            f"{scene}: 주제, 두 색 또는 중심 도형 누락",
        )
        require(len(brief["required_elements"]) == len(brief["forbidden_elements"]) == 2,
                f"{scene}: 필수·금지 요소가 각각 두 개여야 합니다.")
    return "브리프 6건 · 장면 ID 고유 · 필드 5개"


def prompts_check(root):
    briefs = load_briefs(root)
    for version in VERSIONS:
        path = root / "prompts" / f"{version}.txt"
        for brief in briefs.values():
            read_prompt(path, prompt_variables(brief))
    require((root / "prompts/CHANGES.md").read_text(encoding="utf-8").strip(), "CHANGES.md가 비어 있습니다.")
    return "프롬프트 3개 버전 · 브리프 변수만 사용 · CHANGES.md"


def candidates_check(root):
    manifest = load_manifest(root)
    filenames = {path.name for path in (root / CANDIDATES).glob("*.png") if path.is_file()}
    require(filenames == {f"{asset}.png" for asset in ASSETS}, "후보 PNG와 매니페스트가 일대일로 대응해야 합니다.")
    for asset, row in manifest.items():
        require(row.get("source") and row.get("license") == "CC0-1.0",
                f"{asset}: 자산 출처 또는 CC0-1.0 라이선스 누락")
        require(row.get("seed_or_request_id") is not None and "expected_sample_issue" in row,
                f"{asset}: 필수 매니페스트 필드 누락")
    return "후보 18개 · 매니페스트 18건 일대일 · 출처와 라이선스"


def final_check(root, style_min, ai_evaluation=False):
    manifest, results = score_reviews(root, style_min, ai_evaluation)
    selected = decide(results, style_min)
    require(len(selected) == len(SCENES), "장면별 합격 후보가 한 장씩 필요합니다.")
    summary = read_json(root / (AI_SUMMARY if ai_evaluation else SUMMARY))
    if ai_evaluation:
        require(summary.get("evaluation") == "ai_assisted", "AI 평가 요약에 평가 출처 표시가 필요합니다.")
    require(summary.get("style_min") == style_min and summary.get("selected_by_scene") == selected
            and summary.get("candidates") == results, "기본 판정 요약과 현재 검수 결과가 다릅니다.")
    final = root / (AI_FINAL if ai_evaluation else FINAL)
    require({path.name for path in final.glob("*.png")} == {f"{asset}.png" for asset in selected.values()},
            "최종 폴더에 장면별 선택 파일만 한 개씩 있어야 합니다.")
    for row in results:
        if row["decision"] != "select":
            continue
        asset = row["asset_id"]
        final_image = final / f"{asset}.png"
        require(final_image.read_bytes() == (root / manifest[asset]["filename"]).read_bytes(),
                f"{asset}: 원본과 최종 파일의 바이트가 다릅니다.")
        require(inspect_image(final_image)["spec_pass"] and all(row["checks"].values()),
                f"{asset}: 최종 파일이 네 가지 선별 조건을 모두 충족해야 합니다.")
    mean = sum(row["style_score"] for row in results if row["decision"] == "select") / len(SCENES)
    require(mean >= 7, f"최종 스타일 평균 {mean:.2f}점, 기준 7점 이상")
    return f"최종 6개 · 장면마다 하나 · 바이트 동일 · 규격 · 필수 100% · 금지 0 · 스타일 평균 {mean:.2f}"


def report_check(root):
    report = (root / REPORT).read_text(encoding="utf-8")
    headings = set(re.findall(r"^##\s+(.+)$", report, re.MULTILINE))
    require(REPORT_HEADINGS <= headings, "품질 보고서에 지정된 다섯 절이 필요합니다.")
    analysis = re.search(r"^## 실패 분석\s*\n(.*?)(?=^## |\Z)", report, re.MULTILINE | re.DOTALL)
    require(analysis is not None, "실패 분석 표를 찾을 수 없습니다.")
    failed = {}
    for line in analysis[1].splitlines():
        if line.startswith("|") and line.endswith("|"):
            cells = [field.strip() for field in line[1:-1].split("|")]
            if len(cells) == 4 and cells[0].strip("\x60") in ASSETS and all(cells[1:]):
                failed[cells[0].strip("\x60")] = cells[1]
    distinct = {" ".join(reason.split()) for reason in failed.values()}
    require(len(failed) >= 3 and len(distinct) >= 3,
            "서로 다른 원인의 모의 후보 실패 분석 세 건 이상이 필요합니다.")
    return len(failed)


def validate(root, style_min, ai_evaluation=False):
    checks = (
        ("브리프", lambda: briefs_check(root)),
        ("프롬프트", lambda: prompts_check(root)),
        ("후보", lambda: candidates_check(root)),
        ("최종", lambda: final_check(root, style_min, ai_evaluation)),
        ("품질 보고서", lambda: report_check(root)),
    )
    errors = 0
    analysis_count = 0
    for label, check in checks:
        try:
            result = check()
            if label == "품질 보고서":
                analysis_count = result
                result = f"품질 보고서 다섯 절 · 실패 분석 {result}건 · 원인 3종 이상"
            print(f"[Pass] {result}")
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors += 1
            print(f"[Fail] {label} · {error}")
    if not errors:
        label = "AI 평가 · " if ai_evaluation else ""
        print(f"[Pass] {label}후보 18 / 최종 6 / 프롬프트 버전 3 / 실패 분석 {analysis_count}")
    return int(errors > 0)


def main():
    parser = argparse.ArgumentParser(description="A-N-01 제출 패키지를 검증한다")
    parser.add_argument("--root", default=".")
    parser.add_argument("--style-min", type=int, choices=range(9), default=6)
    parser.add_argument("--ai-evaluation", action="store_true", help="AI 평가용으로 선별한 패키지를 검증한다")
    args = parser.parse_args()
    return validate(Path(args.root), args.style_min, args.ai_evaluation)


if __name__ == "__main__":
    raise SystemExit(main())
