"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../_components/Icon";
import { usePet } from "../../_components/MockState";
import { PageHeader } from "../../_components/ui";
import { TODAY, activities, categories, firstParam, fmtDate, schedules, toDate, toIso, type Category, type SearchParams } from "../../_mock/data";
import { DayDetail } from "./_components/DayDetail";

export default function CalendarPage({ searchParams }: { searchParams: SearchParams }) {
  const params = use(searchParams);
  const date = firstParam(params.date);
  const initialDate = date && /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : TODAY;

  const pet = usePet();
  const stopped = pet.status !== "living"; // 곁에 없으면 앞으로의 일정은 멈춘다 (FR-007)
  const [selected, setSelected] = useState(initialDate);
  const [ym, setYm] = useState(() => ({ y: Number(initialDate.slice(0, 4)), m: Number(initialDate.slice(5, 7)) - 1 }));
  const [acts, setActs] = useState(activities);
  const [plans, setPlans] = useState(schedules);

  const first = new Date(ym.y, ym.m, 1);
  const offset = first.getDay();
  const total = Math.ceil((offset + new Date(ym.y, ym.m + 1, 0).getDate()) / 7) * 7;
  const cells = Array.from({ length: total }, (_, i) => {
    const d = new Date(ym.y, ym.m, 1 - offset + i);
    return { date: toIso(d), day: d.getDate(), out: d.getMonth() !== ym.m };
  });
  const visiblePlans = plans.filter((s) => !stopped || s.date < TODAY);
  const monthLabel = `${ym.y}년 ${ym.m + 1}월`;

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
          !stopped && (
            <Link href="/chat" className="btn btn-primary">
              <Icon name="plus" /> 챗봇으로 일정 등록
            </Link>
          )
        }
      />

      {stopped && (
        <div className="notice is-memorial" style={{ marginBottom: "var(--space-4)" }}>
          <Icon name="calendar" />
          <span>앞으로의 일정과 반복 알림은 멈췄어요. 지난 활동은 계속 볼 수 있어요.</span>
        </div>
      )}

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
        <div className="legend" style={{ marginBottom: 0 }}>
          <span>
            <i style={{ background: "var(--color-text-muted)", borderRadius: "50%" }} /> 지난 활동
          </span>
          <span>
            <i style={{ boxShadow: "inset 0 0 0 2px var(--color-text-muted)", borderRadius: "50%" }} /> 일정
          </span>
          {(Object.keys(categories) as Category[]).map((c) => (
            <span key={c}>
              <i style={{ background: categories[c].color }} />
              {categories[c].label}
            </span>
          ))}
        </div>
      </div>

      <div className="grid-main">
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <div className="cal" aria-label={monthLabel}>
            {"일월화수목금토".split("").map((w) => (
              <div key={w} className="cal-wd">
                {w}
              </div>
            ))}
            {cells.map((c) => {
              const done = acts.filter((a) => a.date === c.date);
              const planned = visiblePlans.filter((s) => s.date === c.date);
              const evs = [
                ...done.map((a) => ({ id: a.id, title: a.title, category: a.category as Category, planned: false })),
                ...planned.map((s) => ({ id: s.id, title: s.title, category: s.category, planned: true })),
              ];
              return (
                <button
                  key={c.date}
                  type="button"
                  className={`cal-cell${c.out ? " is-out" : ""}${c.date === TODAY ? " is-today" : ""}${c.date === selected ? " is-selected" : ""}`}
                  onClick={() => setSelected(c.date)}
                  aria-pressed={c.date === selected}
                  aria-label={`${fmtDate(c.date)} 활동 ${done.length}건, 일정 ${planned.length}건`}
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
          date={selected}
          focusId={selected === toIso(toDate(initialDate)) ? firstParam(params.item) : undefined}
          activities={acts.filter((a) => a.date === selected)}
          schedules={visiblePlans.filter((s) => s.date === selected)}
          onActivities={setActs}
          onSchedules={setPlans}
        />
      </div>
    </>
  );
}
