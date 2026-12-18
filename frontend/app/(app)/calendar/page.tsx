"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../_components/Icon";
import { PageHeader } from "../../_components/ui";
import { TODAY, activities, categories, firstParam, fmtDate, schedules, toDate, toIso, type Category, type SearchParams } from "../../_mock/data";
import { DayDetail } from "./_components/DayDetail";

/** 범례용 일정 카테고리 (알림 및 일정 관리 정책 2절). 테마 토큰이 부족해 일부 색은 기존 토큰을 재사용한다. */
const legendCategories = [
  { label: "병원", color: "var(--cat-vet)" },
  { label: "투약", color: "var(--cat-health)" },
  { label: "접종", color: "var(--cat-schedule)" },
  { label: "미용", color: "var(--cat-grooming)" },
  { label: "위생", color: "var(--cat-play)" },
  { label: "산책", color: "var(--cat-walk)" },
  { label: "운동", color: "var(--cat-meal)" },
  { label: "돌봄", color: "var(--cat-daycare)" },
  { label: "교육", color: "var(--color-warning)" },
  { label: "외출", color: "var(--color-memorial)" },
  { label: "기타", color: "var(--color-text-muted)" },
];

export default function CalendarPage({ searchParams }: { searchParams: SearchParams }) {
  const params = use(searchParams);
  const date = firstParam(params.date);
  const initialDate = date && /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : TODAY;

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
          {legendCategories.map((c) => (
            <span key={c.label}>
              <i style={{ background: c.color }} />
              {c.label}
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
              const planned = plans.filter((s) => s.date === c.date);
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
          schedules={plans.filter((s) => s.date === selected)}
          onActivities={setActs}
          onSchedules={setPlans}
        />
      </div>
    </>
  );
}
