// Top "지금 슥" marquee ticker. Static demo content; replace with live feed later.
function renderTicker() {
  const items = [
    { t: "플랫폼 노동자 유급휴가·산재보험 보장법", c: "노동", s: "위원회" },
    { t: "청년 월세 지원 확대법", c: "주거", s: "발의" },
    { t: "중·고등학교 무상급식 전면 확대법", c: "교육", s: "위원회" },
    { t: "소상공인 카드 수수료 인하법", c: "경제", s: "본회의" },
    { t: "어린이 보행자 보호구역 강화법", c: "안전", s: "위원회" },
    { t: "기후 적응 도시계획 의무화법", c: "환경", s: "위원회" },
    { t: "반려동물 진료비 표준화법", c: "생활", s: "발의" },
    { t: "1인 가구 응급 의료 안전망법", c: "보건", s: "위원회" },
    { t: "노인 대중교통 연령 조정법", c: "복지", s: "위원회" },
    { t: "공공 무료 와이파이 의무법", c: "디지털", s: "발의" },
  ];
  const row = items.map(x => `
    <span class="ticker-item">
      <span class="ti-tag">${x.c}</span>
      <b>${x.t}</b>
      <span class="ti-sep"></span>
      <span>${x.s}</span>
    </span>
  `).join("");
  $("#tickerTrack").innerHTML = row + row;
}

