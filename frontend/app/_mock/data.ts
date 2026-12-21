/**
 * UI 목업 전용 정적 데이터. 백엔드·DB 연동 없음.
 * 실제 구현 시 API 응답으로 교체한다. 요구사항 ID는 기획서 v3.0.6 기준이며, 화면에는 P0·P1 기능만 담는다.
 */

export const TODAY = "2026-12-10";

/* ---------- 반려동물: 계정당 한 마리 (FR-004, FR-010) ---------- */

export type AgeUnit = "year" | "month";

export type Pet = {
  name: string;
  species: "dog" | "cat";
  age: number; // 입력한 나이 수치
  ageUnit: AgeUnit; // 세 / 개월
  ageBaseDate: string; // 나이 입력 기준일 (추정 나이 계산용)
  birth: string | null; // 생년월일 (선택)
  adoption: string | null; // 입양일 (선택). P1 기념일 알림에만 쓴다
};

export const initialPet: Pet = {
  name: "초코",
  species: "dog",
  age: 3,
  ageUnit: "year",
  ageBaseDate: "2026-10-01",
  birth: "2023-04-02",
  adoption: "2023-12-10",
};

export const speciesLabel = { dog: "강아지", cat: "고양이" } as const;
export const speciesEmoji = { dog: "🐶", cat: "🐱" } as const;
export const ageUnitLabel: Record<AgeUnit, string> = { year: "세", month: "개월" };

/**
 * 기준일부터 TODAY까지 지난 개월 수. 기준일의 날짜가 없는 달(예: 31일 → 2월)은
 * 그 달 말일에 한 달이 지난 것으로 본다 (기획서 3.2).
 */
export function monthsSince(from: string) {
  const [y, m, d] = from.split("-").map(Number);
  const [ty, tm, td] = TODAY.split("-").map(Number);
  const lastDay = new Date(ty, tm, 0).getDate();
  return (ty - y) * 12 + (tm - m) - (td < Math.min(d, lastDay) ? 1 : 0);
}

/** 지금 나이(개월). 생년월일이 있으면 생일 기준, 없으면 입력한 나이 + 기준일 이후 지난 개월 */
export function ageMonths(pet: Pet) {
  if (pet.birth) return monthsSince(pet.birth);
  return pet.age * (pet.ageUnit === "year" ? 12 : 1) + monthsSince(pet.ageBaseDate);
}

/** 나이 표시: 0~11개월은 `N개월`, 12개월부터는 `N살`. 생년월일이 없으면 앞에 `약`을 붙인다 (FR-010) */
export function ageText(pet: Pet) {
  const months = ageMonths(pet);
  const text = months >= 12 ? `${Math.floor(months / 12)}살` : `${months}개월`;
  return pet.birth ? text : `약 ${text}`;
}

/* ---------- 활동·일정 ---------- */

/** 활동으로 세는 것은 산책·병원·미용 3종이다 (FR-069) */
export type ActivityType = "walk" | "grooming" | "vet";
/** 일정 카테고리 11종 (기획서 7.2) */
export type Category = ActivityType | "medicine" | "vaccine" | "hygiene" | "exercise" | "care" | "education" | "outing" | "etc";

export const activityTypes: ActivityType[] = ["walk", "vet", "grooming"];

/** 테마 토큰이 부족해 일부 색은 기존 토큰을 재사용한다 */
export const categories: Record<Category, { label: string; color: string; icon: string }> = {
  vet: { label: "병원", color: "var(--cat-vet)", icon: "stethoscope" },
  medicine: { label: "투약", color: "var(--cat-health)", icon: "heart" },
  vaccine: { label: "접종", color: "var(--cat-schedule)", icon: "shield" },
  grooming: { label: "미용", color: "var(--cat-grooming)", icon: "scissors" },
  hygiene: { label: "위생", color: "var(--cat-play)", icon: "sparkle" },
  walk: { label: "산책", color: "var(--cat-walk)", icon: "paw" },
  exercise: { label: "운동", color: "var(--cat-meal)", icon: "ball" },
  care: { label: "돌봄", color: "var(--cat-daycare)", icon: "house" },
  education: { label: "교육", color: "var(--color-warning)", icon: "book" },
  outing: { label: "외출", color: "var(--color-memorial)", icon: "star" },
  etc: { label: "기타", color: "var(--color-text-muted)", icon: "calendar" },
};

/** 산책 일정은 등록·표시만 하고 도래 알림을 보내지 않는다 (FR-065, FR-070) */
export const hasReminder = (c: Category) => c !== "walk";

export type DateSource = "user" | "posting_default";

/**
 * 확정 활동. 챗봇에 글·음성 전사문으로 남긴 기록, 그리고 승인한 진료 문서의 병원 방문이 활동이 된다 (FR-042, FR-057).
 * 같은 방문의 글과 진료 문서는 활동 하나에 연결해 한 번만 센다.
 */
export type Activity = {
  id: string;
  date: string;
  category: ActivityType;
  title: string;
  slot: string | null; // 시간대. null = 미입력 (FR-044)
  source: "text" | "voice" | "document";
};

export const activitySourceLabel: Record<Activity["source"], string> = { text: "글 입력", voice: "음성 입력", document: "진료 문서 승인" };

export const activities: Activity[] = [
  { id: "a1", date: "2026-12-09", category: "walk", title: "첫눈 산책 50분", slot: null, source: "text" },
  { id: "a2", date: "2026-12-08", category: "walk", title: "동네 산책 25분", slot: "오후", source: "voice" },
  { id: "a3", date: "2026-12-06", category: "walk", title: "속초 모래사장 산책", slot: "아침", source: "text" },
  { id: "a4", date: "2026-12-05", category: "walk", title: "속초 겨울 바다 산책", slot: "오후", source: "text" },
  { id: "a5", date: "2026-12-03", category: "grooming", title: "전체 미용", slot: "오후", source: "text" },
  { id: "a6", date: "2026-12-01", category: "walk", title: "아침 산책 30분", slot: "아침", source: "text" },
  { id: "a7", date: "2026-12-01", category: "walk", title: "저녁 산책 20분", slot: "저녁", source: "voice" },
  { id: "a8", date: "2026-11-28", category: "walk", title: "동네 산책 30분", slot: null, source: "text" },
  { id: "a9", date: "2026-11-24", category: "walk", title: "한강공원 단풍 산책", slot: "오후", source: "text" },
  { id: "a10", date: "2026-11-15", category: "vet", title: "튼튼동물병원 다녀옴", slot: "아침", source: "text" },
  { id: "a11", date: "2026-11-14", category: "walk", title: "공원 산책 40분", slot: "저녁", source: "text" },
  { id: "a12", date: "2026-11-10", category: "grooming", title: "발 털 정리", slot: null, source: "text" },
  { id: "a13", date: "2026-07-19", category: "walk", title: "여름밤 산책", slot: "저녁", source: "text" },
  { id: "a14", date: "2025-08-03", category: "walk", title: "바닷가 산책", slot: "오후", source: "text" },
  { id: "a15", date: "2025-07-12", category: "walk", title: "계곡 옆길 산책", slot: "아침", source: "text" },
  { id: "a16", date: "2026-10-21", category: "vet", title: "튼튼동물병원 진료", slot: null, source: "document" },
  { id: "a17", date: "2026-06-11", category: "vet", title: "튼튼동물병원 건강검진", slot: null, source: "document" },
];

/** 반복 일정 회차 상태 (FR-066, FR-067) */
export type OccurrenceStatus = "planned" | "done" | "skipped";

export type Schedule = {
  id: string;
  date: string;
  category: Category;
  title: string;
  time: string | null;
  repeat?: string;
  status?: OccurrenceStatus;
  activityId?: string; // 완료 회차에 연결한 기존 활동
};

export const schedules: Schedule[] = [
  { id: "s8", date: "2026-11-10", category: "medicine", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일", status: "done" },
  { id: "s10", date: "2026-11-30", category: "hygiene", title: "귀 청소", time: "19:00", repeat: "매월 31일", status: "done" },
  { id: "s0", date: "2026-12-03", category: "grooming", title: "전체 미용 예약", time: "14:00", status: "done", activityId: "a5" },
  { id: "s1", date: "2026-12-10", category: "medicine", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일" },
  { id: "s2", date: "2026-12-12", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s3", date: "2026-12-15", category: "vaccine", title: "종합백신 3차", time: "11:00" },
  { id: "s4", date: "2026-12-19", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s5", date: "2026-12-20", category: "hygiene", title: "발톱 정리", time: "15:00" },
  { id: "s6", date: "2026-12-26", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s9", date: "2026-12-31", category: "hygiene", title: "귀 청소", time: "19:00", repeat: "매월 31일" },
  { id: "s7", date: "2027-01-10", category: "medicine", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일" },
];

/* ---------- 통합 피드 (FR-028~FR-046) ---------- */

export type Photo = {
  id: string;
  label: string; // 플레이스홀더 설명 (대체 텍스트)
  takenAt: string | null; // 촬영일 (참고값). null = 확인 안 됨
  takenSource?: "user"; // 보호자가 직접 입력한 촬영일. 없으면 사진 정보(EXIF)에서 읽은 값 (P1, FR-039)
  hue: number; // 플레이스홀더 그라데이션
  scene: string; // 플레이스홀더 이모지
};

/** 한 번에 올릴 수 있는 사진 수와 내부 검수 단위 (FR-035) */
export const MAX_PHOTOS = 10;
export const CHECK_UNIT = 2;

/** 피드 게시물: 사진 0~10장. 사진이 없으면 본문이 있어야 한다 (FR-028) */
export type Post = {
  id: string;
  date: string; // 활동일 (화면에 표시하는 날짜)
  postedAt: string; // 게시일
  dateSource: DateSource; // 활동일 출처 (FR-032)
  activityId: string | null; // 연결된 활동. 게시물 여러 개가 한 활동에 연결될 수 있고 횟수는 1회다 (FR-046)
  text: string; // 빈 문자열 = 설명 없이 사진만 등록
  tags: string[]; // 주제 태그 (활동 건수로 세지 않음)
  photos: Photo[];
};

const shots = (prefix: string, takenAt: string | null, list: [label: string, scene: string, hue: number][]): Photo[] =>
  list.map(([label, scene, hue], i) => ({ id: `${prefix}-${i + 1}`, label, scene, hue, takenAt }));

export const initialPosts: Post[] = [
  { id: "f1", date: "2026-12-09", postedAt: "2026-12-09", dateSource: "posting_default", activityId: "a1", text: "첫눈 오는 날 산책! 코에 눈 묻힘 ㅋㅋ 50분 정도 걸었어", tags: ["첫눈", "눈"], photos: shots("p1", "2026-12-09", [["첫눈 산책", "❄️", 205], ["눈사람 옆", "⛄", 215]]) },
  { id: "f2", date: "2026-12-09", postedAt: "2026-12-09", dateSource: "posting_default", activityId: "a1", text: "산책 끝나고 따뜻한 물로 발 씻기", tags: ["발씻기"], photos: shots("p2", "2026-12-09", [["발 씻는 중", "🛁", 185]]) },
  { id: "f3", date: "2026-12-08", postedAt: "2026-12-08", dateSource: "posting_default", activityId: "a2", text: "오후에 동네를 25분 걸었어. 골목에서 만난 고양이를 한참 쳐다봤다.", tags: ["동네"], photos: [] },
  { id: "f4", date: "2026-12-07", postedAt: "2026-12-07", dateSource: "posting_default", activityId: null, text: "", tags: [], photos: shots("p4", "2026-12-06", [["설명 없는 사진", "📷", 265]]) },
  { id: "f5", date: "2026-12-06", postedAt: "2026-12-07", dateSource: "user", activityId: "a3", text: "숙소 앞 모래사장에서 아침 산책", tags: ["여행", "모래사장"], photos: shots("p5", "2026-12-06", [["모래사장", "🏖️", 40], ["조개 발견", "🐚", 28], ["발자국", "🐾", 48]]) },
  { id: "f6", date: "2026-12-05", postedAt: "2026-12-07", dateSource: "user", activityId: "a4", text: "속초 겨울 바다. 파도가 올 때마다 뒤로 물러났다가 다시 다가갔다.", tags: ["여행", "바다"], photos: shots("p6", "2026-12-05", [["겨울 바다", "🌊", 195], ["파도 앞", "🌊", 205], ["갈매기", "🕊️", 212], ["등대", "🗼", 8], ["바닷가 벤치", "🪑", 30], ["바람 부는 날", "💨", 180], ["방파제", "🪨", 220], ["배 구경", "⛵", 200], ["해 질 무렵", "🌅", 18], ["돌아가는 길", "🚗", 255]]) },
  { id: "f7", date: "2026-12-03", postedAt: "2026-12-03", dateSource: "posting_default", activityId: "a5", text: "미용하고 동그래짐", tags: ["동글동글"], photos: shots("p7", "2026-12-03", [["미용 전", "✂️", 330], ["미용 후", "🎀", 318]]) },
  { id: "f8", date: "2026-11-28", postedAt: "2026-11-28", dateSource: "posting_default", activityId: null, text: "간식 앞에서는 얌전해요", tags: ["간식"], photos: shots("p8", null, [["간식 기다리기", "🍪", 18]]) },
  { id: "f9", date: "2026-11-24", postedAt: "2026-11-25", dateSource: "user", activityId: "a9", text: "한강공원 단풍 산책", tags: ["한강공원", "단풍"], photos: shots("p9", "2026-11-24", [["단풍길", "🍁", 25], ["낙엽 더미", "🍂", 34], ["강가", "🌉", 210]]) },
  { id: "f10", date: "2026-11-15", postedAt: "2026-11-15", dateSource: "posting_default", activityId: "a10", text: "예방접종 잘 참았어요", tags: ["예방접종"], photos: shots("p10", "2026-11-15", [["접종 마치고", "💉", 190]]) },
  { id: "f11", date: "2026-11-14", postedAt: "2026-11-14", dateSource: "posting_default", activityId: "a11", text: "저녁에 공원을 40분 걸었다.", tags: ["공원"], photos: [] },
  { id: "f12", date: "2026-07-19", postedAt: "2026-07-19", dateSource: "posting_default", activityId: "a13", text: "해 지고 나서 여름밤 산책", tags: ["여름밤"], photos: shots("p12", "2026-07-19", [["여름밤", "🌙", 235]]) },
  { id: "f13", date: "2025-08-16", postedAt: "2026-10-01", dateSource: "user", activityId: null, text: "선풍기 앞자리 차지", tags: ["집"], photos: shots("p13", null, [["선풍기 앞", "🌀", 170]]) },
  { id: "f14", date: "2025-08-03", postedAt: "2026-10-01", dateSource: "user", activityId: "a14", text: "초코가 처음 본 바다", tags: ["여행", "바다"], photos: shots("p14", null, [["처음 본 바다", "🌊", 200], ["모래 놀이", "🏖️", 42]]) },
  { id: "f15", date: "2025-07-12", postedAt: "2026-10-01", dateSource: "user", activityId: "a15", text: "계곡 물소리 들으며 걷기", tags: ["여행", "계곡"], photos: shots("p15", null, [["계곡 옆길", "🏞️", 140]]) },
];

/** 챗봇에서 상황이 섞인 사진 10장을 올리는 예시 (공원 6장 + 병원 4장, FR-036) */
export const mixedPhotos: Photo[] = shots("mix", "2026-12-10", [
  ["공원 입구", "🌳", 120], ["잔디밭", "🌱", 105], ["공놀이", "🎾", 70], ["벤치 휴식", "🪑", 32], ["친구 만남", "🐕", 45],
  ["간식 시간", "🍪", 18], ["건물 앞", "🏢", 225], ["대기실", "🏥", 200], ["진료대 위", "🩺", 188], ["나오는 길", "🚪", 260],
]);

/* ---------- 일회성 앨범 (P1 잠정, FR-058~FR-063) ---------- */

export type AlbumPage = { id: string; date: string; photos: Photo[]; text: string };
export type Album = {
  id: string;
  title: string;
  from: string;
  to: string;
  topic: string | null;
  pages: AlbumPage[];
  /** review = 검토 중(승인 전). 완료 후 24시간만 임시 보관하고 목록은 제공하지 않는다 */
  status: "review" | "processing" | "failed" | "done" | "expired";
  expiresAt: string | null;
};

/** 확정된 피드 게시물에서 고른 사진과 사용자가 쓴 글만으로 앨범 쪽을 만든다 (FR-059) */
export function albumPages(posts: Post[], photoIds: string[]): AlbumPage[] {
  return posts
    .map((p) => ({ id: p.id, date: p.date, text: p.text, photos: p.photos.filter((x) => photoIds.includes(x.id)) }))
    .filter((p) => p.photos.length > 0)
    .sort((a, b) => a.date.localeCompare(b.date));
}

export const initialAlbums: Album[] = [
  {
    id: "al1",
    title: "초코와 속초 여행",
    from: "2026-12-05",
    to: "2026-12-06",
    topic: "여행",
    pages: albumPages(initialPosts, ["p5-1", "p5-2", "p5-3", "p6-1", "p6-3", "p6-9"]),
    status: "done",
    expiresAt: "2026-12-10 20:21",
  },
  { id: "al0", title: "단풍 산책", from: "2026-11-01", to: "2026-11-30", topic: "산책", pages: [], status: "expired", expiresAt: "2026-12-02 19:10" },
];

/* ---------- 건강 ---------- */

/** 몸무게 입력 출처 (FR-050) */
export type MeasureSource = "chat" | "document" | "manual";
export const measureSourceLabel: Record<MeasureSource, string> = { chat: "챗봇 입력", document: "진료 문서 추출", manual: "직접 입력" };

export type Weight = { id: string; date: string; kg: number; source: MeasureSource };
export const weights: Weight[] = [
  { id: "w1", date: "2026-07-05", kg: 3.6, source: "chat" },
  { id: "w2", date: "2026-08-02", kg: 3.8, source: "chat" },
  { id: "w3", date: "2026-09-06", kg: 3.9, source: "chat" },
  { id: "w4", date: "2026-10-04", kg: 4.0, source: "chat" },
  { id: "w5", date: "2026-11-15", kg: 4.1, source: "document" },
  { id: "w6", date: "2026-12-09", kg: 4.2, source: "chat" },
];

/**
 * 진료 이력: 보호자가 승인한 진단서·검사결과지·처방전에서만 만든다 (FR-052).
 * 승인하면 같은 방문의 병원 활동에 연결하고, 없으면 병원 활동을 1건 만든다 (FR-057). 통계는 활동 기준으로 센다.
 */
export type MedicalVisit = {
  id: string;
  date: string;
  hospital: string;
  kind: "진료" | "검사" | "처방" | "접종";
  summary: string;
  items: string[];
  source: "document" | "manual"; // 문서에서 읽은 값인지, 전송을 보류해 직접 입력한 값인지 (FR-048, NFR-014)
  activityId: string; // 같은 실제 방문의 병원 활동
};
export const medicalVisits: MedicalVisit[] = [
  { id: "m1", date: "2026-11-15", hospital: "튼튼동물병원", kind: "접종", summary: "종합백신(DHPPL) 2차 접종", items: ["DHPPL 2차", "몸무게 4.1kg", "다음 접종 예정일 12/15"], source: "document", activityId: "a10" },
  { id: "m2", date: "2026-10-21", hospital: "튼튼동물병원", kind: "진료", summary: "귀 가려움으로 내원", items: ["외이도 세정", "귀 세정제 처방 (7일)"], source: "manual", activityId: "a16" },
  { id: "m3", date: "2026-06-11", hospital: "튼튼동물병원", kind: "검사", summary: "정기 건강검진", items: ["혈액검사", "심장사상충 검사"], source: "document", activityId: "a17" },
];

/** 건강 프로필 (FR-049). 빈 문자열 = 미기록. "없음"과 구분한다. */
export type HealthProfile = { neutered: string; allergy: string; conditions: string };
export const healthProfile: HealthProfile = { neutered: "중성화 완료", allergy: "", conditions: "없음 (보호자 확인)" };

/** 건강 메모: 챗봇에 말한 증상·투약 등 보호자 진술 (FR-047, FR-053) */
export type HealthNote = { id: string; date: string; type: "증상" | "투약"; text: string; visitId: string | null };
export const healthNotes: HealthNote[] = [
  { id: "h1", date: "2026-12-09", type: "증상", text: "산책 다녀와서 기침을 두 번 했어요.", visitId: null },
  { id: "h2", date: "2026-11-10", type: "투약", text: "저녁에 심장사상충 예방약을 먹였어요.", visitId: null },
  { id: "h3", date: "2026-10-21", type: "증상", text: "며칠 전부터 귀를 자주 긁어요.", visitId: "m2" },
];

/* ---------- 챗봇 대화 ---------- */

export const chatSessions = [
  { id: "c8", title: "공원·병원 사진 10장 정리", date: "2026-12-10", group: "오늘" },
  { id: "c2", title: "작년 여름 사진 찾기", date: "2026-12-10", group: "오늘" },
  { id: "c1", title: "첫눈 산책 기록", date: "2026-12-09", group: "이번 주" },
  { id: "c7", title: "슬개골 탈구가 뭔지 질문", date: "2026-12-09", group: "이번 주" },
  { id: "c4", title: "포도 먹어도 되는지 질문", date: "2026-12-08", group: "이번 주" },
  { id: "c5", title: "종합백신 일정 등록", date: "2026-12-07", group: "이번 주" },
  { id: "c6", title: "튼튼동물병원 진단서 정리", date: "2026-11-15", group: "지난달" },
];

/* ---------- 알림 (FR-070, FR-071, FR-072) ---------- */

/** 이메일 발송 상태. none = 확인된 알림용 이메일이 없거나 수신을 꺼서 앱 안에서만 알림 */
export type MailStatus = "sent" | "failed" | "none";
export type AppNotification = {
  id: string;
  title: string;
  body: string;
  at: string;
  read: boolean;
  mail: MailStatus;
  href: string; // 관련 항목
  expired?: boolean; // 보관 기간이 지난 앨범 (FR-063)
  p1?: boolean; // P1 알림 유형 (기념일·앨범 완료·미접속)
};

/** 받은 알림은 30일 동안 보관하고 자동으로 지운다 (기획서 7.3) */
export const NOTIFICATION_DAYS = 30;

/** 일정 알림은 그날 오전 6시(KST)에 만든다. 앱 안에서는 일정 내용을 보여주고, 이메일에는 비민감 유형명이나 범용 문구만 넣는다 */
export const notifications: AppNotification[] = [
  { id: "n4", title: "오늘은 초코가 가족이 된 날이에요", body: "입양 3주년이에요. 함께한 날을 기록으로 남겨 보세요.", at: "2026-12-10 06:00", read: false, mail: "sent", href: "/account/pets", p1: true },
  { id: "n1", title: "오늘 초코 심장사상충 예방약 먹는 날이에요", body: "20:00 심장사상충 예방약 · 매월 10일 반복", at: "2026-12-10 06:00", read: false, mail: "sent", href: "/calendar?date=2026-12-10&item=s1" },
  { id: "n5", title: "요청한 앨범이 준비됐어요", body: "“초코와 속초 여행” · 12월 10일 20:21까지 내려받을 수 있어요.", at: "2026-12-09 20:21", read: true, mail: "none", href: "/feed/album/al1", p1: true },
  { id: "n2", title: "오늘 초코 미용하는 날이에요! 잊지 않으셨죠?", body: "14:00 전체 미용 예약", at: "2026-12-03 06:00", read: false, mail: "failed", href: "/calendar?date=2026-12-03&item=s0" },
  { id: "n6", title: "요청한 앨범이 준비됐어요", body: "“단풍 산책” · 보관 기간 24시간이 지났어요.", at: "2026-12-01 19:10", read: true, mail: "none", href: "/feed/album/al0", p1: true, expired: true },
  { id: "n3", title: "오늘 초코 귀 청소하는 날이에요", body: "19:00 귀 청소 · 매월 31일 반복 (31일이 없는 달은 말일)", at: "2026-11-30 06:00", read: true, mail: "sent", href: "/calendar?date=2026-11-30&item=s10" },
];

/* ---------- 계정: 구글·카카오 간편로그인 전용 (FR-001~FR-007) ---------- */

export type Provider = "kakao" | "google";
export const providers: Provider[] = ["kakao", "google"];
export const providerLabel: Record<Provider, string> = { kakao: "카카오", google: "구글" };

/** 크럼비 계정 하나에는 가입할 때 쓴 소셜 로그인 하나만 있다. 다른 로그인 수단 연결·계정 병합은 없다 */
export type Account = {
  provider: Provider;
  providerEmail: string | null; // 공급자가 알려준 이메일. 제공하지 않으면 없다. 계정을 합치는 데 쓰지 않는다
};

/** 알림용 이메일. 로그인과 별개이며 수신 확인을 마쳐야 발송한다 (FR-007, FR-070) */
export type NotifyEmail = { address: string; verified: boolean; enabled: boolean };

export const initialAccount: Account = { provider: "kakao", providerEmail: "me@example.com" };
export const initialNotifyEmail: NotifyEmail = { address: "me@example.com", verified: true, enabled: true };

/* ---------- 공통 함수 ---------- */

/** 목록 항목에서 상세로 이동하는 주소 (FR-017) */
export const postHref = (id: string) => `/feed?post=${id}`;
export const calendarHref = (item: { id: string; date: string }) => `/calendar?date=${item.date}&item=${item.id}`;

export function toDate(d: string) {
  const [y, m, day] = d.split("-").map(Number);
  return new Date(y, m - 1, day);
}

export function toIso(d: Date) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function fmtDate(d: string, withYear = false) {
  const date = toDate(d);
  const wd = "일월화수목금토"[date.getDay()];
  return `${withYear ? `${date.getFullYear()}년 ` : ""}${date.getMonth() + 1}월 ${date.getDate()}일 (${wd})`;
}

/** 12.9 형태의 짧은 날짜 */
export const shortDate = (d: string) => `${Number(d.slice(5, 7))}.${Number(d.slice(8, 10))}`;

export type SearchParams = Promise<{ [key: string]: string | string[] | undefined }>;
/** 같은 이름의 쿼리가 여러 개면 첫 값만 쓴다 */
export const firstParam = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v);
