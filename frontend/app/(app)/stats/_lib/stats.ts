import { api } from "../../../_lib/api";

export type Period = "week" | "month";

/** 활동 통계 (API 명세서 6.37). 기간 안에 기록이 없으면 counts는 0이 아니라 null이다 */
export type Stats = {
  period: Period;
  start_date: string;
  end_date: string;
  has_records: boolean;
  counts: { walk: number; vet: number; grooming: number } | null;
  days_without_records: number;
  /** 주별 산책 횟수 5주. 그 주에 활동 기록이 없으면 count가 null이다 */
  walk_trend: { week_start: string; count: number | null }[];
};

/** 활동 통계 (API-075). date가 든 주(월요일 시작)나 달을 집계한다 */
export const fetchStats = (petId: string, period: Period, date: string) =>
  api<Stats>(`/pets/${petId}/stats?${new URLSearchParams({ period, date })}`);
