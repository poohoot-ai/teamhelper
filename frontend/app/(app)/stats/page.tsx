"use client";

import { useState } from "react";
import { ColumnChart, LineChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { PageHeader } from "../../_components/ui";
import { categories, noRecordDays, perPetStats, petById, walkTrend, weeklyStats, weights } from "../../_mock/data";

export default function StatsPage() {
  const [range, setRange] = useState<"week" | "month">("week");
  const data = weeklyStats[range];
  const max = Math.max(...data.map((d) => d.count));
  const total = data.reduce((s, d) => s + d.count, 0);
  const choco = petById("choco");
  const nabi = petById("nabi");
  const per = perPetStats[range];

  return (
    <>
      <PageHeader title="통계" desc="확정된 활동만 집계해요. 여러 반려동물이 함께한 활동은 1건으로 세요." />

      <div className="row between" style={{ marginBottom: "var(--space-4)" }}>
        <div className="seg" role="group" aria-label="기간">
          <button type="button" aria-pressed={range === "week"} onClick={() => setRange("week")}>
            주간
          </button>
          <button type="button" aria-pressed={range === "month"} onClick={() => setRange("month")}>
            월간
          </button>
        </div>
        <div className="row">
          <button className="icon-btn" type="button" aria-label="이전 기간">
            <Icon name="left" />
          </button>
          <strong className="num">{range === "week" ? "12월 4일 ~ 12월 10일" : "2026년 12월"}</strong>
          <button className="icon-btn" type="button" aria-label="다음 기간">
            <Icon name="right" />
          </button>
        </div>
      </div>

      <div className="stack-lg">
        <section className="grid-3">
          <div className="card kpi">
            <span className="muted small">전체 활동</span>
            <span className="kpi-value">
              {total}
              <small>건</small>
            </span>
            <span className="muted small num">{range === "week" ? "지난주 대비 ▲ 2건" : "지난달 대비 ▲ 5건"}</span>
          </div>
          <div className="card kpi">
            <span className="muted small">산책</span>
            <span className="kpi-value">
              {data[0].count}
              <small>회</small>
            </span>
            <span className="muted small num">평균 38분</span>
          </div>
          <div className="card kpi">
            <span className="muted small">병원 방문</span>
            <span className="kpi-value">
              {data.find((d) => d.cat === "vet")!.count}
              <small>회</small>
            </span>
            <span className="muted small">예정 일정 제외</span>
          </div>
        </section>

        <div className="notice">
          <Icon name="info" />
          <span>
            이 기간에 아무 기록도 없는 날이 <b className="num">{noRecordDays[range]}일</b> 있어요. 기록이 없는 날을 활동하지 않은 날로 보지 않아요. 빠진 활동은 챗봇으로
            기록해 주세요.
          </span>
        </div>

        <section className="card">
          <div className="card-head">
            <h2>반려동물별 참여 횟수</h2>
            <span className="muted small">
              전체 <b className="num">{per.total}</b>건 · 함께한 활동 <b className="num">{per.shared}</b>건
            </span>
          </div>
          <div className="grid-2">
            {[choco, nabi].map((p) => (
              <div key={p.id} className="row between">
                <span className="row" style={{ gap: 6 }}>
                  <span className="pet-dot" style={{ background: p.colorVar }} aria-hidden="true" />
                  {p.name}
                </span>
                <b className="num">{per.byPet[p.id]}회</b>
              </div>
            ))}
          </div>
          <p className="help" style={{ marginTop: "var(--space-2)" }}>
            두 아이가 함께 산책하면 전체 1건, 초코 1회, 나비 1회로 세요. 그래서 반려동물별 합계가 전체보다 클 수 있어요.
          </p>
        </section>

        <div className="grid-2">
          <section className="card">
            <div className="card-head">
              <h2>활동별 횟수</h2>
            </div>
            <div className="hbar" role="list">
              {data.map((d) => (
                <div key={d.cat} className="hbar-row" role="listitem" title={`${categories[d.cat].label} ${d.count}회`}>
                  <span className="row" style={{ gap: 6, flexWrap: "nowrap" }}>
                    <Icon name={categories[d.cat].icon} size={16} style={{ color: categories[d.cat].color }} />
                    {categories[d.cat].label}
                  </span>
                  <div className="hbar-track">
                    <div className="hbar-fill" style={{ width: `${(d.count / max) * 100}%`, background: categories[d.cat].color }} />
                  </div>
                  <span className="num" style={{ textAlign: "right", fontWeight: 700 }}>
                    {d.count || <span className="muted tiny">기록 없음</span>}
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>주별 산책 횟수 · {choco.name}</h2>
            </div>
            <ColumnChart unit="회" color="var(--cat-walk)" data={walkTrend.map((w) => ({ label: w.label, value: w.choco }))} />
          </section>
        </div>

        <section className="card">
          <div className="card-head">
            <h2>체중 변화 비교 (kg)</h2>
          </div>
          <LineChart
            unit="kg"
            series={[choco, nabi].map((p) => ({
              name: p.name,
              color: p.colorVar,
              points: weights[p.id].map((w) => ({ x: `${Number(w.date.slice(5, 7))}월`, y: w.kg })),
            }))}
          />
        </section>
      </div>
    </>
  );
}
