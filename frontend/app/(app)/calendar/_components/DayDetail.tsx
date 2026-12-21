"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";
import { CatChip, Modal } from "../../../_components/ui";
import { TODAY, activitySourceLabel, fmtDate, hasReminder, postHref, type Activity, type OccurrenceStatus, type Schedule } from "../../../_mock/data";

const statusText: Record<OccurrenceStatus, string> = { planned: "예정", done: "완료", skipped: "건너뜀" };

type Target = { kind: "activity"; item: Activity } | { kind: "schedule"; item: Schedule };

/** 선택한 날짜의 활동·일정 상세. 일정 완료는 활동을 새로 만들지 않는다 (FR-067) */
export function DayDetail({
  date,
  focusId,
  activities,
  schedules,
  onActivities,
  onSchedules,
}: {
  date: string;
  focusId?: string;
  activities: Activity[];
  schedules: Schedule[];
  onActivities: React.Dispatch<React.SetStateAction<Activity[]>>;
  onSchedules: React.Dispatch<React.SetStateAction<Schedule[]>>;
}) {
  const { posts, setPosts } = useMockState();
  const [editing, setEditing] = useState<Target | null>(null);
  const [deleting, setDeleting] = useState<Target | null>(null);

  const patch = (id: string, next: Partial<Schedule>) => onSchedules((xs) => xs.map((x) => (x.id === id ? { ...x, ...next } : x)));

  const tools = (target: Target) => (
    <div className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
      <button className="icon-btn" type="button" aria-label={`${target.item.title} 수정`} onClick={() => setEditing(target)}>
        <Icon name="pencil" size={16} />
      </button>
      <button className="icon-btn" type="button" aria-label={`${target.item.title} 삭제`} onClick={() => setDeleting(target)}>
        <Icon name="trash" size={16} />
      </button>
    </div>
  );

  return (
    <section className="card">
      <div className="card-head">
        <h2>{fmtDate(date)}</h2>
        {date === TODAY && <span className="badge">오늘</span>}
      </div>

      {activities.length + schedules.length === 0 && <p className="muted small">이 날은 기록이나 일정이 없어요.</p>}

      <ul className="list">
        {activities.map((a) => (
          <li key={a.id} className={`list-row${a.id === focusId ? " is-selected" : ""}`} style={{ alignItems: "flex-start" }}>
            <CatChip cat={a.category} />
            <div className="grow stack" style={{ gap: 4 }}>
              <strong>{a.title}</strong>
              <span className="muted small">
                지난 활동 · {a.slot ?? "시간대 미입력"} · {activitySourceLabel[a.source]}
              </span>
              {posts
                .filter((p) => p.activityId === a.id)
                .map((p) => (
                  <Link key={p.id} href={postHref(p.id)} className="link small ellipsis">
                    {p.text || "설명 없는 사진"}
                  </Link>
                ))}
            </div>
            {tools({ kind: "activity", item: a })}
          </li>
        ))}
        {schedules.map((s) => {
          const status = s.status ?? "planned";
          const linked = activities.find((a) => a.id === s.activityId);
          const candidates = activities.filter((a) => a.category === (s.category === "vaccine" ? "vet" : s.category));
          return (
            <li key={s.id} className={`list-row${s.id === focusId ? " is-selected" : ""}`} style={{ alignItems: "flex-start" }}>
              <CatChip cat={s.category} dashed />
              <div className="grow stack" style={{ gap: 6 }}>
                <strong>{s.title}</strong>
                <span className="muted small num">
                  일정 · {s.time ?? "시간 미정"} · {statusText[status]}
                  {s.repeat && ` · ${s.repeat} 반복`}
                  {!hasReminder(s.category) && " · 알림 없음"}
                </span>
                {status === "done" &&
                  (linked ? (
                    <span className="small row">
                      <Icon name="link" size={14} /> {linked.title} 활동과 연결됨
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => patch(s.id, { activityId: undefined })}>
                        연결 해제
                      </button>
                    </span>
                  ) : candidates.length > 0 ? (
                    candidates.map((a) => (
                      <button key={a.id} className="btn btn-outline btn-sm" type="button" style={{ justifySelf: "start" }} onClick={() => patch(s.id, { activityId: a.id })}>
                        <Icon name="link" size={14} /> {a.title} 활동에 연결
                      </button>
                    ))
                  ) : (
                    <span className="help">완료로 표시해도 활동은 생기지 않아요. 다녀온 활동은 챗봇에 글로 남겨주세요.</span>
                  ))}
                <div className="row">
                  {status === "planned" ? (
                    <>
                      <button className="btn btn-secondary btn-sm" type="button" onClick={() => patch(s.id, { status: "done" })}>
                        <Icon name="check" size={16} /> 완료로 표시
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => patch(s.id, { status: "skipped" })}>
                        건너뛰기
                      </button>
                    </>
                  ) : (
                    <button className="btn btn-ghost btn-sm" type="button" onClick={() => patch(s.id, { status: "planned", activityId: undefined })}>
                      예정으로 되돌리기
                    </button>
                  )}
                </div>
              </div>
              {tools({ kind: "schedule", item: s })}
            </li>
          );
        })}
      </ul>

      <p className="help" style={{ marginTop: "var(--space-3)" }}>
        일정 완료는 통계 횟수에 들어가지 않아요. 반복 일정은 회차마다 따로 표시하고, 지정한 날이 없는 달에는 말일로 잡아요. 산책 일정은 알림을 보내지 않아요.
      </p>

      {editing && (
        <Modal label="수정" onClose={() => setEditing(null)}>
          <h2>{editing.kind === "activity" ? "활동 수정" : "일정 수정"}</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const form = new FormData(e.currentTarget);
              const title = String(form.get("title"));
              const nextDate = String(form.get("date"));
              const extra = String(form.get("extra"));
              if (editing.kind === "activity")
                onActivities((xs) => xs.map((x) => (x.id === editing.item.id ? { ...x, title, date: nextDate, slot: extra || null } : x)));
              else patch(editing.item.id, { title, date: nextDate, time: extra || null });
              setEditing(null);
            }}
          >
            <div className="field">
              <label htmlFor="ev-title">제목</label>
              <input id="ev-title" name="title" className="input" required defaultValue={editing.item.title} />
            </div>
            <div className="field">
              <label htmlFor="ev-date">날짜</label>
              <input id="ev-date" name="date" type="date" className="input" required defaultValue={editing.item.date} />
            </div>
            <div className="field">
              {editing.kind === "activity" ? (
                <>
                  <label htmlFor="ev-extra">시간대</label>
                  <select id="ev-extra" name="extra" className="input" defaultValue={editing.item.slot ?? ""}>
                    <option value="">미입력</option>
                    {["아침", "오후", "저녁"].map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </>
              ) : (
                <>
                  <label htmlFor="ev-extra">시간</label>
                  <input id="ev-extra" name="extra" type="time" className="input" defaultValue={editing.item.time ?? ""} />
                  {editing.item.repeat && <span className="help">이번 회차만 바뀌어요.</span>}
                </>
              )}
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setEditing(null)}>
                취소
              </button>
              <button className="btn btn-primary" type="submit">
                저장하기
              </button>
            </div>
          </form>
        </Modal>
      )}

      {deleting && (
        <Modal label="삭제 확인" alert onClose={() => setDeleting(null)}>
          <h2>{deleting.kind === "activity" ? "활동을 삭제할까요?" : "일정을 삭제할까요?"}</h2>
          <p className="muted">
            {deleting.kind === "activity"
              ? `${deleting.item.title} 기록이 캘린더와 통계에서 사라져요. 연결된 피드 게시물과 사진은 그대로 남아요.`
              : `${deleting.item.title} 일정과 예약된 알림이 사라져요.${deleting.item.repeat ? " 이번 회차만 삭제하고 다른 회차는 남아요." : ""}`}
          </p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setDeleting(null)}>
              취소
            </button>
            <button
              className="btn btn-danger is-filled"
              type="button"
              onClick={() => {
                const { id } = deleting.item;
                if (deleting.kind === "activity") {
                  onActivities((xs) => xs.filter((x) => x.id !== id));
                  setPosts((xs) => xs.map((x) => (x.activityId === id ? { ...x, activityId: null } : x)));
                }
                else onSchedules((xs) => xs.filter((x) => x.id !== id));
                setDeleting(null);
              }}
            >
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </section>
  );
}
