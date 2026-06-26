# 슥법 (SSK-Law) — Frontend

최신 법안을 시민의 언어로 빠르게 훑어보는 큐레이션 웹 서비스. 빌드 단계 없이 정적 파일로 바로 서빙할 수 있도록 분리된 구조입니다.

## 실행

빌드 도구는 필요 없습니다. 임의의 정적 서버에서 `dev/index.html`을 열면 됩니다.

```bash
# 예: python
cd dev && python3 -m http.server 5173

# 또는 npx
npx serve dev
```

자연어 검색은 페이지가 `window.claude.complete` API가 주입된 환경에서 동작합니다. 다른 환경에서는 자동으로 키워드 매칭 폴백으로 전환됩니다.

## 디렉토리

```
dev/
├── index.html              엔트리. 스타일·스크립트를 순서대로 로드
├── styles/
│   ├── tokens.css          디자인 토큰(컬러/타이포/라운드/모션 이징/키프레임)·리셋
│   ├── header.css          상단 바, 브랜드 마크, 네비
│   ├── ticker.css          "지금 슥" 마퀴 티커
│   ├── layout.css          main 컨테이너, 뷰 스위칭, 검색 행, 섹션 헤드, 푸터
│   ├── carousel.css        홈 캐러셀 + 피처 카드(pick) + 입체 호버
│   ├── filters.css         최신 페이지 분야 칩
│   ├── cards.css           최신 매거진 그리드 카드 + 3D tilt
│   ├── weekly.css          이번 주 인기 랭킹 행
│   ├── search-results.css  자연어 검색 결과 페이지
│   ├── modal.css           법안 상세 모달
│   └── responsive.css      980px 이하 가드
└── scripts/
    ├── data.js             CATEGORIES, STAGES, PICKS, BILLS, WEEKLY 등 정적 데이터
    ├── state.js            전역 헬퍼($, $$), activeCat/savedSet, ALL_BY_ID 인덱스
    ├── router.js           해시 라우터 (#/, #/latest, #/weekly, #/search?q=…)
    ├── modal.js            openModal(id)
    ├── card3d.js           bindCard3D / bindPick3D (마우스 위치 기반 입체 호버)
    ├── ticker.js           renderTicker
    ├── carousel.js         renderCarousel + 포인터·휠·키보드 스와이프
    ├── latest.js           renderGrid + renderFilters
    ├── weekly.js           renderWeekly
    ├── search.js           renderSearch + nlSearch (AI + 키워드 폴백)
    └── main.js             부트스트랩 (init, ⌘K, Enter 검색)
```

## 스크립트 의존 순서

`index.html`이 다음 순서로 `<script src>`를 로드합니다. 같은 순서로 번들러 entry를 구성하면 됩니다.

1. `data.js` — 다른 모든 모듈이 의존하는 상수
2. `state.js` — `$, $$, ALL_BY_ID`
3. `router.js` — `setRoute`는 아래 render\* 함수들을 참조
4. `modal.js` — 여러 페이지에서 호출
5. `card3d.js` — `bindCard3D`, `bindPick3D`
6. `ticker.js`
7. `carousel.js`
8. `latest.js`
9. `weekly.js`
10. `search.js`
11. `main.js` — `renderTicker()`, `bindCarousel()`, `setRoute(routeFromHash())` 호출

모든 스크립트는 ES 모듈이 아닌 평범한 전역으로 작성되어 있어, 그대로 정적 호스팅하거나 번들러(Vite/Webpack)에 점진적으로 옮길 수 있습니다.

## 데이터 모델

`scripts/data.js`의 `BILLS` 항목 한 건은 다음 모양입니다.

```js
{
  id: "b3",                          // 고유 id (ALL_BY_ID 키)
  span: "span-2" | "span-3" | "span-6",
  compact: true,                     // (옵션) 작은 카드 변형
  title: "어린이 보행자 보호구역 확대·처벌 강화법",
  cats: [{ label: "생활안전", k: "safety", accent: true }],
  proposedAt: "2026.05.03",          // YYYY.MM.DD
  proposer: "최○○ 의원 외 6인",
  stage: "proposed" | "committee" | "plenary" | "passed",
  summary: ["...", "..."],           // 2–3줄 요약 (불릿)
  impact: "전국 약 1.2만 개 …",      // 모달 '예상 영향'
  similar: [{ title, date, stage }], // 모달 '유사 법안'
}
```

`PICKS`는 홈 캐러셀용으로 `sentiment`(%), `comments`(수) 필드가 추가됩니다.
`WEEKLY` 항목은 `ref`로 위 `id`를 참조해 모달이 같은 데이터를 띄웁니다.

실제 백엔드 연동 시 이 모델 그대로 API 응답에 매핑하면 페이지를 그대로 재사용할 수 있습니다. 입법 단계 라벨은 `data.js` 상단의 `STAGES` 맵에서 정의됩니다.

## 디자인 토큰 메모

| 토큰 | 용도 |
|---|---|
| `--ease-suk` | `cubic-bezier(0.16, 1, 0.3, 1)` — 모든 "슥" 모션의 표준 이징 |
| `--accent` | 딥 슬레이트 블루 액센트 (oklch) |
| `--highlight` | 카드 호버 시 좌→우로 채워지는 액센트 그라데이션의 끝 |
| `--r-md / --r-lg / --r-xl` | 16 / 22 / 28px 라운드 |
| `--shadow-sm/md/lg` | 정적 그림자. 입체 호버 그림자는 `card3d.js`에서 동적으로 계산 |

`prefers-reduced-motion`을 존중합니다 (`tokens.css` 끝의 미디어 쿼리).

## 자연어 검색 동작

`scripts/search.js`의 `nlSearch(query)`가:
1. `data.js`의 모든 법안을 컴팩트 라인으로 직렬화해 프롬프트에 첨부
2. `window.claude.complete(prompt)` 호출 (Haiku, 1024 토큰)
3. 모델 응답에서 `{intro, ids[]}` JSON을 파싱
4. 실패 또는 빈 결과면 `keywordFallback`으로 자동 전환

자체 백엔드로 옮길 경우 `nlSearch`만 교체하면 됩니다 — UI/스크롤/타이핑 애니메이션은 그대로 유지.
