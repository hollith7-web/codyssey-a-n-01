# A-N-01 장면 카드 워크플로

장면 6개의 프롬프트를 세 버전으로 관리하고, Pillow로 재현 가능한 후보 18개를 생성한다. 후보별 규격과 콘텐츠·스타일을 검수한 뒤 장면당 한 장을 선별한다. 실제 이미지 생성 서비스 비교에는 사막 관측소(`scene_04`)를 사용한다.

**최종 결과는 v3 카드 6장, 스타일 평균 7.50/8점이다.** 6점과 7점 합격선 모두 같은 여섯 장을 골랐다. v1·v2의 최고점은 5점이고 v3의 최저점은 7점이어서 합격선을 올려도 경계에서 탈락하는 후보가 없었다. [6점 판정](reports/review_summary.json) · [7점 판정](reports/review_summary_style7.json) · [패키지 검증 출력](reports/validation.txt)

## 동료 평가에서 따라갈 순서

| 시간 | 확인할 질문 | 열어 볼 근거 |
| --- | --- | --- |
| 0–5분 | 각 도형은 무엇을 나타내며, 어떤 기준을 생성 전에 정했나? | [장면별 아이콘 대응표](fixtures/t01_briefs.json) · [검수 기준](reports/QUALITY_REPORT.md#검수-기준) |
| 5–15분 | 같은 장면에서 v1부터 v3까지 무엇이 바뀌었고, 왜 이 카드를 골랐나? | 아래 여섯 장면의 비교표 · [프롬프트 변경 이력](prompts/CHANGES.md) · [후보별 관찰 기록](reviews/review_records.json) |
| 15–20분 | 파일 규격은 통과해도 콘텐츠 때문에 떨어지는가? 서비스에서 문구를 고친 효과는 무엇인가? | [실패 분석 네 사례](reports/QUALITY_REPORT.md#실패-분석) · [서비스 원본 네 장](fixtures/service_candidates/) |
| 20–30분 | 새로 생성해도 같은 결과인가? 합격선을 바꾸면 어떤 후보가 남는가? | 아래 재실행 명령 · [최종 PNG](outputs/final/) · [검증 출력](reports/validation.txt) |

## 최종 카드와 후보별 점수

아래 점수는 팔레트·조명·구도 밀도·재질 각 0~2점의 합계다. 모의 이미지의 작은 도형은 브리프에서 정한 필수 요소의 기호다. 예를 들어 달빛 숲의 큰 아치는 중심 도형이고, 돌문과 초승달 문양의 존재 여부는 작은 사각형과 삼각형으로 확인한다.

| 장면 | 최종 미리보기 | v1 / v2 / v3 | 최종 판단을 가른 관찰 |
| --- | --- | --- | --- |
| 달빛 숲의 입구 | <img src="outputs/final/scene_01__prompt_v3.png" width="112" alt="달빛 숲 최종 카드"> | 4 / 4 / **8** | 앞선 두 버전은 광원이 보이지 않았다. v3에서는 왼쪽 위 빛과 고운 입자가 보이고 두 아이콘이 위아래로 분리된다. |
| 안개 낀 항구 | <img src="outputs/final/scene_02__prompt_v3.png" width="112" alt="안개 낀 항구 최종 카드"> | 4 / 4 / **8** | v1은 폭이 768px다. v3는 정사각 규격이며 등대와 돛단배 기호가 중심 삼각형 양쪽에 놓인다. |
| 수정 공방 | <img src="outputs/final/scene_03__prompt_v3.png" width="112" alt="수정 공방 최종 카드"> | 5 / 5 / **8** | 세 버전 모두 구도 2점이다. v3에서는 빛이 닿는 왼쪽 작업대 기호의 윤곽이 남고 재질도 고와졌다. |
| 사막 관측소 | <img src="outputs/final/scene_04__prompt_v3.png" width="112" alt="사막 관측소 최종 카드"> | 4 / 4 / **7** | v1 하단에는 SAMPLE이 보인다. v3는 워터마크가 없고 두 기호가 분리되지만, 둘 다 오른쪽에 있어 구도는 1점이다. |
| 지하 기록보관소 | <img src="outputs/final/scene_05__prompt_v3.png" width="112" alt="지하 기록보관소 최종 카드"> | 5 / 4 / **7** | v2에 빠진 책장 사각형이 v3에서는 보인다. 지도 삼각형이 하단에 가까워 구도는 1점이다. |
| 하늘 다리 | <img src="outputs/final/scene_06__prompt_v3.png" width="112" alt="하늘 다리 최종 카드"> | 4 / 5 / **7** | v2에서는 두 기호가 좌우로 분리된다. v3는 왼쪽에 몰려 구도 1점이지만 조명과 재질이 각각 2점이다. |

규격은 18장 중 17장이 통과했다. 전체 후보에서 규격 미달 1장, 금지 요소 발견 1장, 필수 요소 누락 1장, 스타일 미달 12장을 기록했다. 앞의 세 장도 스타일 미달 12장에 포함된다. 후보별 네 조건을 합쳐 보면 최종 6장, 탈락 12장이다. [규격 원자료](reports/spec_check.json) · [조건별 판정](reports/review_summary.json)

## 제작과 수정 이력

| 순서 | 바꾼 내용과 그 이유 | Git 기록 |
| --- | --- | --- |
| 1 | 장면 6개의 브리프와 4개 스타일 항목의 0·1·2점 기준을 후보 생성 전에 기록했다. | [첫 기준 e07ec31](https://github.com/hollith7-web/codyssey-a-n-01/commit/e07ec31) |
| 2 | 두 대표색 중 하나와의 거리만 재던 방식이 정상 그라데이션까지 이탈로 집계했다. 두 색을 잇는 RGB 선분까지의 거리로 바꾸고, v3의 조명 가장자리와 종이 입자를 조정했다. | [기준과 렌더 수정 a9f4445](https://github.com/hollith7-web/codyssey-a-n-01/commit/a9f4445) |
| 3 | 생성·규격 검사·검수·패키지 검증 명령과 실제 후보를 기록했다. 크기 오류, 워터마크, 책장 누락은 각각 다른 검사를 시험하기 위해 원본에 보존했다. | [제작 공정 a09ff57](https://github.com/hollith7-web/codyssey-a-n-01/commit/a09ff57) |
| 4 | 달빛 숲 세 장에 학습자가 작성한 점수·근거를 반영하고, 나머지 후보의 AI 관찰 초안을 별도로 선별했다. | [검수 중간본 fb8f324](https://github.com/hollith7-web/codyssey-a-n-01/commit/fb8f324) |
| 5 | 나머지 모의 후보 15장과 서비스 후보 4장을 학습자가 보고 채택한 점수·근거를 기록했다. 두 합격선의 결과와 제출용 검증 로그를 확정했다. | [학습자 확인 e97c134](https://github.com/hollith7-web/codyssey-a-n-01/commit/e97c134) |
| 6 | 동료 평가 전 재검토에서 후보 18장의 파일 규격과 픽셀 지표를 다시 계산하도록 검증기를 보강했다. 후보별 결과와 탈락 집계를 대조하고, 보고서 사례 수에 서비스 재생성 사례를 포함했다. | [검증 코드](scripts/validate_t01_package.py) · [검증 결과](reports/validation.txt) |

## 설치

Python 3.8 이상과 Git이 필요하다. 저장소 루트에서 실행한다. Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`, macOS나 Linux에서는 `source .venv/bin/activate`로 가상 환경을 활성화한다.

```sh
python -m venv .venv
# 가상 환경을 활성화한 뒤 실행
python -m pip install -r requirements.txt
```

## 후보 생성과 선별

모의 후보의 seed는 `seed_base + 장면 번호 × 10 + 버전 번호`다. 기본값 4100에서 사막 관측소 v3의 seed는 4143이다. 버전이 바뀌면 렌더 설정과 seed가 함께 바뀌므로 아이콘 위치 차이에는 난수 배치의 영향도 있다. 매니페스트의 모의 생성 시각은 재현을 위해 고정했다. [후보별 seed와 출처](fixtures/t01_candidates_manifest.json)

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

사막 관측소의 브리프를 각 템플릿에 대입해 `[render]` 위 문장만 전송했다. 모의 생성기는 망원경과 돔을 삼각형과 원으로 그린다. 서비스는 삼각대와 반구형 지붕을 묘사하고 프레임·사구까지 구성했다. 원본 네 장은 모두 1254×1254 RGB PNG다.

| 실제 입력 | 점수 | 관찰과 후속 조치 |
| --- | --- | --- |
| [v1 원본](fixtures/service_candidates/scene_04__prompt_v1__service.png) | 5/8 | 중앙 풍경 아래 두 보조 문양과 제목이 있어 시선이 나뉜다. |
| [v2 원본](fixtures/service_candidates/scene_04__prompt_v2__service.png) | 4/8 | 두 물체의 경계는 선명해졌지만 조명 방향과 표면 질감이 약했다. |
| [v3 원본](fixtures/service_candidates/scene_04__prompt_v3__service.png) | 8/8 | 왼쪽 위 빛과 사구의 입자가 보이고 두 물체의 윤곽이 유지된다. |
| [v2 문구 수정 후 재생성](fixtures/service_candidates/scene_04__prompt_v2__service_r2.png) | 8/8 | 호박색 빛의 방향과 종이 입자를 문장에 명시했다. 기존 v2의 좌우 분리를 유지하면서 조명·재질 점수가 올랐다. |

서비스가 시드를 제공하지 않아 이 비교는 저장된 원본과 입력 문장을 기준으로 한다. 과제의 정사각 1024px 규격 및 최종 선별은 모의 후보 18장에 적용한다. [실제 요청 문장과 파일 해시](fixtures/service_candidates_manifest.json) · [서비스 후보별 검수](reviews/service_review_records.json)

OpenAI의 Codex 내장 ImageGen을 사용했다. 서비스가 반환한 원본 파일을 `fixtures/service_candidates/`에 두고 매니페스트에 실제 입력 문장과 파일 출처를 기록한다. 서비스가 응답에 제공하지 않은 세부 모델명·시드·요청 ID는 해당 필드에서 확인할 수 있게 표시한다. 서비스 후보의 파일 규격은 실제 파일에서 읽고, 콘텐츠와 스타일은 `reviews/service_review_records.json`에 기록한다.

2026-12-08에 OpenAI 안내를 확인했다. ChatGPT 이미지 생성은 지원 지역에서 플랜별 한도가 적용되며, 제한에 도달하면 서비스에 표시된 시간 이후 재시도할 수 있다. 이 실험은 별도 API 키나 구매 절차 없이 내장 도구로 실행했다. 출력물 이용 조건은 적용 약관의 콘텐츠 조항을 따른다. [이미지 기능과 한도](https://help.openai.com/en/articles/11084440-images-in-chatgpt) · [OpenAI 이용 약관](https://openai.com/policies/row-terms-of-use/)

## 학습자 검수 확인과 AI 비교 이력

달빛 숲의 점수와 근거는 학습자가 자신의 관찰로 작성했다. 2~6번 장면과 서비스 후보의 검수는 학습자가 이미지를 직접 보고 초안 점수와 이유를 확인하여 채택했다. 두 검수 기록의 `review_provenance`에 확인 여부와 근거 문장의 출처를 남겼다. 첫 채점 기준도 AI가 초안을 작성했다. 학습자 확인 전후를 비교하려면 당시 커밋의 결과와 현재 제출용 요약을 나란히 열면 된다. [확인 전 판정](https://github.com/hollith7-web/codyssey-a-n-01/blob/fb8f324/reports/ai_evaluation/review_summary.json) · [확인 후 판정](reports/review_summary.json)

## 검증 결과

Python 3.12.16과 Pillow 13.0.0에서 생성한 모의 후보 PNG 18개를 같은 환경에서 모두 바이트 단위로 재현했다. 후보 규격 검사의 실제 표준 출력 요약은 아래와 같다.

```text
[Reject] scene_02__prompt_v1 size_mismatch
후보 18 / 규격 통과 17 / 규격 탈락 1
```

과제 제출용 선별 결과와 검증 로그는 `reports/review_summary.json`, `reports/review_summary_style7.json`, `reports/validation.txt`에 저장했다. 최종 6장은 `outputs/final/`에 있다. 서비스 후보는 모의 후보 선별 및 패키지 자동 검증의 대상에서 제외한다.
