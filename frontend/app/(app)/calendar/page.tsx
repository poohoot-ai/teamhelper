"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { CatChip, PageHeader, PetAvatar, PetName } from "../../_components/ui";
import { TODAY, categories, events, fmtDate, petById, pets, type OccurrenceStatus } from "../../_mock/data";

const pad = (n: number) => String(n).padStart(2, "0");

export default function CalendarPage() {
  const [selected, setSelected] = useState(TODAY);
  const [petFilter, setPetFilter] = useState<string>("all");
  const [occ, setOcc] = useState<Record<string, OccurrenceStatus>>({});

  const year = 2026;
  const month = 12;
  const first = new Date(year, month - 1, 1).getDay();
  const days = new Date(year, month, 0).getDate();
  const prevDays = new Date(year, month - 1, 0).getDate();

  const cells: { date: string; day: number; out: boolean }[] = [];
  for (let i = first - 1; i >= 0; i--) cells.push({ date: `${year}-11-${pad(prevDays - i)}`, day: prevDays - i, out: true });
  for (let d = 1; d <= days; d++) cells.push({ date: `${year}-12-${pad(d)}`, day: d, out: false });
  let n = 1;
  while (cells.length % 7) cells.push({ date: `2027-01-${pad(n)}`, day: n++, out: true });

  const visible = events.filter((e) => petFilter === "all" || e.petIds.includes(petFilter));
  const dayEvents = visible.filter((e) => e.date === selected);

  return (
    <>
      <PageHeader
        title="캘린더"
        desc="확정된 과거 활동과 앞으로의 일정을 한눈에 봐요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="plus" /> 챗봇으로 일정 등록
          </Link>
        }
      />

      <div className="row between" style={{ marginBottom: "var(--space-4)" }}>
        <div className="row">
          <button className="icon-btn" type="button" aria-label="이전 달">
            <Icon name="left" />
          </button>
          <h2 className="num">2026년 12월</h2>
          <button className="icon-btn" type="button" aria-label="다음 달">
            <Icon name="right" />
          </button>
        </div>
        <div className="chip-row" role="group" aria-label="반려동물 필터">
          <button type="button" className={`chip${petFilter === "all" ? " is-on" : ""}`} onClick={() => setPetFilter("all")}>
            전체
          </button>
          {pets
            .filter((p) => p.status === "living")
            .map((p) => (
              <button
                key={p.id}
                type="button"
                className={`chip${petFilter === p.id ? " is-on" : ""}`}
                onClick={() => setPetFilter(p.id)}
                style={{ paddingLeft: 4 }}
              >
                <PetAvatar pet={p} size={26} ring={false} /> {p.name}
              </button>
            ))}
        </div>
      </div>

      <div className="legend">
        <span>
          <i style={{ background: "var(--color-text-muted)", borderRadius: "50%" }} /> 확정된 활동
        </span>
        <span>
          <i style={{ boxShadow: "inset 0 0 0 2px var(--color-text-muted)", borderRadius: "50%" }} /> 예정 일정
        </span>
        {(["walk", "daycare", "play", "grooming", "vet", "health"] as const).map((c) => (
          <span key={c}>
            <i style={{ background: categories[c].color }} />
            {categories[c].label}
          </span>
        ))}
      </div>

      <div className="grid-main">
        <div className="card" style={{ padding: 0, overflow: "hidden" }}>
          <div className="cal" role="grid" aria-label="2026년 12월">
            {"일월화수목금토".split("").map((w) => (
              <div key={w} className="cal-wd" role="columnheader">
                {w}
              </div>
            ))}
            {cells.map((c) => {
              const evs = visible.filter((e) => e.date === c.date);
              return (
                <button
                  key={c.date}
                  type="button"
                  role="gridcell"
                  className={`cal-cell${c.out ? " is-out" : ""}${c.date === TODAY ? " is-today" : ""}${c.date === selected ? " is-selected" : ""}`}
                  onClick={() => setSelected(c.date)}
                  aria-label={`${fmtDate(c.date)} 일정 ${evs.length}건`}
                >
                  <span className="cal-num num">{c.day}</span>
                  {evs.slice(0, 3).map((e, i) => (
                    <span key={i} className={`cal-ev${e.planned ? " is-planned" : ""}`} style={{ ["--c" as string]: categories[e.category].color }}>
                      <i />
                      <span>{e.title}</span>
                    </span>
                  ))}
                  {evs.length > 3 && <span className="tiny muted">+{evs.length - 3}</span>}
                  <span className="cal-dots">
                    {evs.map((e, i) => (
                      <i key={i} className={e.planned ? "is-planned" : ""} style={{ ["--c" as string]: categories[e.category].color }} />
                    ))}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <section className="card">
          <div className="card-head">
            <h2>{fmtDate(selected)}</h2>
            {selected === TODAY && <span className="badge badge-proposal">오늘</span>}
          </div>
          {dayEvents.length === 0 ? (
            <p className="muted small">이 날은 기록이나 일정이 없어요.</p>
          ) : (
            <ul className="list">
              {dayEvents.map((e, i) => {
                const key = `${e.date}-${i}`;
                const state: OccurrenceStatus = e.planned ? (occ[key] ?? "planned") : "done";
                return (
                  <li key={key} className="list-row" style={{ alignItems: "flex-start" }}>
                    <CatChip cat={e.category} dashed={state !== "done"} />
                    <div className="grow stack" style={{ gap: 4 }}>
                      <strong>{e.title}</strong>
                      <span className="muted small">
                        {e.time ?? "시간 미정"} · {state === "planned" ? "예정" : state === "done" ? "완료" : "건너뜀"}
                        {e.repeat && ` · 반복: ${e.repeat}`}
                        {e.planned && state === "planned" && " · 알림 예약됨"}
                      </span>
                      <span className="row">
                        {e.petIds.map((id) => (
                          <PetName key={id} pet={petById(id)} />
                        ))}
                      </span>
                      {e.planned && (
                        <div className="row" style={{ marginTop: 4 }}>
                          {state === "done" && (
                            <span className="badge badge-saved">
                              <Icon name="check" size={12} /> 완료 확인됨 · 활동으로 기록
                            </span>
                          )}
                          {state === "skipped" && <span className="badge">이번 회차 건너뜀</span>}
                          {state === "planned" ? (
                            <>
                              <button className="btn btn-secondary btn-sm" type="button" onClick={() => setOcc((o) => ({ ...o, [key]: "done" }))}>
                                <Icon name="check" size={16} /> 완료로 표시
                              </button>
                              <button className="btn btn-ghost btn-sm" type="button" onClick={() => setOcc((o) => ({ ...o, [key]: "skipped" }))}>
                                건너뛰기
                              </button>
                            </>
                          ) : (
                            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setOcc((o) => ({ ...o, [key]: "planned" }))}>
                              되돌리기
                            </button>
                          )}
                        </div>
                      )}
                    </div>
                    <div className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
                      <button className="icon-btn" type="button" aria-label="수정">
                        <Icon name="pencil" size={16} />
                      </button>
                      <button className="icon-btn" type="button" aria-label="삭제">
                        <Icon name="trash" size={16} />
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          <p className="help" style={{ marginTop: "var(--space-3)" }}>
            예정 일정은 완료로 표시하기 전까지 통계에 포함되지 않아요. 반복 일정은 회차마다 완료·건너뜀을 따로 관리해요.
          </p>
        </section>
      </div>
    </>
  );
}
