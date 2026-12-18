/**
 * UI 목업 전용 정적 데이터. 백엔드·DB 연동 없음.
 * 실제 구현 시 API 응답으로 교체한다. 요구사항 ID는 기획서 v2.9 기준이며, 화면에는 P0·P1 기능만 담는다.
 */

export const TODAY = "2026-12-10";

/* ---------- 반려동물: 계정당 한 마리 (FR-004, FR-008) ---------- */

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
 * 그 달 말일에 한 달이 지난 것으로 본다 (기획서 1.2).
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

/** 나이 표시: 0~11개월은 `N개월`, 12개월부터는 `N살`. 생년월일이 없으면 앞에 `약`을 붙인다 (FR-008) */
export function ageText(pet: Pet) {
  const months = ageMonths(pet);
  const text = months >= 12 ? `${Math.floor(months / 12)}살` : `${months}개월`;
  return pet.birth ? text : `약 ${text}`;
}

/* ---------- 활동·일정 ---------- */

/** 활동은 산책·병원·미용 3종 (FR-050). health는 건강 메모·몸무게·투약 일정 표시에만 쓰고 통계에 넣지 않는다. */
export type ActivityType = "walk" | "grooming" | "vet";
export type Category = ActivityType | "health";

export const activityTypes: ActivityType[] = ["walk", "vet", "grooming"];

export const categories: Record<Category, { label: string; color: string; icon: string }> = {
  walk: { label: "산책", color: "var(--cat-walk)", icon: "paw" },
  vet: { label: "병원", color: "var(--cat-vet)", icon: "stethoscope" },
  grooming: { label: "미용", color: "var(--cat-grooming)", icon: "scissors" },
  health: { label: "건강", color: "var(--cat-health)", icon: "scale" },
};

export type DateSource = "user" | "posting_default";

/**
 * 확정 활동. 챗봇에 글·음성 전사문으로 남긴 기록, 그리고 승인한 진료 문서의 병원 방문이 활동이 된다 (FR-024, FR-056).
 * 같은 방문의 글과 진료 문서는 활동 하나에 연결해 한 번만 센다.
 */
export type Activity = {
  id: string;
  date: string;
  category: ActivityType;
  title: string;
  slot: string | null; // 시간대. null = 미입력 (FR-026)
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
  { id: "a12", date: "2026-11-10", category: "grooming", title: "발톱 정리", slot: null, source: "text" },
  { id: "a13", date: "2026-07-19", category: "walk", title: "여름밤 산책", slot: "저녁", source: "text" },
  { id: "a14", date: "2025-08-03", category: "walk", title: "바닷가 산책", slot: "오후", source: "text" },
  { id: "a15", date: "2025-07-12", category: "walk", title: "계곡 옆길 산책", slot: "아침", source: "text" },
  { id: "a16", date: "2026-10-21", category: "vet", title: "튼튼동물병원 진료", slot: null, source: "document" },
  { id: "a17", date: "2026-06-11", category: "vet", title: "튼튼동물병원 건강검진", slot: null, source: "document" },
];

/** 반복 일정 회차 상태 (FR-047, FR-048) */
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
  { id: "s8", date: "2026-11-10", category: "health", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일", status: "done" },
  { id: "s0", date: "2026-12-03", category: "grooming", title: "전체 미용 예약", time: "14:00", status: "done", activityId: "a5" },
  { id: "s1", date: "2026-12-10", category: "health", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일" },
  { id: "s2", date: "2026-12-12", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s3", date: "2026-12-15", category: "vet", title: "종합백신 3차", time: "11:00" },
  { id: "s4", date: "2026-12-19", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s5", date: "2026-12-20", category: "grooming", title: "발톱 정리", time: "15:00" },
  { id: "s6", date: "2026-12-26", category: "walk", title: "산책 모임", time: "10:00", repeat: "매주 토요일" },
  { id: "s7", date: "2027-01-10", category: "health", title: "심장사상충 예방약", time: "20:00", repeat: "매월 10일" },
];

/* ---------- 사진 ---------- */

export type Photo = {
  id: string;
  date: string; // 활동일 (화면에 표시하는 날짜)
  takenAt: string | null; // 촬영일 (참고값). null = 확인 안 됨
  takenSource?: "user"; // 보호자가 직접 입력한 촬영일. 없으면 사진 정보(EXIF)에서 읽은 값 (P1, FR-064)
  postedAt: string; // 게시일
  dateSource: DateSource; // 활동일 출처 (FR-020)
  activityId: string | null; // 연결된 활동
  comment: string; // 빈 문자열 = 설명 없이 사진만 등록 (FR-016)
  tags: string[]; // 주제 태그 (활동 건수로 세지 않음)
  hue: number; // 플레이스홀더 그라데이션
  scene: string; // 플레이스홀더 이모지
};

export const photos: Photo[] = [
  { id: "p1", date: "2026-12-09", takenAt: "2026-12-09", postedAt: "2026-12-09", dateSource: "posting_default", activityId: "a1", comment: "첫눈 오는 날 산책, 코에 눈 묻힘", tags: ["첫눈", "눈"], hue: 205, scene: "❄️" },
  { id: "p2", date: "2026-12-08", takenAt: "2026-12-08", postedAt: "2026-12-08", dateSource: "posting_default", activityId: null, comment: "햇살 맛집 창가에서 낮잠", tags: ["낮잠", "창가"], hue: 32, scene: "💤" },
  { id: "p3", date: "2026-12-07", takenAt: "2026-12-06", postedAt: "2026-12-07", dateSource: "posting_default", activityId: null, comment: "", tags: [], hue: 265, scene: "📷" },
  { id: "p4", date: "2026-12-06", takenAt: "2026-12-06", postedAt: "2026-12-07", dateSource: "user", activityId: "a3", comment: "숙소 앞 모래사장", tags: ["여행", "모래사장"], hue: 40, scene: "🏖️" },
  { id: "p5", date: "2026-12-05", takenAt: "2026-12-05", postedAt: "2026-12-07", dateSource: "user", activityId: "a4", comment: "속초 겨울 바다", tags: ["여행", "바다"], hue: 195, scene: "🌊" },
  { id: "p6", date: "2026-12-03", takenAt: "2026-12-03", postedAt: "2026-12-03", dateSource: "posting_default", activityId: "a5", comment: "미용하고 동그래짐", tags: ["동글동글"], hue: 320, scene: "✂️" },
  { id: "p7", date: "2026-11-28", takenAt: null, postedAt: "2026-11-28", dateSource: "posting_default", activityId: null, comment: "간식 앞에서는 얌전해요", tags: ["간식"], hue: 18, scene: "🍪" },
  { id: "p8", date: "2026-11-24", takenAt: "2026-11-24", postedAt: "2026-11-25", dateSource: "user", activityId: "a9", comment: "한강공원 단풍 산책", tags: ["한강공원", "단풍"], hue: 25, scene: "🍁" },
  { id: "p9", date: "2026-11-15", takenAt: "2026-11-15", postedAt: "2026-11-15", dateSource: "posting_default", activityId: "a10", comment: "예방접종 잘 참았어요", tags: ["예방접종"], hue: 190, scene: "💉" },
  { id: "p10", date: "2026-07-19", takenAt: "2026-07-19", postedAt: "2026-07-19", dateSource: "posting_default", activityId: "a13", comment: "해 지고 나서 여름밤 산책", tags: ["여름밤"], hue: 235, scene: "🌙" },
  { id: "p11", date: "2025-08-16", takenAt: null, postedAt: "2026-10-01", dateSource: "user", activityId: null, comment: "선풍기 앞자리 차지", tags: ["집"], hue: 170, scene: "🌀" },
  { id: "p12", date: "2025-08-03", takenAt: null, postedAt: "2026-10-01", dateSource: "user", activityId: "a14", comment: "초코가 처음 본 바다", tags: ["여행", "바다"], hue: 200, scene: "🌊" },
  { id: "p13", date: "2025-07-12", takenAt: null, postedAt: "2026-10-01", dateSource: "user", activityId: "a15", comment: "계곡 물소리 들으며 걷기", tags: ["여행", "계곡"], hue: 140, scene: "🏞️" },
];

/* ---------- 건강 ---------- */

/** 몸무게 입력 출처 (FR-031) */
export type MeasureSource = "chat" | "document";
export const measureSourceLabel: Record<MeasureSource, string> = { chat: "챗봇 입력", document: "진단서 추출" };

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
 * 진료 이력: 보호자가 승인한 진단서·검사결과지·처방전에서만 만든다 (FR-033).
 * 승인하면 같은 방문의 병원 활동에 연결하고, 없으면 병원 활동을 1건 만든다 (FR-056). 통계는 활동 기준으로 센다.
 */
export type MedicalVisit = {
  id: string;
  date: string;
  hospital: string;
  kind: "진료" | "검사" | "처방" | "접종";
  summary: string;
  items: string[];
  activityId: string; // 같은 실제 방문의 병원 활동
};
export const medicalVisits: MedicalVisit[] = [
  { id: "m1", date: "2026-11-15", hospital: "튼튼동물병원", kind: "접종", summary: "종합백신(DHPPL) 2차 접종", items: ["DHPPL 2차", "몸무게 4.1kg", "다음 접종 예정일 12/15"], activityId: "a10" },
  { id: "m2", date: "2026-10-21", hospital: "튼튼동물병원", kind: "진료", summary: "귀 가려움으로 내원", items: ["외이도 세정", "귀 세정제 처방 (7일)"], activityId: "a16" },
  { id: "m3", date: "2026-06-11", hospital: "튼튼동물병원", kind: "검사", summary: "정기 건강검진", items: ["혈액검사", "심장사상충 검사"], activityId: "a17" },
];

/** 건강 프로필 (FR-030). 빈 문자열 = 미기록. "없음"과 구분한다. */
export type HealthProfile = { neutered: string; allergy: string; conditions: string };
export const healthProfile: HealthProfile = { neutered: "중성화 완료", allergy: "", conditions: "없음 (보호자 확인)" };

/** 건강 메모: 챗봇에 말한 증상·투약 등 보호자 진술 (FR-028, FR-034) */
export type HealthNote = { id: string; date: string; type: "증상" | "투약"; text: string; visitId: string | null };
export const healthNotes: HealthNote[] = [
  { id: "h1", date: "2026-12-09", type: "증상", text: "산책 다녀와서 기침을 두 번 했어요.", visitId: null },
  { id: "h2", date: "2026-11-10", type: "투약", text: "저녁에 심장사상충 예방약을 먹였어요.", visitId: null },
  { id: "h3", date: "2026-10-21", type: "증상", text: "며칠 전부터 귀를 자주 긁어요.", visitId: "m2" },
];

/* ---------- 다이어리 ---------- */

export type DiaryBlock = { text: string; activityId: string; photoId?: string };
export type Diary = {
  id: string;
  title: string;
  from: string;
  to: string;
  topic: string | null; // 선택 주제 (예: 여행)
  photoIds: string[]; // 다이어리 전용 사진 사본 1~2장
  created: string;
  body: DiaryBlock[];
};

export const diaries: Diary[] = [
  {
    id: "d1",
    title: "초코의 첫눈 일주일",
    from: "2026-12-03",
    to: "2026-12-09",
    topic: null,
    photoIds: ["p1", "p6"],
    created: "2026-12-09",
    body: [
      { text: "목요일에는 전체 미용을 했다. 미용을 마친 초코는 얼굴이 동그래졌다.", activityId: "a5", photoId: "p6" },
      { text: "수요일, 첫눈이 내렸다. 초코와 50분 동안 산책했고 코에는 눈이 묻어 있었다.", activityId: "a1", photoId: "p1" },
    ],
  },
  {
    id: "d2",
    title: "단풍이 지던 날들",
    from: "2026-11-01",
    to: "2026-11-30",
    topic: "산책",
    photoIds: ["p8"],
    created: "2026-12-01",
    body: [
      { text: "14일 저녁에는 공원을 40분 걸었다.", activityId: "a11" },
      { text: "24일 오후, 한강공원에서 단풍을 보며 산책했다.", activityId: "a9", photoId: "p8" },
      { text: "28일에는 동네를 30분 걸었다.", activityId: "a8" },
    ],
  },
  {
    id: "d3",
    title: "초코가 처음 본 바다",
    from: "2025-07-01",
    to: "2025-08-31",
    topic: "여행",
    photoIds: ["p12", "p13"],
    created: "2026-10-02",
    body: [
      { text: "7월 12일 아침에는 계곡 물소리를 들으며 옆길을 걸었다.", activityId: "a15", photoId: "p13" },
      { text: "8월 3일, 초코가 처음으로 바다를 봤다. 오후에 바닷가를 산책했다.", activityId: "a14", photoId: "p12" },
    ],
  },
];

/* ---------- 챗봇 대화 ---------- */

export const chatSessions = [
  { id: "c2", title: "작년 여름 사진 찾기", date: "2026-12-10", group: "오늘" },
  { id: "c1", title: "첫눈 산책 기록", date: "2026-12-09", group: "이번 주" },
  { id: "c3", title: "지난주 여행 일지 만들기", date: "2026-12-09", group: "이번 주" },
  { id: "c7", title: "슬개골 탈구가 뭔지 질문", date: "2026-12-09", group: "이번 주" },
  { id: "c4", title: "포도 먹어도 되는지 질문", date: "2026-12-08", group: "이번 주" },
  { id: "c5", title: "종합백신 일정 등록", date: "2026-12-07", group: "이번 주" },
  { id: "c6", title: "튼튼동물병원 진단서 정리", date: "2026-11-15", group: "지난달" },
];

/* ---------- 알림 (FR-051, FR-052, FR-068) ---------- */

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
  p1?: boolean; // P1 알림 유형 (기념일·다이어리 생성 완료·미접속)
};

/** 일정 알림은 그날 오전 6시(KST)에 만든다. 앱 안에서는 일정 내용을 보여주고, 이메일에는 일정 종류와 날짜·시간만 넣는다 */
export const notifications: AppNotification[] = [
  { id: "n4", title: "오늘은 초코가 가족이 된 날이에요", body: "입양 3주년이에요. 함께한 날을 기록으로 남겨 보세요.", at: "2026-12-10 06:00", read: false, mail: "sent", href: "/chat", p1: true },
  { id: "n1", title: "오늘 초코 심장사상충 예방약 먹는 날이에요", body: "20:00 심장사상충 예방약 · 매월 10일 반복", at: "2026-12-10 06:00", read: false, mail: "sent", href: "/calendar?date=2026-12-10&item=s1" },
  { id: "n5", title: "요청한 다이어리 초안이 준비됐어요", body: "“지난주 여행 일지” 초안을 확인하고 저장해 주세요.", at: "2026-12-09 20:21", read: true, mail: "none", href: "/chat?session=c3", p1: true },
  { id: "n2", title: "오늘 초코 미용하는 날이에요! 잊지 않으셨죠?", body: "14:00 전체 미용 예약", at: "2026-12-03 06:00", read: false, mail: "failed", href: "/calendar?date=2026-12-03&item=s0" },
  { id: "n3", title: "오늘 초코 심장사상충 예방약 먹는 날이에요", body: "20:00 심장사상충 예방약 · 매월 10일 반복", at: "2026-11-10 06:00", read: true, mail: "sent", href: "/calendar?date=2026-11-10&item=s8" },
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

/** 알림용 이메일. 로그인과 별개이며 수신 확인을 마쳐야 발송한다 (FR-007, FR-051) */
export type NotifyEmail = { address: string; verified: boolean; enabled: boolean };

export const initialAccount: Account = { provider: "kakao", providerEmail: "me@example.com" };
export const initialNotifyEmail: NotifyEmail = { address: "me@example.com", verified: true, enabled: true };

/* ---------- 카카오톡 공유 링크 (FR-023, FR-044) ---------- */

export type ShareLink = { items: string[]; until: string };
/** 공유 링크는 만든 날부터 7일 동안 열린다. 다시 공유하면 새 7일 링크를 만든다 (FR-023, FR-044) */
export const SHARE_DAYS = 7;
export const SHARE_UNTIL = "2026-12-17"; // TODAY + 7일
export const photoShareKey = (id: string) => `photo:${id}`;
export const diaryShareKey = (id: string) => `diary:${id}`;

/* ---------- 공통 함수 ---------- */

/** 목록 항목에서 상세로 이동하는 주소 (FR-009) */
export const photoHref = (id: string) => `/photos?photo=${id}`;
export const calendarHref = (item: { id: string; date: string }) => `/calendar?date=${item.date}&item=${item.id}`;

export const activityById = (id: string | null | undefined) => activities.find((a) => a.id === id) ?? null;
export const photoById = (id: string) => photos.find((p) => p.id === id)!;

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
