# SSK-Law 법률발의안 유사도 알고리즘 종합 실험 보고서

## 최종 결론

- 최종 발표용 모델: `final_ensemble_title_heavy_balanced`
- Full-label Objective: 0.5713
- Gold-only Objective: 0.7539
- 구조: `hybrid_cleaned` 의미 유사도 중심 + `weighted_field_title_sbert` 법률 맥락 보정

## 최종 모델 가중치

| 구성 요소                           | 최종 가중치                                                                                           |
|:------------------------------------|:------------------------------------------------------------------------------------------------------|
| hybrid_cleaned                      | cleaned 0.90 / tfidf 0.10 / article 0.00                                                              |
| weighted_field_title_sbert_balanced | title 0.30 / full 0.10 / current 0.15 / problem 0.15 / proposal 0.15 / article 0.15                   |
| final_ensemble_title_heavy_balanced | raw 0.05 / structured 0.05 / problem_proposal 0.15 / weighted_field 0.25 / cleaned 0.05 / hybrid 0.45 |

## 단계별 주요 후보 성능 비교

| Stage              | Method                               |   FullLabelObjective |   GoldOnlyObjective |    P@5 |   P@10 |   nDCG@10 |    MRR |   LegalMeaning | Note                                             |
|:-------------------|:-------------------------------------|---------------------:|--------------------:|-------:|-------:|----------:|-------:|---------------:|:-------------------------------------------------|
| 0. 기본 baseline   | raw                                  |               0.5138 |              0.6695 | 0.2933 | 0.204  |    0.8039 | 0.6298 |          33.49 | 전체 텍스트 baseline                             |
| 0. 기본 baseline   | structured                           |               0.5311 |              0.6827 | 0.3093 | 0.204  |    0.8111 | 0.6657 |          32.6  | 구조화 텍스트 baseline                           |
| 0. 기본 baseline   | problem_proposal                     |               0.5216 |              0.6931 | 0.3307 | 0.2027 |    0.78   | 0.6113 |          30.49 | 문제점+개정내용 중심                             |
| 1. Hybrid 탐색     | hybrid_cleaned_original              |               0.5152 |              0.6318 | 0.3333 | 0.2218 |    0.7721 | 0.5848 |          33.02 | 초기 0.70/0.20/0.10                              |
| 1. Hybrid 탐색     | hybrid_cleaned_best                  |               0.532  |              0.6651 | 0.3413 | 0.2255 |    0.7951 | 0.614  |          33.67 | 0.90/0.10/0.00                                   |
| 2. 1차 Ensemble    | weighted_field_original              |               0.477  |              0.6731 | 0.2907 | 0.2077 |    0.7544 | 0.5266 |          31.75 | 초기 problem/proposal 과중                       |
| 2. 1차 Ensemble    | weighted_field_best_v1               |               0.5399 |              0.711  | 0.336  | 0.2394 |    0.8183 | 0.6318 |          35.87 | title/full/current/problem/proposal/article 균형 |
| 2. 1차 Ensemble    | final_ensemble_best_v1               |               0.564  |              0.7354 | 0.3787 | 0.2496 |    0.8121 | 0.6549 |          36.19 | 1차 최종 앙상블                                  |
| 3. 2차 Fine        | hybrid_cleaned_fine                  |               0.5305 |              0.669  | 0.3333 | 0.2233 |    0.7965 | 0.6245 |          33.35 | fine search 후 동일 가중치 유지                  |
| 3. 2차 Fine        | weighted_field_fine_best             |               0.5603 |              0.7008 | 0.3753 | 0.2585 |    0.8034 | 0.6578 |          38    | title 0.30까지 상승                              |
| 3. 2차 Fine        | final_ensemble_fine_best             |               0.5737 |              0.7391 | 0.384  | 0.2544 |    0.8229 | 0.6744 |          36.36 | 2차 fine 기준 full objective 최고                |
| 4. 3차 Title-heavy | weighted_field_title_sbert_balanced  |               0.556  |              0.7306 | 0.3876 | 0.2674 |    0.784  | 0.6351 |          38.6  | gold-only/balanced 기준 최적                     |
| 4. 3차 Title-heavy | weighted_field_title_exact_balanced  |               0.5308 |              0.7093 | 0.3313 | 0.2249 |    0.7983 | 0.6284 |          33.78 | exact same-law 방식                              |
| 4. 3차 Title-heavy | final_ensemble_title_heavy_full_best |               0.5755 |              0.729  | 0.3893 | 0.2636 |    0.8201 | 0.6738 |          37.25 | full-label 기준 최고                             |
| 4. 3차 Title-heavy | final_ensemble_title_heavy_balanced  |               0.5713 |              0.7539 | 0.394  | 0.2537 |    0.8083 | 0.6591 |          35.99 | 최종 발표용 추천 후보                            |

## 기본 메소드 성능

| Method                   |    P@5 |   P@10 |   nDCG@10 |    MRR |   AvgRel |   LegalMeaning |   Objective |
|:-------------------------|-------:|-------:|----------:|-------:|---------:|---------------:|------------:|
| raw                      | 0.2933 | 0.204  |    0.8039 | 0.6298 |    1.332 |          33.49 |      0.5138 |
| structured               | 0.3093 | 0.204  |    0.8111 | 0.6657 |    1.305 |          32.6  |      0.5311 |
| problem_proposal         | 0.3307 | 0.2027 |    0.777  | 0.6113 |    1.259 |          30.49 |      0.5207 |
| weighted_field           | 0.2987 | 0.204  |    0.7598 | 0.5336 |    1.283 |          31.37 |      0.484  |
| cleaned_problem_proposal | 0.328  | 0.224  |    0.7698 | 0.5985 |    1.333 |          32.88 |      0.5146 |
| keyword_tfidf            | 0.248  | 0.1733 |    0.7342 | 0.488  |    1.133 |          27.36 |      0.4419 |
| hybrid_cleaned           | 0.3333 | 0.2227 |    0.7691 | 0.5848 |    1.335 |          33.07 |      0.5143 |

## Title ablation

| Group                   |   w_title |   FullObjective |   GoldObjective |   FullP@5 |   GoldP@5 |   FullLegal |   GoldLegal |   SameLawRatio@10 |
|:------------------------|----------:|----------------:|----------------:|----------:|----------:|------------:|------------:|------------------:|
| no_title                |     0     |          0.4773 |          0.6794 |    0.2907 |    0.46   |       32.12 |       41.76 |            0.016  |
| moderate_title_balanced |     0.3   |          0.556  |          0.7306 |    0.3876 |    0.5692 |       38.6  |       50.59 |            0.0267 |
| heavy_title_best        |     0.475 |          0.5489 |          0.6963 |    0.3796 |    0.5367 |       40.05 |       52.38 |            0.0267 |
| title_only_like         |     0.85  |          0.5506 |          0.6527 |    0.4138 |    0.5421 |       42.15 |       55.74 |            0.0267 |
