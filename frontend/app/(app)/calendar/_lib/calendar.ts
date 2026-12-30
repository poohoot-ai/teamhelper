import { api } from "../../../_lib/api";
import type { Category } from "../../../_mock/data";
import { mockCalendar } from "./mock";

/** 기록 참조 (API 명세서 6.1) */
type Ref<T extends string> = { type: T; id: string; date: string | null };

export type TimeOfDay = "morning" | "afternoon" | "evening";

/** 활동 (6.15) */
export type Activity = {
  id: string;
  activity_type: "walk" | "vet" | "grooming" | "other";
  title: string;
  description: string | null;
  occurred_on: string;
  date_source: "user" | "posting_default" | "document";
  time_of_day: TimeOfDay | null;
  occurred_time: string | null;
  posted_at: string;
  input_source: "text" | "voice" | "document";
  feed_posts: Ref<"feed_post">[];
};

export type ScheduleType =
  | "vet"
  | "medication"
  | "vaccination"
  | "grooming"
  | "hygiene"
  | "walk"
  | "exercise"
  | "care"
  | "training"
  | "outing"
  | "other";

/** 일정 회차 (6.32) */
export type Occurrence = {
  id: string;
  schedule_id: string;
  title: string;
  schedule_type: ScheduleType;
  occurs_on: string;
  start_time: string | null; // null = 종일
  is_recurring: boolean;
  recurrence_text: string | null;
  status: "planned" | "done" | "skipped";
  activity: Ref<"activity"> | null;
  remind_at: string | null;
};

/** 캘린더 날짜 (6.34) */
export type CalendarDay = { date: string; activities: Activity[]; occurrences: Occurrence[] };

/** 활동 수정 (API-030 요청). 보낸 필드만 바뀐다 */
export type ActivityUpdate = Partial<Pick<Activity, "title" | "occurred_on" | "time_of_day" | "occurred_time">>;

/** 일정 회차 수정 (API-071 요청). 보낸 필드만 바뀐다 */
export type OccurrenceUpdate = Partial<Pick<Occurrence, "title" | "occurs_on" | "start_time" | "status">> & {
  activity_id?: string | null;
};

export type CalendarApi = {
  /** 월 캘린더 (API-070). month는 YYYY-MM, 기록이나 일정이 있는 날짜만 온다 */
  fetchMonth: (petId: string, month: string) => Promise<CalendarDay[]>;
  updateActivity: (petId: string, id: string, changes: ActivityUpdate) => Promise<Activity>;
  /** 활동 삭제 (API-031). 연결된 게시물과 진료 기록은 남는다 */
  deleteActivity: (petId: string, id: string) => Promise<void>;
  /** 이번 회차만 수정 (API-071). 완료로 바꿔도 활동은 생기지 않는다 (FR-067) */
  updateOccurrence: (petId: string, id: string, changes: OccurrenceUpdate) => Promise<Occurrence>;
  /** 이번 회차만 삭제 (API-072). 반복하지 않는 일정이면 일정이 삭제된다 */
  deleteOccurrence: (petId: string, id: string) => Promise<void>;
};

const patch = <T>(path: string, changes: object) =>
  api<T>(path, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(changes) });

const serverCalendar: CalendarApi = {
  fetchMonth: (petId, month) =>
    api<{ month: string; days: CalendarDay[] }>(`/pets/${petId}/calendar?month=${month}`).then((res) => res.days),
  updateActivity: (petId, id, changes) => patch(`/pets/${petId}/activities/${id}`, changes),
  deleteActivity: (petId, id) => api(`/pets/${petId}/activities/${id}`, { method: "DELETE" }),
  updateOccurrence: (petId, id, changes) => patch(`/pets/${petId}/occurrences/${id}`, changes),
  deleteOccurrence: (petId, id) => api(`/pets/${petId}/occurrences/${id}`, { method: "DELETE" }),
};

/**
 * 일정 API(#77)와 활동 API(API-030, 031)가 아직 없어 예시 데이터를 쓴다.
 * 두 API가 dev에 들어오면 이 값과 mock.ts를 지우고 serverCalendar만 남긴다.
 */
export const USE_MOCK: boolean = true;

export const calendarApi = USE_MOCK ? mockCalendar : serverCalendar;

/** 서버 일정 카테고리·활동 유형에 맞는 화면 이름·색·아이콘 */
export const categoryOf: Record<ScheduleType, Category> = {
  vet: "vet",
  medication: "medicine",
  vaccination: "vaccine",
  grooming: "grooming",
  hygiene: "hygiene",
  walk: "walk",
  exercise: "exercise",
  care: "care",
  training: "education",
  outing: "outing",
  other: "etc",
};

export const timeOfDayLabel: Record<TimeOfDay, string> = { morning: "아침", afternoon: "오후", evening: "저녁" };
