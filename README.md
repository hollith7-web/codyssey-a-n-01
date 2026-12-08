# A-N-01 장면 카드 워크플로

장면 6개의 프롬프트를 세 버전으로 관리하고, Pillow로 재현 가능한 후보 18개를 생성한다. 후보별 규격과 콘텐츠·스타일을 검수한 뒤 장면당 한 장을 선별한다. 실제 이미지 생성 서비스 비교에는 사막 관측소(`scene_04`)를 사용한다.

## 설치

Python 3.8 이상과 Git이 필요하다. 저장소 루트에서 실행한다. Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`, macOS나 Linux에서는 `source .venv/bin/activate`로 가상 환경을 활성화한다.

```sh
python -m venv .venv
# 가상 환경을 활성화한 뒤 실행
python -m pip install -r requirements.txt
```

## 후보 생성과 선별

1. `fixtures/t01_briefs.json`의 장면과 팔레트를 확인한다. 첫 생성 전에 `reports/QUALITY_REPORT.md`의 검수 기준을 커밋한다. 기준을 바꿨다면 같은 절에 이전 값과 이유를 남긴다.
2. 아래 명령으로 후보 18개, 매니페스트, 규격 검사 결과, 검수 기록을 만든다.

```sh
python -X utf8 scripts/generate_t01_public_samples.py --seed-base 4100
python -X utf8 scripts/check_t01_candidates.py
python -X utf8 scripts/review_t01_candidates.py --prepare
```

3. `reviews/review_records.json`에서 각 후보의 아이콘과 금지 요소를 확인하고 `required_met`, `forbidden_found`, `content_rationale`을 채운다. 조명·구도 밀도·재질의 사람 점수는 `style_scores`에, 팔레트의 사람 점수는 `human_style_scores.palette`에 기록한다. `style_rationale`에 이미지에서 관찰한 근거를 항목별로 적는다. `style_scores.palette`와 `style_metrics.palette`는 파일을 읽어 계산한다. `--prepare`는 바이트가 같은 후보의 수동 기록을 보존하고, 이미지가 바뀐 후보의 수동 기록을 초기화한다.
4. 6점과 7점 기준을 각각 실행하고, 두 결과를 비교한다. 다른 합격선의 실행은 기존 이미지와 검수 기록을 재사용한다.

```sh
python -X utf8 scripts/review_t01_candidates.py --style-min 6
python -X utf8 scripts/review_t01_candidates.py --style-min 7 --output reports/review_summary_style7.json --final-dir outputs/final_style7
python -X utf8 scripts/validate_t01_package.py --style-min 6
```

선별은 규격 통과, 필수 요소 2개 모두 충족, 금지 요소 0건, 스타일 합계가 합격선 이상인 후보에 적용한다. 장면별 스타일 합계가 높은 후보를 선택하고, 동점은 같은 요구사항을 가장 최근에 반영한 `v3`, `v2`, `v1` 순서로 정한다. 장면에 합격 후보가 없으면 재생성 대상으로 기록하며 검수 명령은 비정상 종료한다. 패키지 검증은 합격선과 별도로 최종 6개 스타일 평균 7점 이상을 확인한다.

`--root`는 생성 명령에서는 출력 경로이고 규격 검사·패키지 검증에서는 검사할 패키지 경로다. 렌더 설정을 수정한 버전만 다시 그리려면 `python -X utf8 scripts/generate_t01_public_samples.py --version v3`처럼 실행한다. 해당 버전의 여섯 장을 함께 갱신하고 공개 오류를 보존한다. 다른 OS나 Pillow 버전에서 비교할 때 크기와 모드가 같으며 RGB 채널별 평균 절대 오차가 1 이하면 동등한 출력으로 본다.

## 실제 서비스 비교

OpenAI의 Codex 내장 ImageGen을 사용했다. 서비스가 반환한 원본 파일을 `fixtures/service_candidates/`에 두고 매니페스트에 실제 입력 문장과 파일 출처를 기록한다. 서비스가 응답에 제공하지 않은 세부 모델명·시드·요청 ID는 해당 필드에서 확인할 수 있게 표시한다. 서비스 후보의 파일 규격은 실제 파일에서 읽고, 콘텐츠와 스타일은 `reviews/service_review_records.json`에 기록한다.

2026-12-08에 OpenAI 안내를 확인했다. ChatGPT 이미지 생성은 지원 지역에서 플랜별 한도가 적용되며, 제한에 도달하면 서비스에 표시된 시간 이후 재시도할 수 있다. 이 실험은 별도 API 키나 구매 절차 없이 내장 도구로 실행했다. 출력물 이용 조건은 적용 약관의 콘텐츠 조항을 따른다. [이미지 기능과 한도](https://help.openai.com/en/articles/11084440-images-in-chatgpt) · [OpenAI 이용 약관](https://openai.com/policies/row-terms-of-use/)

## 학습자 검수 확인과 AI 비교 이력

달빛 숲의 점수와 근거는 학습자가 자신의 관찰로 작성했다. 2~6번 장면과 서비스 후보의 검수는 학습자가 이미지를 직접 보고 초안 점수와 이유를 확인하여 채택했다. 두 검수 기록의 `review_provenance`에 확인 여부와 근거 문장의 출처를 남겼다. 확인 전 AI 평가의 선별본과 점수는 커밋 `fb8f324`와 `outputs/ai_evaluation/`, `reports/ai_evaluation/`에 보존한다. 아래 명령을 다시 실행하면 실행 시점의 검수 기록으로 AI 비교 결과를 갱신한다.

```sh
python -X utf8 scripts/review_t01_candidates.py --ai-evaluation --style-min 6
python -X utf8 scripts/review_t01_candidates.py --ai-evaluation --style-min 7 --output reports/ai_evaluation/review_summary_style7.json --final-dir outputs/ai_evaluation/final_style7
python -X utf8 scripts/validate_t01_package.py --ai-evaluation
```

## 검증 결과

Python 3.12.16과 Pillow 13.0.0에서 생성한 모의 후보 PNG 18개를 같은 환경에서 모두 바이트 단위로 재현했다. 후보 규격 검사의 실제 표준 출력 요약은 아래와 같다.

```text
[Reject] scene_02__prompt_v1 size_mismatch
후보 18 / 규격 통과 17 / 규격 탈락 1
```

과제 제출용 선별 결과와 검증 로그는 `reports/review_summary.json`, `reports/review_summary_style7.json`, `reports/validation.txt`에 저장했다. 최종 6장은 `outputs/final/`에 있다. 서비스 후보는 모의 후보 선별 및 패키지 자동 검증의 대상에서 제외한다.
