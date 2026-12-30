"use client";

import Link from "next/link";
import { use, useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "../../_components/Icon";
import { PageHeader } from "../../_components/ui";
import { useSession } from "../../_lib/session";
import { categories, firstParam, fmtDate, toDate, toIso, type SearchParams } from "../../_mock/data";
import { errorText, kstDate } from "../feed/_lib/feed";
import { DayDetail } from "./_components/DayDetail";
import { USE_MOCK, calendarApi, categoryOf, type CalendarDay } from "./_lib/calendar";

/** 캘린더: 지난 활동과 앞으로의 일정을 월 단위로 본다 (FR-064~FR-068) */
export default function CalendarPage({ searchParams }: { searchParams: SearchParams }) {
  const params = use(searchParams);
  const date = firstParam(params.date);
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const today = kstDate();
  // 2026-02-31처럼 없는 날짜는 오늘로 본다
  const initialDate = date && /^\d{4}-\d{2}-\d{2}$/.test(date) && toIso(toDate(date)) === date ? date : today;

  const [selected, setSelected] = useState(initialDate);
  const [ym, setYm] = useState(() => ({ y: Number(initialDate.slice(0, 4)), m: Number(initialDate.slice(5, 7)) - 1 }));
  const [days, setDays] = useState<Map<string, CalendarDay> | null>(null); // null = 불러오는 중
  const [error, setError] = useState("");
  const request = useRef(0); // 달을 바꾼 뒤 늦게 온 이전 응답을 버린다

  const first = new Date(ym.y, ym.m, 1);
  const offset = first.getDay();
  const total = Math.ceil((offset + new Date(ym.y, ym.m + 1, 0).getDate()) / 7) * 7;
  const cells = Array.from({ length: total }, (_, i) => {
    const d = new Date(ym.y, ym.m, 1 - offset + i);
    return { date: toIso(d), day: d.getDate(), out: d.getMonth() !== ym.m };
  });
  const monthLabel = `${ym.y}년 ${ym.m + 1}월`;
  // 앞뒤 달 날짜도 함께 보이므로 달력에 걸친 달을 모두 불러온다
  const months = [...new Set(cells.map((c) => c.date.slice(0, 7)))].join();

  const load = useCallback(async () => {
    const id = ++request.current;
    setError("");
    try {
      const loaded = await Promise.all(months.split(",").map((month) => calendarApi.fetchMonth(petId, month)));
      if (id === request.current) setDays(new Map(loaded.flat().map((d) => [d.date, d])));
    } catch (e) {
      if (id === request.current) setError(errorText(e));
    }
  }, [petId, months]);

  useEffect(() => {
    setDays(null);
    load();
  }, [load]);

  const moveMonth = (by: number) => {
    const d = new Date(ym.y, ym.m + by, 1);
    setYm({ y: d.getFullYear(), m: d.getMonth() });
    setSelected(toIso(d));
  };

  return (
    <>
      <PageHeader
        title="캘린더"
        desc="지난 활동과 앞으로의 일정을 한눈에 봐요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="plus" /> 챗봇으로 일정 등록
          </Link>
        }
      />

      <div className="row between" style={{ marginBottom: "var(--space-3)" }}>
        <div className="row">
          <button className="icon-btn" type="button" aria-label="이전 달" onClick={() => moveMonth(-1)}>
            <Icon name="left" />
          </button>
          <h2 className="num" aria-live="polite">
            {monthLabel}
          </h2>
          <button className="icon-btn" type="button" aria-label="다음 달" onClick={() => moveMonth(1)}>
            <Icon name="right" />
          </button>
        </div>
        <div className="legend" style={{ marginBottom: 0, gap: "var(--space-3)", justifyContent: "flex-end" }}>
          <span>
            <i style={{ background: "var(--color-text-muted)", borderRadius: "50%" }} /> 지난 활동
          </span>
          <span>
            <i style={{ boxShadow: "inset 0 0 0 2px var(--color-text-muted)", borderRadius: "50%" }} /> 일정
          </span>
          {Object.values(categories).map((c) => (
            <span key={c.label}>
              <i style={{ background: c.color }} />
              {c.label}
            </span>
          ))}
        </div>
      </div>

      {USE_MOCK && (
        <div className="notice" style={{ marginBottom: "var(--space-3)" }}>
          <Icon name="info" />
          <span>일정 서버를 준비하고 있어 예시 데이터를 보여드려요. 여기서 바꾼 내용은 저장되지 않아요.</span>
        </div>
      )}
      {error && (
        <div className="notice is-danger" role="alert" style={{ marginBottom: "var(--space-3)" }}>
          <Icon name="info" />
          <span className="grow">{error}</span>
          <button className="btn btn-outline btn-sm" type="button" onClick={load}>
            다시 시도
          </button>
        </div>
      )}

      <div className="grid-main">
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <div className="cal" aria-label={monthLabel} aria-busy={!days && !error}>
            {"일월화수목금토".split("").map((w) => (
              <div key={w} className="cal-wd">
                {w}
              </div>
            ))}
            {cells.map((c) => {
              const { activities = [], occurrences = [] } = days?.get(c.date) ?? {};
              const evs = [
                ...activities.map((a) => ({ id: a.id, title: a.title, category: categoryOf[a.activity_type], planned: false })),
                ...occurrences.map((o) => ({ id: o.id, title: o.title, category: categoryOf[o.schedule_type], planned: true })),
              ];
              return (
                <button
                  key={c.date}
                  type="button"
                  className={`cal-cell${c.out ? " is-out" : ""}${c.date === today ? " is-today" : ""}${c.date === selected ? " is-selected" : ""}`}
                  onClick={() => setSelected(c.date)}
                  aria-pressed={c.date === selected}
                  aria-label={days ? `${fmtDate(c.date)} 활동 ${activities.length}건, 일정 ${occurrences.length}건` : fmtDate(c.date)}
                >
                  <span className="cal-num num">{c.day}</span>
                  {evs.slice(0, 3).map((e) => (
                    <span key={e.id} className={`cal-ev${e.planned ? " is-planned" : ""}`} style={{ ["--c" as string]: categories[e.category].color }}>
                      <i />
                      <span>{e.title}</span>
                    </span>
                  ))}
                  {evs.length > 3 && <span className="tiny muted">+{evs.length - 3}</span>}
                  <span className="cal-dots">
                    {evs.map((e) => (
                      <i key={e.id} className={e.planned ? "is-planned" : ""} style={{ ["--c" as string]: categories[e.category].color }} />
                    ))}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <DayDetail
          key={selected}
          petId={petId}
          date={selected}
          today={today}
          focusId={selected === initialDate ? firstParam(params.item) : undefined}
          loaded={!!days}
          failed={!!error}
          activities={days?.get(selected)?.activities ?? []}
          occurrences={days?.get(selected)?.occurrences ?? []}
          onChanged={load}
        />
      </div>
    </>
  );
}
