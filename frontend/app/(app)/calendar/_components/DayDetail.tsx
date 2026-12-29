"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { CatChip, Modal } from "../../../_components/ui";
import { fmtDate, postHref } from "../../../_mock/data";
import { errorText } from "../../feed/_lib/feed";
import {
  calendarApi,
  categoryOf,
  timeOfDayLabel,
  type Activity,
  type ActivityUpdate,
  type Occurrence,
  type OccurrenceUpdate,
  type TimeOfDay,
} from "../_lib/calendar";

const statusText: Record<Occurrence["status"], string> = { planned: "예정", done: "완료", skipped: "건너뜀" };
const sourceLabel: Record<Activity["input_source"], string> = { text: "글 입력", voice: "음성 입력", document: "진료 문서 승인" };

type Target = { kind: "activity"; item: Activity } | { kind: "occurrence"; item: Occurrence };

const activityTime = (a: Activity) => a.occurred_time ?? (a.time_of_day ? timeOfDayLabel[a.time_of_day] : "시간대 미입력");

/** 접종 일정은 병원 활동과 연결한다 */
const canLink = (o: Occurrence, a: Activity) => a.activity_type === (o.schedule_type === "vaccination" ? "vet" : o.schedule_type);

/** 선택한 날짜의 활동·일정 상세. 일정 완료는 활동을 새로 만들지 않는다 (FR-067) */
export function DayDetail({
  petId,
  date,
  today,
  focusId,
  loaded,
  failed,
  activities,
  occurrences,
  onChanged,
}: {
  petId: string;
  date: string;
  today: string;
  focusId?: string;
  loaded: boolean;
  failed: boolean;
  activities: Activity[];
  occurrences: Occurrence[];
  /** 저장한 뒤 달력을 다시 불러온다 */
  onChanged: () => Promise<void>;
}) {
  const [editing, setEditing] = useState<Target | null>(null);
  const [deleting, setDeleting] = useState<Target | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const close = () => {
    setEditing(null);
    setDeleting(null);
    setError("");
  };

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError("");
    try {
      await action();
      close();
      await onChanged();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const patch = (id: string, changes: OccurrenceUpdate) => run(() => calendarApi.updateOccurrence(petId, id, changes));

  const save = (target: Target, form: FormData) => {
    const title = String(form.get("title")).trim();
    const day = String(form.get("date"));
    const extra = String(form.get("extra"));
    if (target.kind === "activity") {
      const { item } = target;
      const changes: ActivityUpdate = {};
      if (title !== item.title) changes.title = title;
      if (day !== item.occurred_on) changes.occurred_on = day;
      if (extra !== (item.time_of_day ?? "")) {
        changes.time_of_day = (extra || null) as TimeOfDay | null;
        if (item.occurred_time) changes.occurred_time = null; // 바꾼 시간대와 어긋나는 시각을 남기지 않는다
      }
      return Object.keys(changes).length ? run(() => calendarApi.updateActivity(petId, item.id, changes)) : close();
    }
    const { item } = target;
    const changes: OccurrenceUpdate = {};
    if (title !== item.title) changes.title = title;
    if (day !== item.occurs_on) changes.occurs_on = day;
    if (extra !== (item.start_time ?? "")) changes.start_time = extra || null;
    return Object.keys(changes).length ? patch(item.id, changes) : close();
  };

  const remove = ({ kind, item }: Target) =>
    run(() => (kind === "activity" ? calendarApi.deleteActivity(petId, item.id) : calendarApi.deleteOccurrence(petId, item.id)));

  const tools = (target: Target) => (
    <div className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
      <button
        className="icon-btn"
        type="button"
        disabled={busy}
        aria-label={`${target.item.title} 수정`}
        onClick={() => {
          setError("");
          setEditing(target);
        }}
      >
        <Icon name="pencil" size={16} />
      </button>
      <button
        className="icon-btn"
        type="button"
        disabled={busy}
        aria-label={`${target.item.title} 삭제`}
        onClick={() => {
          setError("");
          setDeleting(target);
        }}
      >
        <Icon name="trash" size={16} />
      </button>
    </div>
  );

  const errorLine = error && (
    <p className="help is-error" role="alert">
      {error}
    </p>
  );

  return (
    <section className="card">
      <div className="card-head">
        <h2>{fmtDate(date)}</h2>
        {date === today && <span className="badge">오늘</span>}
      </div>

      {loaded
        ? activities.length + occurrences.length === 0 && <p className="muted small">이 날은 기록이나 일정이 없어요.</p>
        : !failed && (
            <p className="muted small" role="status">
              불러오는 중이에요
            </p>
          )}

      <ul className="list">
        {activities.map((a) => (
          <li key={a.id} className={`list-row${a.id === focusId ? " is-selected" : ""}`} style={{ alignItems: "flex-start" }}>
            <CatChip cat={categoryOf[a.activity_type]} />
            <div className="grow stack" style={{ gap: 4 }}>
              <strong>{a.title}</strong>
              <span className="muted small num">
                지난 활동 · {activityTime(a)} · {sourceLabel[a.input_source]}
              </span>
              {a.feed_posts.map((p, i) => (
                <Link key={p.id} href={postHref(p.id)} className="link small">
                  연결된 게시물{a.feed_posts.length > 1 && ` ${i + 1}`} 보기
                </Link>
              ))}
            </div>
            {tools({ kind: "activity", item: a })}
          </li>
        ))}
        {occurrences.map((o) => {
          const linked = o.activity;
          const candidates = activities.filter((a) => canLink(o, a));
          return (
            <li key={o.id} className={`list-row${o.id === focusId ? " is-selected" : ""}`} style={{ alignItems: "flex-start" }}>
              <CatChip cat={categoryOf[o.schedule_type]} dashed />
              <div className="grow stack" style={{ gap: 6 }}>
                <strong>{o.title}</strong>
                <span className="muted small num">
                  일정 · {o.start_time ?? "시간 미정"} · {statusText[o.status]}
                  {o.recurrence_text && ` · ${o.recurrence_text} 반복`}
                  {o.schedule_type === "walk" && " · 알림 없음"}
                </span>
                {o.status === "done" &&
                  (linked ? (
                    <span className="small row">
                      <Icon name="link" size={14} /> {activities.find((a) => a.id === linked.id)?.title ?? (linked.date ? fmtDate(linked.date) : "기존")} 활동과
                      연결됨
                      <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => patch(o.id, { activity_id: null })}>
                        연결 해제
                      </button>
                    </span>
                  ) : candidates.length > 0 ? (
                    candidates.map((a) => (
                      <button
                        key={a.id}
                        className="btn btn-outline btn-sm"
                        type="button"
                        disabled={busy}
                        style={{ justifySelf: "start" }}
                        onClick={() => patch(o.id, { activity_id: a.id })}
                      >
                        <Icon name="link" size={14} /> {a.title} 활동에 연결
                      </button>
                    ))
                  ) : (
                    <span className="help">완료로 표시해도 활동은 생기지 않아요. 다녀온 활동은 챗봇에 글로 남겨주세요.</span>
                  ))}
                <div className="row">
                  {o.status === "planned" ? (
                    <>
                      <button className="btn btn-secondary btn-sm" type="button" disabled={busy} onClick={() => patch(o.id, { status: "done" })}>
                        <Icon name="check" size={16} /> 완료로 표시
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => patch(o.id, { status: "skipped" })}>
                        건너뛰기
                      </button>
                    </>
                  ) : (
                    <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => patch(o.id, { status: "planned" })}>
                      예정으로 되돌리기
                    </button>
                  )}
                </div>
              </div>
              {tools({ kind: "occurrence", item: o })}
            </li>
          );
        })}
      </ul>

      {!editing && !deleting && errorLine}

      <p className="help" style={{ marginTop: "var(--space-3)" }}>
        일정 완료는 통계 횟수에 들어가지 않아요. 반복 일정은 회차마다 따로 표시하고, 지정한 날이 없는 달에는 말일로 잡아요. 산책 일정은 알림을 보내지 않아요.
      </p>

      {editing && (
        <Modal label="수정" onClose={close}>
          <h2>{editing.kind === "activity" ? "활동 수정" : "일정 수정"}</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              save(editing, new FormData(e.currentTarget));
            }}
          >
            <div className="field">
              <label htmlFor="ev-title">제목</label>
              <input id="ev-title" name="title" className="input" required pattern=".*\S.*" title="제목을 입력해 주세요" maxLength={60} defaultValue={editing.item.title} />
            </div>
            <div className="field">
              <label htmlFor="ev-date">날짜</label>
              {editing.kind === "activity" ? (
                <input id="ev-date" name="date" type="date" className="input" required max={today} defaultValue={editing.item.occurred_on} />
              ) : (
                <input id="ev-date" name="date" type="date" className="input" required defaultValue={editing.item.occurs_on} />
              )}
            </div>
            <div className="field">
              {editing.kind === "activity" ? (
                <>
                  <label htmlFor="ev-extra">시간대</label>
                  <select id="ev-extra" name="extra" className="input" defaultValue={editing.item.time_of_day ?? ""}>
                    <option value="">미입력</option>
                    {Object.entries(timeOfDayLabel).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                  {editing.item.occurred_time && (
                    <span className="help">시간대를 바꾸면 기록된 시각({editing.item.occurred_time})은 지워져요.</span>
                  )}
                </>
              ) : (
                <>
                  <label htmlFor="ev-extra">시간</label>
                  <input id="ev-extra" name="extra" type="time" className="input" defaultValue={editing.item.start_time ?? ""} />
                  {editing.item.is_recurring && <span className="help">이번 회차만 바뀌어요.</span>}
                </>
              )}
            </div>
            {errorLine}
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={close}>
                취소
              </button>
              <button className="btn btn-primary" type="submit" disabled={busy}>
                저장하기
              </button>
            </div>
          </form>
        </Modal>
      )}

      {deleting && (
        <Modal label="삭제 확인" alert onClose={close}>
          <h2>{deleting.kind === "activity" ? "활동을 삭제할까요?" : "일정을 삭제할까요?"}</h2>
          <p className="muted">
            {deleting.kind === "activity"
              ? `${deleting.item.title} 기록이 캘린더와 통계에서 사라져요. 연결된 피드 게시물과 사진은 그대로 남아요.`
              : `${deleting.item.title} 일정${deleting.item.schedule_type === "walk" ? "이" : "과 예약된 알림이"} 사라져요.${deleting.item.is_recurring ? " 이번 회차만 삭제하고 다른 회차는 남아요." : ""}`}
          </p>
          {errorLine}
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={close}>
              취소
            </button>
            <button className="btn btn-danger is-filled" type="button" disabled={busy} onClick={() => remove(deleting)}>
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </section>
  );
}
