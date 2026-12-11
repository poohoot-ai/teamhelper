/**
 * UI 목업 전용 정적 데이터. 백엔드·DB 연동 없음.
 * 실제 구현 시 API 응답으로 교체한다.
 */

/** 생활 상태 (기획서 6.4: living / moved / deceased). 등록 해제(listed=false)는 별도로 관리한다. */
export type PetStatus = "living" | "moved" | "deceased";

/** 가족 공간당 보존 개체 포함 최대 등록 수 (FR-007) */
export const PET_LIMIT = 10;

export type Pet = {
  id: string;
  name: string;
  species: "dog" | "cat";
  breed: string;
  birth: string;
  sex: string;
  colorVar: string; // --pet-n
  emoji: string;
  status: PetStatus;
  listed: boolean; // false = 등록 해제(활성 목록에서 숨김, 기록·정원은 유지)
};

export const TODAY = "2026-12-10";

export const pets: Pet[] = [
  { id: "choco", name: "초코", species: "dog", breed: "말티푸", birth: "2023-04-02", sex: "수컷 · 중성화", colorVar: "var(--pet-1)", emoji: "🐶", status: "living", listed: true },
  { id: "nabi", name: "나비", species: "cat", breed: "코리안 숏헤어", birth: "2021-09-15", sex: "암컷 · 중성화", colorVar: "var(--pet-2)", emoji: "🐱", status: "living", listed: true },
  { id: "bori", name: "보리", species: "dog", breed: "진돗개 믹스", birth: "2010-06-20", sex: "수컷", colorVar: "var(--pet-3)", emoji: "🐕", status: "deceased", listed: true },
];

export const petById = (id: string) => pets.find((p) => p.id === id)!;

export const statusLabel: Record<PetStatus, string> = {
  living: "함께 생활 중",
  moved: "새 가족에게 갔어요",
  deceased: "무지개다리를 건넜어요",
};

export type Category = "walk" | "meal" | "play" | "grooming" | "daycare" | "vet" | "health" | "schedule";

export const categories: Record<Category, { label: string; color: string; icon: string }> = {
  walk: { label: "산책", color: "var(--cat-walk)", icon: "paw" },
  meal: { label: "식사·간식", color: "var(--cat-meal)", icon: "bowl" },
  play: { label: "놀이", color: "var(--cat-play)", icon: "ball" },
  grooming: { label: "미용", color: "var(--cat-grooming)", icon: "scissors" },
  daycare: { label: "유치원", color: "var(--cat-daycare)", icon: "house" },
  vet: { label: "병원", color: "var(--cat-vet)", icon: "stethoscope" },
  health: { label: "건강 측정", color: "var(--cat-health)", icon: "scale" },
  schedule: { label: "예정 일정", color: "var(--cat-schedule)", icon: "calendar" },
};

export type DateSource = "user" | "posting_default";

export type Photo = {
  id: string;
  date: string; // 실제 활동일 (사진에 표시하는 날짜)
  takenAt: string | null; // EXIF 촬영일 (참고값, 없으면 null = 촬영일 미확인)
  postedAt: string; // 게시일
  dateSource: DateSource; // 활동일 출처 (FR-027)
  activity: Category | null; // 연결된 확정 활동 유형
  petIds: string[];
  comment: string;
  tags: string[]; // 주제 태그 (활동 건수로 세지 않음)
  hue: number; // 플레이스홀더 그라데이션
  scene: string; // 플레이스홀더 이모지
};

export const photos: Photo[] = [
  { id: "p1", date: "2026-12-09", takenAt: "2026-12-09", postedAt: "2026-12-09", dateSource: "user", activity: "walk", petIds: ["choco"], comment: "첫눈 오는 날 산책, 코에 눈 묻힘", tags: ["첫눈", "코에눈"], hue: 205, scene: "❄️" },
  { id: "p2", date: "2026-12-08", takenAt: "2026-12-08", postedAt: "2026-12-08", dateSource: "posting_default", activity: null, petIds: ["choco", "nabi"], comment: "둘이 같이 낮잠 자는 기적", tags: ["낮잠"], hue: 32, scene: "💤" },
  { id: "p3", date: "2026-12-07", takenAt: null, postedAt: "2026-12-07", dateSource: "posting_default", activity: "play", petIds: ["nabi"], comment: "새 캣타워 정상 정복", tags: ["캣타워"], hue: 265, scene: "🏔️" },
  { id: "p4", date: "2026-12-05", takenAt: "2026-12-05", postedAt: "2026-12-06", dateSource: "user", activity: "grooming", petIds: ["choco"], comment: "미용하고 동그래짐", tags: ["동글동글"], hue: 320, scene: "✂️" },
  { id: "p5", date: "2026-12-03", takenAt: "2026-12-03", postedAt: "2026-12-03", dateSource: "posting_default", activity: "daycare", petIds: ["choco"], comment: "유치원 친구들이랑 공놀이", tags: ["친구만남", "공놀이"], hue: 140, scene: "⚽" },
  { id: "p6", date: "2026-12-01", takenAt: "2026-12-01", postedAt: "2026-12-01", dateSource: "posting_default", activity: null, petIds: ["nabi"], comment: "햇살 맛집 창가 자리", tags: ["일상"], hue: 45, scene: "☀️" },
  { id: "p7", date: "2026-11-28", takenAt: null, postedAt: "2026-11-28", dateSource: "posting_default", activity: null, petIds: ["choco", "nabi"], comment: "간식 앞에서는 사이좋음", tags: ["간식"], hue: 18, scene: "🍪" },
  { id: "p8", date: "2026-11-24", takenAt: "2026-11-24", postedAt: "2026-11-25", dateSource: "user", activity: "walk", petIds: ["choco"], comment: "한강 공원 단풍 산책", tags: ["한강공원", "단풍"], hue: 25, scene: "🍁" },
  { id: "p9", date: "2026-11-20", takenAt: "2026-11-20", postedAt: "2026-11-20", dateSource: "posting_default", activity: "play", petIds: ["nabi"], comment: "박스는 언제나 옳다", tags: ["박스"], hue: 35, scene: "📦" },
  { id: "p10", date: "2026-11-15", takenAt: "2026-11-15", postedAt: "2026-11-15", dateSource: "posting_default", activity: "vet", petIds: ["choco"], comment: "예방접종 잘 참았어요", tags: ["예방접종"], hue: 190, scene: "💉" },
  { id: "p11", date: "2019-05-04", takenAt: null, postedAt: "2026-11-10", dateSource: "user", activity: null, petIds: ["bori"], comment: "보리랑 처음 간 바다", tags: ["여행", "추억"], hue: 200, scene: "🌊" },
  { id: "p12", date: "2018-10-12", takenAt: null, postedAt: "2026-11-10", dateSource: "user", activity: null, petIds: ["bori"], comment: "마당에서 제일 좋아하던 자리", tags: ["추억"], hue: 90, scene: "🌿" },
];

export type CalEvent = {
  date: string;
  petIds: string[];
  category: Category;
  title: string;
  time?: string;
  planned?: boolean; // 미래 일정 (회차)
  repeat?: string; // 반복 규칙 표시 (FR-048)
};

/** 반복 일정 회차 상태 (FR-049) */
export type OccurrenceStatus = "planned" | "done" | "skipped";

export const events: CalEvent[] = [
  { date: "2026-12-01", petIds: ["choco"], category: "walk", title: "아침 산책 30분" },
  { date: "2026-12-02", petIds: ["choco"], category: "daycare", title: "유치원" },
  { date: "2026-12-03", petIds: ["choco"], category: "walk", title: "저녁 산책 40분" },
  { date: "2026-12-03", petIds: ["choco"], category: "play", title: "유치원 공놀이" },
  { date: "2026-12-05", petIds: ["choco"], category: "grooming", title: "전체 미용", time: "14:00" },
  { date: "2026-12-06", petIds: ["choco", "nabi"], category: "health", title: "체중 측정" },
  { date: "2026-12-07", petIds: ["nabi"], category: "play", title: "캣타워 놀이" },
  { date: "2026-12-08", petIds: ["choco"], category: "walk", title: "산책 25분" },
  { date: "2026-12-09", petIds: ["choco"], category: "walk", title: "첫눈 산책 50분" },
  { date: "2026-12-09", petIds: ["choco"], category: "daycare", title: "유치원" },
  { date: "2026-12-10", petIds: ["nabi"], category: "vet", title: "구강 검진", time: "16:30", planned: true },
  { date: "2026-12-15", petIds: ["choco"], category: "vet", title: "종합백신 3차", time: "11:00", planned: true },
  { date: "2026-12-16", petIds: ["choco"], category: "daycare", title: "유치원", planned: true, repeat: "매주 수요일" },
  { date: "2026-12-20", petIds: ["nabi"], category: "grooming", title: "발톱 정리", time: "15:00", planned: true },
  { date: "2026-12-23", petIds: ["choco"], category: "daycare", title: "유치원", planned: true, repeat: "매주 수요일" },
  { date: "2026-12-24", petIds: ["choco", "nabi"], category: "play", title: "크리스마스 사진 촬영", planned: true },
];

/** 측정 입력 출처 (FR-040): 직접 입력 / 진단서 추출 */
export type MeasureSource = "manual" | "document";
export const measureSourceLabel: Record<MeasureSource, string> = { manual: "직접 입력", document: "진단서 추출" };

export const weights: Record<string, { date: string; kg: number; source?: MeasureSource }[]> = {
  choco: [
    { date: "2026-07-05", kg: 3.6 },
    { date: "2026-08-02", kg: 3.8 },
    { date: "2026-09-06", kg: 3.9 },
    { date: "2026-10-04", kg: 4.0 },
    { date: "2026-11-08", kg: 4.1, source: "document" },
    { date: "2026-12-06", kg: 4.2 },
  ],
  nabi: [
    { date: "2026-07-05", kg: 4.5 },
    { date: "2026-08-02", kg: 4.6 },
    { date: "2026-09-06", kg: 4.5 },
    { date: "2026-10-04", kg: 4.7 },
    { date: "2026-11-08", kg: 4.7 },
    { date: "2026-12-06", kg: 4.8 },
  ],
};

export type VetRecord = {
  date: string;
  petId: string;
  hospital: string;
  kind: "진료" | "검사" | "처방" | "접종";
  summary: string;
  items: string[];
};

export const vetRecords: VetRecord[] = [
  { date: "2026-11-15", petId: "choco", hospital: "튼튼동물병원", kind: "접종", summary: "종합백신(DHPPL) 2차 접종", items: ["DHPPL 2차", "다음 접종 예정일 12/15"] },
  { date: "2026-10-21", petId: "choco", hospital: "튼튼동물병원", kind: "진료", summary: "귀 가려움으로 내원", items: ["외이도 세정", "귀 세정제 처방 (7일)"] },
  { date: "2026-09-02", petId: "nabi", hospital: "냥이사랑 고양이병원", kind: "검사", summary: "정기 건강검진", items: ["혈액검사", "복부 초음파"] },
  { date: "2026-06-11", petId: "choco", hospital: "튼튼동물병원", kind: "처방", summary: "심장사상충 예방약", items: ["넥스가드 스펙트라 6개월분"] },
];

/** 건강 프로필 (FR-039). null = 미기록 — "없음"과 구분한다. */
export const healthProfiles: Record<string, { neutered: string | null; allergy: string | null; conditions: string | null }> = {
  choco: { neutered: "중성화 완료", allergy: null, conditions: "없음 (2026-11 진료 기록 기준)" },
  nabi: { neutered: "중성화 완료", allergy: "닭고기 (보호자 확인)", conditions: null },
};

export const healthNotes = [
  { date: "2026-12-04", petId: "choco", type: "행동 변화", text: "산책 후 왼쪽 앞발을 자주 핥음. 이틀째 관찰 중.", linked: null as string | null },
  { date: "2026-10-21", petId: "choco", type: "수의사 소견", text: "귀 안쪽 붉은기. 목욕 후 귀를 잘 말려주기.", linked: "2026-10-21 진료" },
  { date: "2026-09-02", petId: "nabi", type: "보호자 메모", text: "검진 날 스트레스로 식사량 줄었다가 다음 날 회복.", linked: "2026-09-02 검사" },
];

export type Diary = {
  id: string;
  petId: string;
  title: string;
  from: string;
  to: string;
  topic: string | null; // 선택 주제 (예: 여행)
  pov: string;
  photoIds: string[]; // 다이어리 전용 사진 사본 (최대 1~2장)
  created: string;
};

export const diaries: Diary[] = [
  { id: "d1", petId: "choco", title: "초코의 첫눈 일주일", from: "2026-12-03", to: "2026-12-09", topic: null, pov: "보호자 시점", photoIds: ["p1", "p5"], created: "2026-12-09" },
  { id: "d2", petId: "nabi", title: "나비, 캣타워의 여왕이 되다", from: "2026-11-20", to: "2026-12-07", topic: "놀이", pov: "반려동물 시점", photoIds: ["p3", "p9"], created: "2026-12-08" },
  { id: "d3", petId: "choco", title: "단풍 산책 기록", from: "2026-11-01", to: "2026-11-30", topic: "산책", pov: "보호자 시점", photoIds: ["p8"], created: "2026-12-01" },
  { id: "d4", petId: "bori", title: "보리와 함께한 바다", from: "2019-05-01", to: "2019-05-06", topic: "여행", pov: "보호자 시점", photoIds: ["p11", "p12"], created: "2026-11-11" },
];

export const chatSessions = [
  { id: "c1", title: "첫눈 산책 사진 등록", date: "2026-12-09", group: "오늘" },
  { id: "c2", title: "지난주 여행 일지 만들기", date: "2026-12-09", group: "오늘" },
  { id: "c3", title: "나비 구강 검진 일정 등록", date: "2026-12-08", group: "이번 주" },
  { id: "c4", title: "음성으로 저녁 산책 기록", date: "2026-12-07", group: "이번 주" },
  { id: "c5", title: "체중 4.2kg 기록", date: "2026-12-06", group: "이번 주" },
  { id: "c6", title: "튼튼동물병원 진단서 정리", date: "2026-11-15", group: "지난달" },
];

/** 가족 구성원은 모두 동등한 권한을 가진다 (FR-005, FR-006). */
export const family = [
  { id: "u1", name: "김보호", email: "me@example.com", me: true, joined: "2026-10-01" },
  { id: "u2", name: "엄마", email: "mom@example.com", me: false, joined: "2026-10-02" },
  { id: "u3", name: "동생", email: "sis@example.com", me: false, joined: "2026-11-14" },
];

export const pendingInvites = [{ email: "dad@example.com", sent: "2026-12-08" }];

/** 구성원 내보내기 요청: 대상자 본인이 인앱 알림에서 승인해야만 완료 (FR-005) */
export type RemovalRequest = { id: string; requester: string; target: string; requested: string; status: "pending" | "approved" | "rejected" | "cancelled" };
export const removalRequests: RemovalRequest[] = [{ id: "r1", requester: "u1", target: "u3", requested: "2026-12-09", status: "pending" }];

/** 인앱 알림 (FR-055, NFR-032) */
export type AppNotification = {
  id: string;
  kind: "schedule" | "removal_request" | "system";
  title: string;
  body: string;
  at: string;
  read: boolean;
};
export const notifications: AppNotification[] = [
  { id: "n1", kind: "removal_request", title: "가족 내보내기 승인 요청", body: "엄마님이 나를 가족 공간에서 내보내기를 요청했어요. 승인하기 전까지 지금처럼 이용할 수 있어요.", at: "2026-12-10 09:12", read: false },
  { id: "n2", kind: "schedule", title: "오늘 16:30 나비 구강 검진", body: "냥이사랑 고양이병원 · 1시간 전에 다시 알려드릴게요.", at: "2026-12-10 08:00", read: false },
  { id: "n3", kind: "schedule", title: "초코 유치원 (매주 수요일)", body: "12월 9일 회차를 완료로 표시했어요.", at: "2026-12-09 18:40", read: true },
];

export const weeklyStats = {
  week: [
    { cat: "walk" as Category, count: 6 },
    { cat: "daycare" as Category, count: 2 },
    { cat: "play" as Category, count: 3 },
    { cat: "grooming" as Category, count: 1 },
    { cat: "vet" as Category, count: 0 },
  ],
  month: [
    { cat: "walk" as Category, count: 24 },
    { cat: "daycare" as Category, count: 8 },
    { cat: "play" as Category, count: 11 },
    { cat: "grooming" as Category, count: 2 },
    { cat: "vet" as Category, count: 2 },
  ],
};

/** 개체별 참여 횟수 (FR-054): 함께한 활동은 전체 1건, 개체별로 각 1회 */
export const perPetStats = {
  week: { total: 12, shared: 2, byPet: { choco: 11, nabi: 3 } as Record<string, number> },
  month: { total: 47, shared: 6, byPet: { choco: 41, nabi: 12 } as Record<string, number> },
};

/** 기록이 하나도 없는 날 수 (FR-052: "활동 없음"으로 단정하지 않음) */
export const noRecordDays = { week: 1, month: 6 };

export const walkTrend = [
  { label: "11/9주", choco: 5, nabi: 0 },
  { label: "11/16주", choco: 6, nabi: 0 },
  { label: "11/23주", choco: 4, nabi: 0 },
  { label: "11/30주", choco: 7, nabi: 0 },
  { label: "12/7주", choco: 6, nabi: 0 },
];

export function fmtDate(d: string, withYear = false) {
  const [y, m, day] = d.split("-").map(Number);
  const wd = "일월화수목금토"[new Date(y, m - 1, day).getDay()];
  return `${withYear ? `${y}년 ` : ""}${m}월 ${day}일 (${wd})`;
}

export function age(birth: string) {
  const [y, m] = birth.split("-").map(Number);
  const months = (2026 - y) * 12 + (12 - m);
  return months >= 12 ? `${Math.floor(months / 12)}살` : `${months}개월`;
}
