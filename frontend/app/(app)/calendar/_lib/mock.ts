import { activities, initialPosts, schedules, type Category } from "../../../_mock/data";
import type { Activity, CalendarApi, Occurrence, ScheduleType, TimeOfDay } from "./calendar";

/** 일정 API(#77) 전까지 쓰는 예시 데이터. 기존 목업을 API 명세서 형태로 바꾼다. 새로고침하면 처음 값으로 돌아간다. */

const slots: Record<string, TimeOfDay> = { 아침: "morning", 오후: "afternoon", 저녁: "evening" };

const renamed: Partial<Record<Category, ScheduleType>> = {
  medicine: "medication",
  vaccine: "vaccination",
  education: "training",
  etc: "other",
};

let acts: Activity[] = activities.map((a) => ({
  id: a.id,
  activity_type: a.category,
  title: a.title,
  description: null,
  occurred_on: a.date,
  date_source: a.source === "document" ? "document" : "user",
  time_of_day: a.slot ? slots[a.slot] : null,
  occurred_time: null,
  posted_at: `${a.date}T12:00:00Z`,
  input_source: a.source,
  feed_posts: initialPosts.filter((p) => p.activityId === a.id).map((p) => ({ type: "feed_post", id: p.id, date: p.date })),
}));

const activityRef = (id: string): Occurrence["activity"] => ({
  type: "activity",
  id,
  date: acts.find((a) => a.id === id)?.occurred_on ?? null,
});

let occs: Occurrence[] = schedules.map((s) => ({
  id: s.id,
  schedule_id: `schedule-${s.title}`,
  title: s.title,
  schedule_type: renamed[s.category] ?? (s.category as ScheduleType),
  occurs_on: s.date,
  start_time: s.time,
  is_recurring: !!s.repeat,
  recurrence_text: s.repeat ?? null,
  status: s.status ?? "planned",
  activity: s.activityId ? activityRef(s.activityId) : null,
  remind_at: s.category === "walk" ? null : `${s.date}T06:00:00+09:00`,
}));

function find<T extends { id: string }>(items: T[], id: string) {
  const item = items.find((x) => x.id === id);
  if (!item) throw new Error("예시 데이터에 없는 기록이에요.");
  return item;
}

export const mockCalendar: CalendarApi = {
  async fetchMonth(_petId, month) {
    const inMonth = [...acts.map((a) => a.occurred_on), ...occs.map((o) => o.occurs_on)].filter((d) => d.startsWith(month));
    return [...new Set(inMonth)].sort().map((date) => ({
      date,
      activities: acts.filter((a) => a.occurred_on === date),
      occurrences: occs.filter((o) => o.occurs_on === date),
    }));
  },
  async updateActivity(_petId, id, changes) {
    const next: Activity = { ...find(acts, id), ...changes };
    if (changes.occurred_on) next.date_source = "user";
    acts = acts.map((a) => (a.id === id ? next : a));
    return next;
  },
  async deleteActivity(_petId, id) {
    acts = acts.filter((a) => a.id !== id);
    occs = occs.map((o) => (o.activity?.id === id ? { ...o, activity: null } : o));
  },
  async updateOccurrence(_petId, id, { activity_id, ...changes }) {
    const next: Occurrence = { ...find(occs, id), ...changes };
    if (activity_id !== undefined) next.activity = activity_id ? activityRef(activity_id) : null;
    if (next.status !== "done") next.activity = null;
    occs = occs.map((o) => (o.id === id ? next : o));
    return next;
  },
  async deleteOccurrence(_petId, id) {
    occs = occs.filter((o) => o.id !== id);
  },
};
