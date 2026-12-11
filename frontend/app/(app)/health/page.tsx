"use client";

import Link from "next/link";
import { useState } from "react";
import { LineChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { PageHeader, PetAvatar } from "../../_components/ui";
import { age, fmtDate, healthNotes, healthProfiles, measureSourceLabel, pets, vetRecords, weights } from "../../_mock/data";

const kindBadge: Record<string, string> = { 진료: "badge-proposal", 검사: "badge-info", 처방: "", 접종: "badge-saved" };

export default function HealthPage() {
  const [petId, setPetId] = useState("choco");
  const [tab, setTab] = useState<"history" | "notes">("history");
  const pet = pets.find((p) => p.id === petId)!;
  const w = weights[petId];
  const records = vetRecords.filter((r) => r.petId === petId);
  const notes = healthNotes.filter((n) => n.petId === petId);
  const profile = healthProfiles[petId];

  return (
    <>
      <PageHeader
        title="건강관리"
        desc="보호자가 확정한 건강 기록을 조회하고 관리해요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="file" /> 챗봇으로 건강 기록·진단서 입력
          </Link>
        }
      />

      <div className="pet-switch" role="group" aria-label="반려동물 선택" style={{ marginBottom: "var(--space-4)" }}>
        {pets
          .filter((p) => weights[p.id])
          .map((p) => (
            <button key={p.id} type="button" aria-pressed={p.id === petId} onClick={() => setPetId(p.id)}>
              <PetAvatar pet={p} size={36} /> {p.name}
            </button>
          ))}
      </div>

      <div className="stack-lg">
        {/* 기본 건강정보 */}
        <section className="grid-3" aria-label="기본 건강정보">
          <div className="card kpi">
            <span className="muted small">최근 체중 · {fmtDate(w.at(-1)!.date)}</span>
            <span className="kpi-value">
              {w.at(-1)!.kg}
              <small>kg</small>
            </span>
            <span className="muted small num">
              지난 측정 대비 {w.at(-1)!.kg - w.at(-2)!.kg >= 0 ? "▲" : "▼"} {Math.abs(w.at(-1)!.kg - w.at(-2)!.kg).toFixed(1)}kg
            </span>
          </div>
          <div className="card kpi">
            <span className="muted small">최근 진료</span>
            <span className="kpi-value" style={{ fontSize: "1.25rem" }}>
              {records[0] ? fmtDate(records[0].date) : "기록 없음"}
            </span>
            <span className="muted small">{records[0]?.hospital}</span>
          </div>
          <div className="card kpi">
            <span className="muted small">기본 정보</span>
            <span style={{ fontWeight: 700 }}>
              {pet.breed} · {age(pet.birth)}
            </span>
            <span className="muted small">{pet.sex}</span>
          </div>
        </section>

        {/* 건강 프로필 (FR-039): 미기록은 "없음"과 구분 */}
        {profile && (
          <section className="card">
            <div className="card-head">
              <h2>건강 프로필</h2>
              <button className="btn btn-ghost btn-sm" type="button">
                <Icon name="pencil" size={16} /> 수정
              </button>
            </div>
            <div className="grid-3">
              {(
                [
                  ["중성화", profile.neutered],
                  ["알레르기", profile.allergy],
                  ["기존 질환", profile.conditions],
                ] as const
              ).map(([k, v]) => (
                <div key={k} className="stack" style={{ gap: 2 }}>
                  <span className="muted small">{k}</span>
                  {v ? <strong>{v}</strong> : <span className="badge" style={{ justifySelf: "start" }}>미기록 · 확인 필요</span>}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 체중 그래프 */}
        <section className="card">
          <div className="card-head">
            <h2>체중 변화 (kg)</h2>
            <div className="seg" role="group" aria-label="측정 항목">
              <button type="button" aria-pressed="true">
                체중
              </button>
              <button type="button" aria-pressed="false">
                키
              </button>
            </div>
          </div>
          <LineChart
            unit="kg"
            series={[{ name: pet.name, color: pet.colorVar, points: w.map((p) => ({ x: `${Number(p.date.slice(5, 7))}월`, y: p.kg })) }]}
          />
          <details style={{ marginTop: "var(--space-3)" }}>
            <summary className="small muted" style={{ cursor: "pointer" }}>
              표로 보기
            </summary>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>측정일</th>
                    <th>체중</th>
                    <th>입력 출처</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {[...w].reverse().map((p) => (
                    <tr key={p.date}>
                      <td>{fmtDate(p.date, true)}</td>
                      <td className="num">{p.kg} kg</td>
                      <td className="muted small">{measureSourceLabel[p.source ?? "manual"]}</td>
                      <td style={{ textAlign: "right" }}>
                        <button className="btn btn-ghost btn-sm" type="button">
                          수정
                        </button>
                        <button className="btn btn-ghost btn-sm" type="button">
                          삭제
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </section>

        {/* 진료 이력 / 특이사항 */}
        <section className="card">
          <div className="card-head">
            <div className="seg" role="group" aria-label="기록 종류">
              <button type="button" aria-pressed={tab === "history"} onClick={() => setTab("history")}>
                진료·검사·처방 이력
              </button>
              <button type="button" aria-pressed={tab === "notes"} onClick={() => setTab("notes")}>
                건강 특이사항
              </button>
            </div>
          </div>

          {tab === "history" ? (
            <ul className="list">
              {records.map((r) => (
                <li key={r.date + r.kind} className="list-row" style={{ alignItems: "flex-start" }}>
                  <span className="date-box">
                    <span className="tiny">{Number(r.date.slice(5, 7))}월</span>
                    <b className="num">{Number(r.date.slice(8))}</b>
                  </span>
                  <div className="grow stack" style={{ gap: 4 }}>
                    <div className="row">
                      <span className={`badge ${kindBadge[r.kind]}`}>{r.kind}</span>
                      <strong>{r.summary}</strong>
                    </div>
                    <span className="muted small">
                      {r.hospital} · {r.date.slice(0, 4)}년
                    </span>
                    <ul className="small" style={{ paddingLeft: "var(--space-4)", listStyle: "disc" }}>
                      {r.items.map((it) => (
                        <li key={it}>{it}</li>
                      ))}
                    </ul>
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
              ))}
              {records.length === 0 && <p className="muted small">진료 이력이 없어요.</p>}
            </ul>
          ) : (
            <ul className="list">
              {notes.map((n) => (
                <li key={n.date} className="list-row" style={{ alignItems: "flex-start" }}>
                  <div className="grow stack" style={{ gap: 4 }}>
                    <div className="row">
                      <span className="badge">{n.type}</span>
                      <span className="muted small">{fmtDate(n.date, true)}</span>
                    </div>
                    <p>{n.text}</p>
                    {n.linked && (
                      <span className="small" style={{ color: "var(--color-accent)" }}>
                        <Icon name="link" size={12} /> {n.linked}
                      </span>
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
              ))}
              {notes.length === 0 && <p className="muted small">기록된 특이사항이 없어요. 새 특이사항은 챗봇으로 알려주세요.</p>}
            </ul>
          )}
        </section>

        <div className="notice">
          <Icon name="shield" />
          <span>
            진단서 원본은 저장하지 않아요. 글자를 읽은 뒤 연락처·주소 같은 개인정보를 가리고, 필요한 진료 항목만 정리해 보호자가 확인한 뒤 원본과 임시
            파일을 바로 폐기해요. 개인정보가 남아 있을 수 있으면 처리를 멈추고 먼저 확인을 요청해요. 크럼비는 질병 진단, 정상·이상 판정, 치료·약물 추천을 하지
            않아요.
          </span>
        </div>
      </div>
    </>
  );
}
