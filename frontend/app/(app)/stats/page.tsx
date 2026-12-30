"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ColumnChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { PageHeader } from "../../_components/ui";
import { useSession } from "../../_lib/session";
import { activityTypes, categories, shortDate, toDate, toIso } from "../../_mock/data";
import { errorText, kstDate } from "../feed/_lib/feed";
import { fetchStats, type Period, type Stats } from "./_lib/stats";

/** offset 0 = 이번 주/이번 달, -1 = 지난주/지난달. 그 기간에 든 날짜 하나를 돌려준다 */
function dayIn(period: Period, offset: number) {
  const t = toDate(kstDate());
  if (period === "month") return toIso(new Date(t.getFullYear(), t.getMonth() + offset, 1));
  return toIso(new Date(t.getFullYear(), t.getMonth(), t.getDate() + offset * 7));
}

function periodLabel({ period, start_date, end_date }: Stats) {
  if (period === "month") return `${Number(start_date.slice(0, 4))}년 ${Number(start_date.slice(5, 7))}월`;
  return `${shortDate(start_date)} ~ ${shortDate(end_date)}`;
}

/** 통계: 산책·병원·미용 주간·월간 횟수 (FR-069). 집계는 서버가 한다 */
export default function StatsPage() {
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const [range, setRange] = useState<Period>("week");
  const [offset, setOffset] = useState(0);
  const [stats, setStats] = useState<Stats | null>(null); // null = 불러오는 중
  const [error, setError] = useState("");
  const request = useRef(0); // 기간을 바꾼 뒤 늦게 온 이전 응답을 버린다

  const load = useCallback(() => {
    const id = ++request.current;
    setStats(null);
    setError("");
    fetchStats(petId, range, dayIn(range, offset)).then(
      (next) => id === request.current && setStats(next),
      (e) => id === request.current && setError(errorText(e)),
    );
  }, [petId, range, offset]);

  useEffect(load, [load]);

  return (
    <>
      <PageHeader title="통계" desc="챗봇에 남긴 산책·병원·미용 활동과 승인한 진료 문서의 병원 방문을 세요." />

      <div className="row between" style={{ marginBottom: "var(--space-4)" }}>
        <div className="seg" role="group" aria-label="기간">
          {(["week", "month"] as const).map((r) => (
            <button
              key={r}
              type="button"
              aria-pressed={range === r}
              onClick={() => {
                setRange(r);
                setOffset(0);
              }}
            >
              {r === "week" ? "주간" : "월간"}
            </button>
          ))}
        </div>
        <div className="row">
          <button className="icon-btn" type="button" aria-label="이전 기간" onClick={() => setOffset((o) => o - 1)}>
            <Icon name="left" />
          </button>
          <strong className="num" aria-live="polite">
            {stats ? periodLabel(stats) : "…"}
          </strong>
          <button className="icon-btn" type="button" aria-label="다음 기간" disabled={offset === 0} onClick={() => setOffset((o) => o + 1)}>
            <Icon name="right" />
          </button>
        </div>
      </div>

      {error ? (
        <div className="notice is-danger" role="alert">
          <Icon name="info" />
          <span className="grow">{error}</span>
          <button className="btn btn-outline btn-sm" type="button" onClick={load}>
            다시 시도
          </button>
        </div>
      ) : stats ? (
        <StatsBody stats={stats} />
      ) : (
        <p className="muted" role="status">
          불러오는 중이에요
        </p>
      )}
    </>
  );
}

function StatsBody({ stats }: { stats: Stats }) {
  const { counts, days_without_records, walk_trend } = stats;
  const rows = activityTypes.map((c) => ({ c, n: counts?.[c] ?? 0 }));
  const max = Math.max(1, ...rows.map((x) => x.n));
  const weekLabel = (day: string) => `${shortDate(day)}~`;
  // 활동 기록이 없는 주는 0회 막대로 그리지 않고 따로 알린다
  const trend = walk_trend.flatMap((w) => (w.count === null ? [] : [{ label: weekLabel(w.week_start), value: w.count }]));
  const emptyWeeks = walk_trend.filter((w) => w.count === null).map((w) => weekLabel(w.week_start));

  return (
    <div className="stack-lg">
      <section className="grid-3" aria-label="활동별 횟수 요약">
        {rows.map(({ c, n }) => (
          <div key={c} className="card kpi">
            <span className="muted small row" style={{ gap: 6 }}>
              <Icon name={categories[c].icon} size={16} style={{ color: categories[c].color }} />
              {categories[c].label}
            </span>
            {counts ? (
              <span className="kpi-value">
                {n}
                <small>회</small>
              </span>
            ) : (
              <span className="kpi-value muted">기록 없음</span>
            )}
          </div>
        ))}
      </section>

      {/* 미기록과 0회를 구분한다 (FR-069) */}
      <div className="notice">
        <Icon name="info" />
        {counts ? (
          <span>
            활동 기록이 없는 날이 <b className="num">{days_without_records}일</b> 있어요. 기록이 없는 날을 활동하지 않은 날로 보지 않아요.
          </span>
        ) : (
          <span>
            이 기간에는 남긴 활동 기록이 없어요. 0회가 아니라 기록 없음으로 표시해요. 빠진 활동은{" "}
            <Link href="/chat" className="link">
              챗봇
            </Link>
            에 알려주세요.
          </span>
        )}
      </div>

      <div className="grid-2">
        <section className="card">
          <div className="card-head">
            <h2>활동별 횟수</h2>
          </div>
          <div className="hbar" role="list">
            {rows.map(({ c, n }) => (
              <div key={c} className="hbar-row" role="listitem">
                <span>{categories[c].label}</span>
                <div className="hbar-track">
                  <div className="hbar-fill" style={{ width: `${(n / max) * 100}%`, background: categories[c].color }} />
                </div>
                <span className="num" style={{ textAlign: "right", fontWeight: 700 }}>
                  {counts ? `${n}회` : <span className="muted tiny">기록 없음</span>}
                </span>
              </div>
            ))}
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <h2>주별 산책 횟수</h2>
            <span className="muted small num">{shortDate(walk_trend[0].week_start)}부터 5주</span>
          </div>
          {trend.length > 0 && <ColumnChart unit="회" color="var(--cat-walk)" data={trend} />}
          {emptyWeeks.length > 0 && <p className="help">{emptyWeeks.join(", ")} 주는 활동 기록이 없어요.</p>}
        </section>
      </div>

      <p className="help">같은 병원 방문의 글과 진료 문서는 한 번만 세요. 승인 전 진료 문서, 사진·게시물·태그 수, 일정 완료 표시는 횟수에 들어가지 않아요.</p>
    </div>
  );
}
