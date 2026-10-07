# G6 — 최종 제출 폴더 안내

| 폴더 | 들어 있는 것 | 용도 |
|---|---|---|
| `1_제출물/` | `KAMP2026_과제3_최종보고서_PACE.pdf`, `KAMP2026_과제3_소스코드_PACE.zip`, `KAMP2026_과제3_보충실험_PACE.zip`, `KAMP2026_과제3_최종보고서_PACE.docx` | **대회에 올리는 파일.** 보고서 v6: 제목 변경, 연구 흐름 1쪽 추가, 6장 교체, 장·소제목 14pt·본문 10pt. PDF와 DOCX는 같은 원문(`3_보고서_원본/FINAL_REPORT_v6.md`)에서 생성 |
| `2_소스코드_폴더/KAMP_PACE_submission/` | ZIP을 풀어 놓은 것 (실행 완료 상태) | ZIP 내용 확인용 |
| `3_보고서_원본/` | 10-07 판 원문(`FINAL_REPORT.md`), 그림, 그림 생성 코드, 팀 v5 PDF(6장 교체 전), 새 6장·연구 흐름 원문(`6장_코드구성및재현성.md`, `연구흐름_한쪽.md`) | 보고서를 고칠 때 |
| `4_검증기록/` | 제출 폴더를 새로 두 번 실행해 비교한 기록, 이전 제출본 기록 | 재현성 근거 |
| `6_보충실험/KAMP_PACE_supplementary/` | 보충 실험 ZIP을 풀어 놓은 것: 합성 이상 학습 신경망(표 2-6·3-3), 개선 후보(표 2-7a), 운영점 점검, 시간축 점검(1.2절), 재검사 재생(4.2절), 보고서 수치 대조표(58/58) | 보고서 1~5장 근거 확인용 |
| `5_작업도구/` | 제출 폴더를 만드는 스크립트, 검증 스크립트, README·환경 파일 원본 | 제출 폴더를 다시 만들 때 |

## 소스코드 ZIP 구성 (대회 요구 5종)

| 요구 항목 | ZIP 안 위치 |
|---|---|
| 소스코드 | `RUN_ALL.ipynb`, `src/kamp/` |
| requirements.txt / environment.yml | `requirements.txt`, `environment.yml` |
| 학습용 데이터 | `data/raw/`(원자료 2개), `data/processed/train_features.csv`·`valid_features.csv` |
| README | `README.md`, `data/README.md` |
| 테스트데이터 예측결과 | `test_predictions.csv` (테스트 입력은 `data/processed/test_features.csv`) |

## 다시 만드는 방법

```bash
python "g6/5_작업도구/build_submission.py" <빈 폴더>/KAMP_PACE_submission     # 제출 폴더 생성
cd <빈 폴더>/KAMP_PACE_submission && jupyter nbconvert --to notebook --execute RUN_ALL.ipynb --inplace
python "g6/5_작업도구/verify_submission.py" <빈 폴더>/KAMP_PACE_submission 결과.json   # 저장소 결과와 비교
PYTHONPATH=src python "g6/3_보고서_원본/make_figures.py"                         # 보고서 그림
```

제출 폴더는 저장소의 동결된 파이프라인을 그대로 쓰고, 심사위원이 읽기 쉽게 폴더·파일·모듈 이름만 바꾼 것이다(`build_submission.py`의 고정 치환표). 모델·임계값·특징·보정은 바뀌지 않았다.

## 보충 실험 ZIP 다시 만들기

```bash
python "g6/5_작업도구/build_supplement.py" <빈 폴더>/KAMP_PACE_supplementary      # 이름 치환표로 코드 복사 (분석 로직 수정 없음)
python "g6/5_작업도구/verify_supplement.py" <실행한 폴더> 결과.json --part 1     # 저장소 결과와 대조
```
