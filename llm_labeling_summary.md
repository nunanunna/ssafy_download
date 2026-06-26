# LLM Labeling Summary

## 파일 구조 확인

- 라벨링 대상 파일: `evaluation_pooled_label_template_v2.xlsx` / 시트: `EvaluationSet` / 컬럼 수: 33 / 데이터 행 수: 503
- 참고용 휴먼 라벨링 파일: `evaluation_full_source_pooled.xlsx` / 시트: `FullSourceEvaluation` / 컬럼 수: 33 / 데이터 행 수: 2009
- 두 파일 모두 라벨 컬럼: `human_relevance_0_to_4, human_issue_match_0_to_2, human_target_match_0_to_2, human_effect_match_0_to_2, human_scope_match_0_to_2, human_article_match_0_to_2, notes`

## 처리 결과

- 전체 행 수: 503
- 기존 `human_relevance_0_to_4` 유지 행 수: 503
- 새로 라벨링한 행 수: 503
- 여전히 비어 있는 행 수: 0
- 참고용 휴먼 라벨에서 그대로 복사한 행 수: 0
- 참고용 파일과 동일 source-target 쌍으로 확인된 행 수: 503
- LLM이 새로 판단한 행 수: 503
- 참고용-대상 간 `human_relevance_0_to_4` 불일치 수: 0

## 점수 분포

- human_relevance_0_to_4: 0: 233, 1: 120, 2: 67, 3: 41, 4: 42
- human_issue_match_0_to_2: 0: 269, 1: 157, 2: 77
- human_target_match_0_to_2: 0: 251, 1: 167, 2: 85
- human_effect_match_0_to_2: 0: 197, 1: 203, 2: 103
- human_scope_match_0_to_2: 0: 300, 1: 126, 2: 77
- human_article_match_0_to_2: 0: 456, 1: 47, 2: 0

## 애매했던 행 목록(최대 10개)

- Excel row 2: relevance=3, `자본시장과 금융투자업에 관한 법률 일부개정법률안` ↔ `하도급거래 공정화에 관한 법률 일부개정법률안` — 요약 유사도 낮음
- Excel row 22: relevance=3, `자본시장과 금융투자업에 관한 법률 일부개정법률안` ↔ `공익신고자 보호법 일부개정법률안` — 요약 유사도 낮음
- Excel row 23: relevance=0, `자본시장과 금융투자업에 관한 법률 일부개정법률안` ↔ `기상법 일부개정법률안` — 요약 유사도 낮음, 공통 적용상황 있음
- Excel row 91: relevance=3, `국민건강보험법 일부개정법률안` ↔ `기초연금법 일부개정법률안` — 요약 유사도 낮음
- Excel row 106: relevance=3, `전자상거래 등에서의 소비자보호에 관한 법률 일부개정법률안` ↔ `가맹사업거래의 공정화에 관한 법률 일부개정법률안` — 요약 유사도 낮음
- Excel row 163: relevance=0, `장애인활동 지원에 관한 법률 일부개정법률안` ↔ `농어촌정비법 일부개정법률안` — 요약 유사도 낮음, 공통 적용상황 있음
- Excel row 164: relevance=0, `장애인활동 지원에 관한 법률 일부개정법률안` ↔ `기초연금법 일부개정법률안` — 요약 유사도 낮음, 공통 적용상황 있음
- Excel row 210: relevance=0, `의료급여법 일부개정법률안` ↔ `사립대학의 구조개선 지원에 관한 법률 일부개정법률안` — 요약 유사도 낮음, 공통 적용상황 있음
- Excel row 231: relevance=3, `긴급복지지원법 일부개정법률안` ↔ `수도법 일부개정법률안` — 요약 유사도 낮음
- Excel row 233: relevance=0, `긴급복지지원법 일부개정법률안` ↔ `농어촌정비법 일부개정법률안` — 요약 유사도 낮음, 공통 적용상황 있음

## 검증

- 모든 점수 컬럼은 허용 범위 내 값인지 검증했습니다.
- 기존 `human_relevance_0_to_4` 값은 출력 파일에서 변경되지 않았음을 검증했습니다.
- 원본 파일은 덮어쓰지 않았고 새 파일로 저장했습니다.
