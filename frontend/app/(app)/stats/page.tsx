"use client";

import Link from "next/link";
import { useState } from "react";
import { ColumnChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { PageHeader } from "../../_components/ui";
import { TODAY, activityTypes, categories, shortDate, toDate, toIso, type ActivityType } from "../../_mock/data";

type Range = "week" | "month";
type Period = { from: string; to: string; label: string };

/** offset 0 = 이번 주/이번 달, -1 = 지난주/지난달. 주는 월요일에 시작한다. */
function period(range: Range, offset: number): Period {
  const t = toDate(TODAY);
  if (range === "month") {
    const from = new Date(t.getFullYear(), t.getMonth() + offset, 1);
    const to = new Date(t.getFullYear(), t.getMonth() + offset + 1, 0);
    return { from: toIso(from), to: toIso(to), label: `${from.getFullYear()}년 ${from.getMonth() + 1}월` };
  }
  const monday = t.getDate() - ((t.getDay() + 6) % 7) + offset * 7;
  const from = toIso(new Date(t.getFullYear(), t.getMonth(), monday));
  const to = toIso(new Date(t.getFullYear(), t.getMonth(), monday + 6));
  return { from, to, label: `${shortDate(from)} ~ ${shortDate(to)}` };
}

export default function StatsPage() {
  const { activities } = useMockState();
  const [range, setRange] = useState<Range>("week");
  const [offset, setOffset] = useState(0);
  const inPeriod = (p: Period) => activities.filter((a) => a.date >= p.from && a.date <= p.to);
  const count = (p: Period, c: ActivityType) => inPeriod(p).filter((a) => a.category === c).length;

  /** 기간 안에서 오늘까지 활동 기록이 하나도 없는 날 수 */
  const emptyDays = (p: Period) => {
    const recorded = new Set(inPeriod(p).map((a) => a.date));
    let n = 0;
    for (const d = toDate(p.from); toIso(d) <= p.to && toIso(d) <= TODAY; d.setDate(d.getDate() + 1)) if (!recorded.has(toIso(d))) n++;
    return n;
  };

  const now = period(range, offset);
  const hasRecord = inPeriod(now).length > 0;
  const counts = activityTypes.map((c) => ({ c, n: count(now, c) }));
  const max = Math.max(1, ...counts.map((x) => x.n));
  const trend = [-4, -3, -2, -1, 0].map((o) => {
    const p = period("week", o);
    return { label: `${shortDate(p.from)}~`, value: count(p, "walk") };
  });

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
            {now.label}
          </strong>
          <button className="icon-btn" type="button" aria-label="다음 기간" disabled={offset === 0} onClick={() => setOffset((o) => o + 1)}>
            <Icon name="right" />
          </button>
        </div>
      </div>

      <div className="stack-lg">
        <section className="grid-3" aria-label="활동별 횟수 요약">
          {counts.map(({ c, n }) => (
            <div key={c} className="card kpi">
              <span className="muted small row" style={{ gap: 6 }}>
                <Icon name={categories[c].icon} size={16} style={{ color: categories[c].color }} />
                {categories[c].label}
              </span>
              {hasRecord ? (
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
          {hasRecord ? (
            <span>
              활동 기록이 없는 날이 <b className="num">{emptyDays(now)}일</b> 있어요. 기록이 없는 날을 활동하지 않은 날로 보지 않아요.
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
              {counts.map(({ c, n }) => (
                <div key={c} className="hbar-row" role="listitem">
                  <span>{categories[c].label}</span>
                  <div className="hbar-track">
                    <div className="hbar-fill" style={{ width: `${(n / max) * 100}%`, background: categories[c].color }} />
                  </div>
                  <span className="num" style={{ textAlign: "right", fontWeight: 700 }}>
                    {hasRecord ? `${n}회` : <span className="muted tiny">기록 없음</span>}
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>최근 5주 산책 횟수</h2>
            </div>
            <ColumnChart unit="회" color="var(--cat-walk)" data={trend} />
          </section>
        </div>

        <p className="help">같은 병원 방문의 글과 진료 문서는 한 번만 세요. 승인 전 진료 문서, 사진·게시물·태그 수, 일정 완료 표시는 횟수에 들어가지 않아요.</p>
      </div>
    </>
  );
}
