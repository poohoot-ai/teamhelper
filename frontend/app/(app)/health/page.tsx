"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { LineChart } from "../../_components/Charts";
import { Icon } from "../../_components/Icon";
import { EmptyState, Modal, PageHeader } from "../../_components/ui";
import { useSession } from "../../_lib/session";
import { calendarHref, fmtDate, shortDate } from "../../_mock/data";
import { errorText } from "../feed/_lib/feed";
import { EditModal, type Field } from "./_components/EditModal";
import { VisitModal } from "./_components/VisitModal";
import {
  deleteNote,
  deleteVisit,
  deleteWeight,
  EDIT_API_READY,
  entryMethodLabel,
  fetchNotes,
  fetchProfile,
  fetchVisits,
  fetchWeights,
  itemLabel,
  noteTypeLabel,
  saveProfile,
  updateNote,
  updateVisit,
  updateWeight,
  visitTypeLabel,
  type HealthNote,
  type HealthProfile,
  type MedicalItem,
  type MedicalVisit,
  type NoteType,
  type Weight,
} from "./_lib/health";

type Records = {
  weights: Weight[]; // 측정일 순
  notes: HealthNote[]; // 최신순
  notesCursor: string | null;
  visits: MedicalVisit[]; // 최신순
  profile: HealthProfile | null; // null = 프로필 API가 아직 없음
};
type Editing = { title: string; fields: Field[]; save: (v: Record<string, string>) => Promise<void> };
type Deleting = { what: string; note: string; run: () => Promise<void> };

const CHART_POINTS = 12; // 날짜 글자가 겹치지 않는 점 개수

const replace = <T extends { id: string }>(items: T[], next: T) => items.map((x) => (x.id === next.id ? next : x));
/** 서버와 같은 순서: 날짜, 같으면 ID */
const byDate =
  <T extends { id: string }>(date: (item: T) => string) =>
  (a: T, b: T) =>
    date(a) + a.id < date(b) + b.id ? -1 : 1;
const sortWeights = (items: Weight[]) => [...items].sort(byDate((w) => w.measured_on));
const sortNotes = (items: HealthNote[]) => [...items].sort(byDate((n) => n.noted_on)).reverse();
const sortVisits = (items: MedicalVisit[]) => [...items].sort(byDate((v) => v.visited_on)).reverse();

const itemText = ({ category, name, value, unit, note }: MedicalItem) =>
  `${itemLabel[category]}: ${[name, [value, unit].filter(Boolean).join(" "), note && `(${note})`].filter(Boolean).join(" ")}`;

async function fetchRecords(petId: string): Promise<Records> {
  const [weights, notes, visits, profile] = await Promise.all([
    fetchWeights(petId),
    fetchNotes(petId, null),
    fetchVisits(petId),
    EDIT_API_READY ? fetchProfile(petId) : null,
  ]);
  return { weights, notes: notes.items, notesCursor: notes.next_cursor, visits, profile };
}

/** 건강관리: 몸무게, 건강 프로필, 건강 메모, 진료 이력. 새 기록은 챗봇에서 남긴다 (FR-047, FR-049~053) */
export default function HealthPage() {
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const [records, setRecords] = useState<Records | null>(null); // null = 불러오는 중
  const [loadFailed, setLoadFailed] = useState(false);
  const [tab, setTab] = useState<"notes" | "visits">("notes");
  const [editing, setEditing] = useState<Editing | null>(null);
  const [editingVisit, setEditingVisit] = useState<MedicalVisit | null>(null);
  const [deleting, setDeleting] = useState<Deleting | null>(null);

  const load = useCallback(() => {
    setLoadFailed(false);
    fetchRecords(petId).then(setRecords, () => setLoadFailed(true));
  }, [petId]);

  useEffect(load, [load]);

  const change = (next: (prev: Records) => Partial<Records>) => setRecords((prev) => prev && { ...prev, ...next(prev) });

  return (
    <>
      <PageHeader
        title="건강관리"
        desc="몸무게, 건강 메모, 진료 이력을 관리해요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="chat" /> 챗봇으로 건강 기록 남기기
          </Link>
        }
      />

      {loadFailed ? (
        <EmptyState
          title="건강 기록을 불러오지 못했어요"
          desc="잠시 뒤 다시 시도해 주세요."
          action={
            <button className="btn btn-primary" type="button" onClick={load}>
              다시 시도
            </button>
          }
        />
      ) : !records ? (
        <p className="muted" role="status">
          불러오는 중이에요
        </p>
      ) : (
        <div className="stack-lg">
          {!EDIT_API_READY && (
            <div className="notice">
              <Icon name="info" />
              <span>건강 프로필과 기록 수정·삭제는 준비 중이에요. 지금은 저장한 기록을 볼 수 있어요.</span>
            </div>
          )}

          <WeightSection
            weights={records.weights}
            visits={records.visits}
            onEdit={(w) =>
              setEditing({
                title: "몸무게 수정",
                fields: [
                  { name: "measured_on", label: "측정일", type: "date", value: w.measured_on, required: true },
                  { name: "weight_kg", label: "몸무게 (kg)", type: "weight", value: String(w.weight_kg), required: true },
                ],
                save: async (v) => {
                  const next = await updateWeight(petId, w.id, { measured_on: v.measured_on, weight_kg: Number(v.weight_kg) });
                  change(({ weights }) => ({ weights: sortWeights(replace(weights, next)) }));
                },
              })
            }
            onDelete={(w) =>
              setDeleting({
                what: `${fmtDate(w.measured_on, true)} 몸무게 ${w.weight_kg}kg 기록`,
                note: "그래프에서도 사라져요.",
                run: async () => {
                  await deleteWeight(petId, w.id);
                  change(({ weights }) => ({ weights: weights.filter((x) => x.id !== w.id) }));
                },
              })
            }
          />

          {records.profile && (
            <ProfileSection
              profile={records.profile}
              onEdit={(profile) =>
                setEditing({
                  title: "건강 프로필 수정",
                  fields: profileFields(profile),
                  save: async (v) => {
                    const next = await saveProfile(petId, toProfile(v));
                    change(() => ({ profile: next }));
                  },
                })
              }
            />
          )}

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
              <NoteList
                notes={records.notes}
                visits={records.visits}
                loadMore={
                  records.notesCursor
                    ? async () => {
                        const page = await fetchNotes(petId, records.notesCursor);
                        change(({ notes }) => ({
                          // 날짜를 고친 메모가 다음 쪽에 또 나올 수 있어 같은 메모는 한 번만 둔다
                          notes: sortNotes([...new Map([...notes, ...page.items].map((n) => [n.id, n])).values()]),
                          notesCursor: page.next_cursor,
                        }));
                      }
                    : null
                }
                onEdit={(n) =>
                  setEditing({
                    title: "건강 메모 수정",
                    fields: noteFields(n, records.visits),
                    save: async (v) => {
                      const next = await updateNote(petId, n.id, {
                        noted_on: v.noted_on,
                        note_type: v.note_type as NoteType,
                        content: v.content.trim(),
                        medical_visit_id: v.medical_visit_id || null,
                      });
                      change(({ notes }) => ({ notes: sortNotes(replace(notes, next)) }));
                    },
                  })
                }
                onDelete={(n) =>
                  setDeleting({
                    what: `${fmtDate(n.noted_on, true)} 건강 메모`,
                    note: n.medical_visit_id ? "연결된 진료 이력은 그대로 남아요." : "",
                    run: async () => {
                      await deleteNote(petId, n.id);
                      change(({ notes }) => ({ notes: notes.filter((x) => x.id !== n.id) }));
                    },
                  })
                }
              />
            ) : (
              <VisitList
                visits={records.visits}
                onEdit={setEditingVisit}
                onDelete={(v) =>
                  setDeleting({
                    what: `${fmtDate(v.visited_on, true)} ${v.hospital_name ?? ""} 진료 이력`,
                    note: `연결된 건강 메모는 남고 연결만 풀려요.${v.activity ? " 연결된 병원 방문 활동도 캘린더와 통계에 남아요. 함께 지우려면 캘린더에서 그 활동을 삭제해 주세요." : ""}`,
                    run: async () => {
                      await deleteVisit(petId, v);
                      const unlink = <T extends { medical_visit_id: string | null }>(x: T) =>
                        x.medical_visit_id === v.id ? { ...x, medical_visit_id: null } : x;
                      change(({ visits, notes, weights }) => ({
                        visits: visits.filter((x) => x.id !== v.id),
                        notes: notes.map(unlink),
                        weights: weights.map(unlink),
                      }));
                    },
                  })
                }
              />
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
      )}

      {editing && <EditModal title={editing.title} fields={editing.fields} onSave={editing.save} onClose={() => setEditing(null)} />}
      {editingVisit && (
        <VisitModal
          visit={editingVisit}
          onSave={async (changes) => {
            const next = await updateVisit(petId, editingVisit.id, changes);
            change(({ visits }) => ({ visits: sortVisits(replace(visits, next)) }));
          }}
          onClose={() => setEditingVisit(null)}
        />
      )}
      {deleting && <DeleteModal {...deleting} onClose={() => setDeleting(null)} />}
    </>
  );
}

function RowActions({ what, onEdit, onDelete }: { what: string; onEdit: () => void; onDelete: () => void }) {
  if (!EDIT_API_READY) return null;
  return (
    <div className="row" style={{ flexWrap: "nowrap", gap: 0, justifyContent: "flex-end" }}>
      <button className="icon-btn" type="button" aria-label={`${what} 수정`} onClick={onEdit}>
        <Icon name="pencil" size={16} />
      </button>
      <button className="icon-btn" type="button" aria-label={`${what} 삭제`} onClick={onDelete}>
        <Icon name="trash" size={16} />
      </button>
    </div>
  );
}

/** 몸무게: 건강관리의 측정 항목은 몸무게만 있다. 값과 날짜만 보여주고 판정하지 않는다 (FR-050, FR-051) */
function WeightSection({
  weights,
  visits,
  onEdit,
  onDelete,
}: {
  weights: Weight[];
  visits: MedicalVisit[];
  onEdit: (w: Weight) => void;
  onDelete: (w: Weight) => void;
}) {
  const last = weights.at(-1);
  const prev = weights.at(-2);
  const diff = last && prev ? Math.round((last.weight_kg - prev.weight_kg) * 100) / 100 : 0;
  const shown = weights.slice(-CHART_POINTS);
  // 해가 바뀌면 같은 월·일이 겹칠 수 있어 연도를 붙인다
  const manyYears = shown.length > 0 && shown[0].measured_on.slice(0, 4) !== last?.measured_on.slice(0, 4);
  const points = shown.map((w) => ({
    x: (manyYears ? `${w.measured_on.slice(2, 4)}.` : "") + shortDate(w.measured_on),
    y: w.weight_kg,
  }));

  /** 진료 기록에서 온 몸무게는 문서에서 읽었는지 직접 입력했는지 구분한다. 진료를 지웠으면 알 수 없다 */
  const sourceLabel = (w: Weight) => {
    if (w.source === "chat") return "챗봇 입력";
    const visit = visits.find((v) => v.id === w.medical_visit_id);
    return visit ? { extracted: "진료 문서 추출", manual: "직접 입력" }[visit.entry_method] : "진료 기록";
  };

  return (
    <section className="card">
      <div className="card-head">
        <h2>몸무게 변화</h2>
        {last && (
          <span className="muted small num">
            최근 {fmtDate(last.measured_on)} <b style={{ color: "var(--color-text)" }}>{last.weight_kg}kg</b>
            {prev && (diff === 0 ? " · 지난 측정과 같아요" : ` · 지난 측정보다 ${diff > 0 ? "▲" : "▼"} ${Math.abs(diff)}kg`)}
          </span>
        )}
      </div>
      {points.length > 1 ? (
        <>
          <LineChart unit="kg" series={[{ name: "몸무게", color: "var(--pet-1)", points }]} />
          {weights.length > CHART_POINTS && <p className="help">그래프에는 최근 {CHART_POINTS}번의 측정을 보여드려요. 전체 기록은 표에 있어요.</p>}
        </>
      ) : (
        <p className="muted small">몸무게를 두 번 이상 기록하면 그래프를 보여드려요. 챗봇에 “오늘 몸무게 4.2kg”처럼 알려주세요.</p>
      )}
      {weights.length > 0 && (
        <div className="table-wrap" style={{ marginTop: "var(--space-4)", maxHeight: 420, overflowY: "auto" }}>
          <table className="table">
            <thead>
              <tr>
                <th>측정일</th>
                <th>몸무게</th>
                <th>입력 출처</th>
                {EDIT_API_READY && (
                  <th>
                    <span className="sr-only">관리</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {[...weights].reverse().map((w) => (
                <tr key={w.id}>
                  <td>{fmtDate(w.measured_on, true)}</td>
                  <td className="num">{w.weight_kg} kg</td>
                  <td className="muted small">{sourceLabel(w)}</td>
                  {EDIT_API_READY && (
                    <td>
                      <RowActions what={`${fmtDate(w.measured_on)} 몸무게`} onEdit={() => onEdit(w)} onDelete={() => onDelete(w)} />
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

const statusText = (status: HealthProfile["allergy_status"], note: string | null) => (status === "exists" ? note : status && "없음");

/** 건강 프로필: 미기록을 "없음"으로 보여주지 않는다 (FR-049, NFR-018) */
function ProfileSection({ profile, onEdit }: { profile: HealthProfile; onEdit: (p: HealthProfile) => void }) {
  const rows = [
    ["중성화", profile.is_neutered === null ? null : profile.is_neutered ? "했어요" : "하지 않았어요"],
    ["알레르기", statusText(profile.allergy_status, profile.allergy_note)],
    ["기존 질환", statusText(profile.condition_status, profile.condition_note)],
  ];
  return (
    <section className="card">
      <div className="card-head">
        <h2>건강 프로필</h2>
        <button className="btn btn-ghost btn-sm" type="button" onClick={() => onEdit(profile)}>
          <Icon name="pencil" size={16} /> 수정
        </button>
      </div>
      <div className="grid-3">
        {rows.map(([label, value]) => (
          <div key={label} className="stack" style={{ gap: 2 }}>
            <span className="muted small">{label}</span>
            {value ? (
              <strong>{value}</strong>
            ) : (
              <span className="badge" style={{ justifySelf: "start" }}>
                미기록
              </span>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}

function profileFields(p: HealthProfile): Field[] {
  const status = (name: string, label: string, value: string | null, note: string | null): Field[] => [
    { name, label, type: "select", value: value ?? "", options: [["", "미기록"], ["none", "없음 (확인했어요)"], ["exists", "있음"]] },
    { name: `${name}_note`, label: `${label} 내용`, type: "text", value: note ?? "", required: true, maxLength: 200, when: [name, "exists"] },
  ];
  return [
    {
      name: "neutered",
      label: "중성화",
      type: "select",
      value: p.is_neutered === null ? "" : String(p.is_neutered),
      options: [["", "미기록"], ["true", "했어요"], ["false", "하지 않았어요"]],
    },
    ...status("allergy", "알레르기", p.allergy_status, p.allergy_note),
    ...status("condition", "기존 질환", p.condition_status, p.condition_note),
  ];
}

const toProfile = (v: Record<string, string>): HealthProfile => ({
  is_neutered: v.neutered === "" ? null : v.neutered === "true",
  allergy_status: (v.allergy || null) as HealthProfile["allergy_status"],
  allergy_note: v.allergy === "exists" ? v.allergy_note.trim() : null,
  condition_status: (v.condition || null) as HealthProfile["condition_status"],
  condition_note: v.condition === "exists" ? v.condition_note.trim() : null,
});

const visitName = (v: MedicalVisit) => `${fmtDate(v.visited_on, true)} ${v.hospital_name ?? "병원 미기록"}`;

const noteFields = (n: HealthNote, visits: MedicalVisit[]): Field[] => [
  { name: "noted_on", label: "날짜", type: "date", value: n.noted_on, required: true },
  { name: "note_type", label: "종류", type: "select", value: n.note_type, options: Object.entries(noteTypeLabel) },
  { name: "content", label: "내용", type: "textarea", value: n.content, required: true, maxLength: 2000 },
  {
    name: "medical_visit_id",
    label: "연결할 진료",
    type: "select",
    value: n.medical_visit_id ?? "",
    options: [["", "연결 안 함"], ...visits.map((v): [string, string] => [v.id, `${visitName(v)} · ${v.summary}`])],
    help: "진료와 연결해도 병원 방문 횟수는 늘지 않아요.",
  },
];

/** 건강 메모 (FR-053) */
function NoteList({
  notes,
  visits,
  loadMore,
  onEdit,
  onDelete,
}: {
  notes: HealthNote[];
  visits: MedicalVisit[];
  loadMore: (() => Promise<void>) | null;
  onEdit: (n: HealthNote) => void;
  onDelete: (n: HealthNote) => void;
}) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const more = async () => {
    setLoading(true);
    setError("");
    try {
      await loadMore?.();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <p className="help">챗봇에 말한 증상과 투약 내용이 자동으로 저장돼요. 병원 방문 횟수에는 들어가지 않아요.</p>
      <ul className="list">
        {notes.map((n) => {
          const visit = visits.find((v) => v.id === n.medical_visit_id);
          return (
            <li key={n.id} className="list-row" style={{ alignItems: "flex-start" }}>
              <div className="grow stack" style={{ gap: 4 }}>
                <div className="row">
                  <span className="badge">{noteTypeLabel[n.note_type]}</span>
                  <span className="muted small">{fmtDate(n.noted_on, true)}</span>
                </div>
                <p style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{n.content}</p>
                {visit && (
                  <span className="small muted">
                    <Icon name="link" size={12} /> {visitName(visit)} 진료와 연결됨
                  </span>
                )}
              </div>
              <RowActions what={`${fmtDate(n.noted_on)} 건강 메모`} onEdit={() => onEdit(n)} onDelete={() => onDelete(n)} />
            </li>
          );
        })}
        {notes.length === 0 && <li className="muted small">건강 메모가 없어요. 챗봇에 “오늘 기침했어”처럼 알려주세요.</li>}
      </ul>
      {error && (
        <p className="help is-error" role="alert">
          {error}
        </p>
      )}
      {loadMore && (
        <button className="btn btn-outline btn-sm" type="button" disabled={loading} onClick={more}>
          {loading ? "불러오는 중" : "더 보기"}
        </button>
      )}
    </>
  );
}

/** 진료 이력 (FR-052). 문서에서 읽은 기록과 직접 입력한 기록을 구분한다 (NFR-014) */
function VisitList({ visits, onEdit, onDelete }: { visits: MedicalVisit[]; onEdit: (v: MedicalVisit) => void; onDelete: (v: MedicalVisit) => void }) {
  return (
    <>
      <p className="help">
        진료 문서에서 읽거나 직접 입력하고 보호자가 승인한 내용이에요. 승인한 진료는 병원 방문 1회로 세고, 같은 방문을 글로도 남겼다면 연결해 한 번만 세요.
      </p>
      <ul className="list">
        {visits.map((v) => (
          <li key={v.id} className="list-row" style={{ alignItems: "flex-start" }}>
            <span className="date-box">
              <span className="tiny">{Number(v.visited_on.slice(5, 7))}월</span>
              <b className="num">{Number(v.visited_on.slice(8))}</b>
            </span>
            <div className="grow stack" style={{ gap: 4 }}>
              <div className="row">
                <span className="badge badge-info">{visitTypeLabel[v.visit_type]}</span>
                <strong>{v.summary}</strong>
              </div>
              <span className="muted small">
                {v.hospital_name ?? "병원 미기록"} · {v.visited_on.slice(0, 4)}년 · {entryMethodLabel[v.entry_method]}
                {v.activity && (
                  <>
                    {" · "}
                    <Link href={calendarHref({ id: v.activity.id, date: v.activity.date ?? v.visited_on })} className="link">
                      병원 방문 활동과 연결됨
                    </Link>
                  </>
                )}
              </span>
              {v.items.length > 0 && (
                <ul className="small" style={{ paddingLeft: "var(--space-4)", listStyle: "disc" }}>
                  {v.items.map((item, i) => (
                    <li key={i}>{itemText(item)}</li>
                  ))}
                </ul>
              )}
            </div>
            <RowActions what={`${fmtDate(v.visited_on)} 진료 이력`} onEdit={() => onEdit(v)} onDelete={() => onDelete(v)} />
          </li>
        ))}
        {visits.length === 0 && <li className="muted small">승인한 진료 이력이 없어요.</li>}
      </ul>
    </>
  );
}

function DeleteModal({ what, note, run, onClose }: Deleting & { onClose: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const close = () => !busy && onClose();

  const confirm = async () => {
    setBusy(true);
    setError("");
    try {
      await run();
      onClose();
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  };

  return (
    <Modal label="건강 기록 삭제" alert onClose={close}>
      <h2>이 기록을 삭제할까요?</h2>
      <p className="muted">
        {what}을 삭제해요. {note}
      </p>
      {error && (
        <div className="notice is-danger" role="alert">
          <Icon name="alert" />
          <span>{error}</span>
        </div>
      )}
      <div className="row" style={{ justifyContent: "flex-end" }}>
        <button className="btn btn-ghost" type="button" disabled={busy} onClick={close}>
          취소
        </button>
        <button className="btn btn-danger is-filled" type="button" disabled={busy} onClick={confirm}>
          {busy ? "삭제하는 중" : "삭제하기"}
        </button>
      </div>
    </Modal>
  );
}
