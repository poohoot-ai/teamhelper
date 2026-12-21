"use client";

import Link from "next/link";
import { useState } from "react";
import { LineChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { usePet } from "../../_components/MockState";
import { Modal, PageHeader } from "../../_components/ui";
import {
  calendarHref,
  fmtDate,
  healthNotes,
  healthProfile,
  measureSourceLabel,
  medicalVisits,
  shortDate,
  weights,
} from "../../_mock/data";
import { EditModal, type Field } from "./_components/EditModal";
import { ExportPdf } from "./_components/ExportPdf";

const kindBadge: Record<string, string> = { 검사: "badge-info", 접종: "badge-info" };

type Editing = { title: string; fields: Field[]; save: (v: Record<string, string>) => void };
type Deleting = { what: string; note: string; run: () => void };

export default function HealthPage() {
  const pet = usePet();
  const [tab, setTab] = useState<"notes" | "visits">("notes");
  const [ws, setWs] = useState(weights);
  const [notes, setNotes] = useState(healthNotes);
  const [visits, setVisits] = useState(medicalVisits);
  const [profile, setProfile] = useState(healthProfile);
  const [editing, setEditing] = useState<Editing | null>(null);
  const [deleting, setDeleting] = useState<Deleting | null>(null);
  const [exporting, setExporting] = useState(false);

  const sorted = [...ws].sort((a, b) => a.date.localeCompare(b.date));
  const last = sorted.at(-1);
  const prev = sorted.at(-2);
  const diff = last && prev ? last.kg - prev.kg : 0;

  return (
    <>
      <PageHeader
        title="건강관리"
        desc={`${pet.name}의 몸무게, 건강 메모, 진료 이력을 관리해요.`}
        actions={
          <>
            <button className="btn btn-outline" type="button" onClick={() => setExporting(true)}>
              <Icon name="download" /> PDF 내보내기
            </button>
            <Link href="/chat" className="btn btn-primary">
              <Icon name="file" /> 챗봇으로 건강 기록 남기기
            </Link>
          </>
        }
      />

      <div className="stack-lg">
        {/* 몸무게: 건강관리의 측정 항목은 몸무게만 있다 (FR-050, FR-051) */}
        <section className="card">
          <div className="card-head">
            <h2>몸무게 변화</h2>
            {last && (
              <span className="muted small num">
                최근 {fmtDate(last.date)} <b style={{ color: "var(--color-text)" }}>{last.kg}kg</b>
                {prev && ` · 지난 측정보다 ${diff >= 0 ? "▲" : "▼"} ${Math.abs(diff).toFixed(1)}kg`}
              </span>
            )}
          </div>
          {sorted.length > 1 ? (
            <LineChart unit="kg" series={[{ name: "몸무게", color: "var(--pet-1)", points: sorted.map((w) => ({ x: shortDate(w.date), y: w.kg })) }]} />
          ) : (
            <p className="muted small">몸무게를 두 번 이상 기록하면 그래프를 보여드려요. 챗봇에 “오늘 몸무게 4.2kg”처럼 알려주세요.</p>
          )}
          {sorted.length > 0 && (
            <div className="table-wrap" style={{ marginTop: "var(--space-4)" }}>
              <table className="table">
                <thead>
                  <tr>
                    <th>측정일</th>
                    <th>몸무게</th>
                    <th>입력 출처</th>
                    <th>
                      <span className="sr-only">관리</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {[...sorted].reverse().map((w) => (
                    <tr key={w.id}>
                      <td>{fmtDate(w.date, true)}</td>
                      <td className="num">{w.kg.toFixed(1)} kg</td>
                      <td className="muted small">{measureSourceLabel[w.source]}</td>
                      <td style={{ textAlign: "right" }}>
                        <button
                          className="btn btn-ghost btn-sm"
                          type="button"
                          aria-label={`${fmtDate(w.date)} 몸무게 수정`}
                          onClick={() =>
                            setEditing({
                              title: "몸무게 수정",
                              fields: [
                                { name: "date", label: "측정일", type: "date", value: w.date, required: true },
                                { name: "kg", label: "몸무게 (kg)", type: "number", value: String(w.kg), required: true },
                              ],
                              save: (v) => setWs((xs) => xs.map((x) => (x.id === w.id ? { ...x, date: v.date, kg: Number(v.kg) } : x))),
                            })
                          }
                        >
                          수정
                        </button>
                        <button
                          className="btn btn-ghost btn-sm"
                          type="button"
                          aria-label={`${fmtDate(w.date)} 몸무게 삭제`}
                          onClick={() =>
                            setDeleting({
                              what: `${fmtDate(w.date)} 몸무게 ${w.kg}kg`,
                              note: "그래프에서도 사라져요.",
                              run: () => setWs((xs) => xs.filter((x) => x.id !== w.id)),
                            })
                          }
                        >
                          삭제
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* 건강 프로필: 미기록은 "없음"과 구분 (FR-049) */}
        <section className="card">
          <div className="card-head">
            <h2>건강 프로필</h2>
            <button
              className="btn btn-ghost btn-sm"
              type="button"
              onClick={() =>
                setEditing({
                  title: "건강 프로필 수정",
                  fields: [
                    { name: "neutered", label: "중성화", type: "text", value: profile.neutered },
                    { name: "allergy", label: "알레르기", type: "text", value: profile.allergy, help: "확인했는데 없다면 “없음”이라고 적어주세요. 비워두면 미기록으로 표시해요." },
                    { name: "conditions", label: "기존 질환", type: "text", value: profile.conditions },
                  ],
                  save: (v) => setProfile({ neutered: v.neutered.trim(), allergy: v.allergy.trim(), conditions: v.conditions.trim() }),
                })
              }
            >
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
                {v ? (
                  <strong>{v}</strong>
                ) : (
                  <span className="badge" style={{ justifySelf: "start" }}>
                    미기록
                  </span>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* 건강 메모 (FR-053) / 진료 이력 (FR-052) */}
        <section className="card">
          <div className="seg" role="group" aria-label="기록 종류" style={{ marginBottom: "var(--space-3)" }}>
            <button type="button" aria-pressed={tab === "notes"} onClick={() => setTab("notes")}>
              건강 메모
            </button>
            <button type="button" aria-pressed={tab === "visits"} onClick={() => setTab("visits")}>
              진료 이력
            </button>
          </div>

          {tab === "notes" ? (
            <>
              <p className="help">챗봇에 말한 증상과 투약 내용이 자동으로 저장돼요. 병원 방문 횟수에는 들어가지 않아요.</p>
              <ul className="list">
                {notes.map((n) => {
                  const visit = visits.find((v) => v.id === n.visitId);
                  return (
                    <li key={n.id} className="list-row" style={{ alignItems: "flex-start" }}>
                      <div className="grow stack" style={{ gap: 4 }}>
                        <div className="row">
                          <span className="badge">{n.type}</span>
                          <span className="muted small">{fmtDate(n.date, true)}</span>
                        </div>
                        <p>{n.text}</p>
                        {visit && (
                          <span className="small muted">
                            <Icon name="link" size={12} /> {fmtDate(visit.date)} {visit.hospital} 진료와 연결됨
                          </span>
                        )}
                      </div>
                      <div className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
                        <button
                          className="icon-btn"
                          type="button"
                          aria-label={`${fmtDate(n.date)} 건강 메모 수정`}
                          onClick={() =>
                            setEditing({
                              title: "건강 메모 수정",
                              fields: [
                                { name: "date", label: "날짜", type: "date", value: n.date, required: true },
                                { name: "text", label: "내용", type: "text", value: n.text, required: true },
                              ],
                              save: (v) => setNotes((xs) => xs.map((x) => (x.id === n.id ? { ...x, date: v.date, text: v.text } : x))),
                            })
                          }
                        >
                          <Icon name="pencil" size={16} />
                        </button>
                        <button
                          className="icon-btn"
                          type="button"
                          aria-label={`${fmtDate(n.date)} 건강 메모 삭제`}
                          onClick={() =>
                            setDeleting({
                              what: `${fmtDate(n.date)} 건강 메모`,
                              note: "연결된 진료 이력은 그대로 남아요.",
                              run: () => setNotes((xs) => xs.filter((x) => x.id !== n.id)),
                            })
                          }
                        >
                          <Icon name="trash" size={16} />
                        </button>
                      </div>
                    </li>
                  );
                })}
                {notes.length === 0 && <li className="muted small">건강 메모가 없어요. 챗봇에 “오늘 기침했어”처럼 알려주세요.</li>}
              </ul>
            </>
          ) : (
            <>
              <p className="help">진료 문서에서 읽거나 직접 입력하고 보호자가 승인한 내용이에요. 승인한 진료는 병원 방문 1회로 세고, 같은 방문을 글로도 남겼다면 연결해 한 번만 세요.</p>
              <ul className="list">
                {visits.map((r) => (
                  <li key={r.id} className="list-row" style={{ alignItems: "flex-start" }}>
                    <span className="date-box">
                      <span className="tiny">{Number(r.date.slice(5, 7))}월</span>
                      <b className="num">{Number(r.date.slice(8))}</b>
                    </span>
                    <div className="grow stack" style={{ gap: 4 }}>
                      <div className="row">
                        <span className={`badge ${kindBadge[r.kind] ?? ""}`}>{r.kind}</span>
                        <strong>{r.summary}</strong>
                      </div>
                      <span className="muted small">
                        {r.hospital} · {r.date.slice(0, 4)}년 · {measureSourceLabel[r.source]} ·{" "}
                        <Link href={calendarHref({ id: r.activityId, date: r.date })} className="link">
                          병원 방문 활동과 연결됨
                        </Link>
                      </span>
                      <ul className="small" style={{ paddingLeft: "var(--space-4)", listStyle: "disc" }}>
                        {r.items.map((it) => (
                          <li key={it}>{it}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
                      <button
                        className="icon-btn"
                        type="button"
                        aria-label={`${fmtDate(r.date)} 진료 이력 수정`}
                        onClick={() =>
                          setEditing({
                            title: "진료 이력 수정",
                            fields: [
                              { name: "date", label: "진료일", type: "date", value: r.date, required: true },
                              { name: "hospital", label: "병원", type: "text", value: r.hospital, required: true },
                              { name: "summary", label: "진료 내용", type: "text", value: r.summary, required: true },
                            ],
                            save: (v) => setVisits((xs) => xs.map((x) => (x.id === r.id ? { ...x, date: v.date, hospital: v.hospital, summary: v.summary } : x))),
                          })
                        }
                      >
                        <Icon name="pencil" size={16} />
                      </button>
                      <button
                        className="icon-btn"
                        type="button"
                        aria-label={`${fmtDate(r.date)} 진료 이력 삭제`}
                        onClick={() =>
                          setDeleting({
                            what: `${fmtDate(r.date)} ${r.hospital} 진료 이력`,
                            note: "연결된 건강 메모는 남고 연결만 풀려요. 연결된 병원 방문 활동도 캘린더와 통계에 남아요. 함께 지우려면 캘린더에서 그 활동을 삭제해 주세요.",
                            run: () => {
                              setVisits((xs) => xs.filter((x) => x.id !== r.id));
                              setNotes((xs) => xs.map((x) => (x.visitId === r.id ? { ...x, visitId: null } : x)));
                            },
                          })
                        }
                      >
                        <Icon name="trash" size={16} />
                      </button>
                    </div>
                  </li>
                ))}
                {visits.length === 0 && <li className="muted small">진료 이력이 없어요. 챗봇에 진단서 사진을 올려주세요.</li>}
              </ul>
            </>
          )}
        </section>

        <div className="notice">
          <Icon name="shield" />
          <span>
            진료 문서 원본은 보관하지 않아요. 필요한 진료 항목만 저장하고 원본과 임시 파일은 바로 폐기해요. 크럼비는 질병 진단, 정상·이상 판정, 치료·투약량 추천을 하지
            않아요.
          </span>
        </div>
      </div>

      {exporting && <ExportPdf weights={ws} notes={notes} visits={visits} onClose={() => setExporting(false)} />}
      {editing && <EditModal title={editing.title} fields={editing.fields} onSave={editing.save} onClose={() => setEditing(null)} />}
      {deleting && (
        <Modal label="건강 기록 삭제" alert onClose={() => setDeleting(null)}>
          <h2>이 기록을 삭제할까요?</h2>
          <p className="muted">
            {deleting.what}을 삭제해요. {deleting.note}
          </p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setDeleting(null)}>
              취소
            </button>
            <button
              className="btn btn-danger is-filled"
              type="button"
              onClick={() => {
                deleting.run();
                setDeleting(null);
              }}
            >
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
