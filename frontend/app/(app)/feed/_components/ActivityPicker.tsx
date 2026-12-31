"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { CatChip } from "../../../_components/ui";
import { fmtDate } from "../../../_mock/data";
import { categoryOf, timeOfDayLabel, type Activity } from "../../calendar/_lib/calendar";
import styles from "../feed.module.css";
import { errorText, fetchActivities, kstDate } from "../_lib/feed";

type Props = {
  petId: string;
  /** 처음 보여줄 달 (YYYY-MM). 게시물의 활동일과 같은 달부터 찾는다 */
  initialMonth: string;
  busy: boolean;
  onPick: (activity: Activity) => void;
  onCancel: () => void;
};

const timeText = (a: Activity) => a.occurred_time ?? (a.time_of_day ? timeOfDayLabel[a.time_of_day] : "");

/** 게시물에 연결할 지난 활동을 달마다 찾아 고른다 (FR-040) */
export function ActivityPicker({ petId, initialMonth, busy, onPick, onCancel }: Props) {
  const [month, setMonth] = useState(initialMonth); // 빈 값 = 전체 기간
  const [items, setItems] = useState<Activity[] | null>(null); // null = 불러오는 중
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const request = useRef(0); // 달을 바꾼 뒤 늦게 온 이전 응답을 버린다

  const load = useCallback(
    (from: string | null) => {
      const id = ++request.current;
      if (!from) {
        setItems(null);
        setCursor(null);
      }
      setLoading(true);
      setError("");
      fetchActivities(petId, month, from)
        .then(
          (page) => {
            if (id !== request.current) return;
            setItems((prev) => (from ? [...(prev ?? []), ...page.items] : page.items));
            setCursor(page.next_cursor);
          },
          (e) => id === request.current && setError(errorText(e)),
        )
        .finally(() => id === request.current && setLoading(false));
    },
    [petId, month],
  );

  useEffect(() => {
    load(null);
    return () => {
      request.current++;
    };
  }, [load]);

  return (
    <div className="stack" style={{ gap: "var(--space-3)" }}>
      <div>
        <strong>연결할 활동을 골라 주세요</strong>
        <p className="help">연결해도 활동 횟수와 게시물의 활동일은 바뀌지 않아요.</p>
      </div>
      <div className="row">
        <label htmlFor="activity-month" className="small">
          활동한 달
        </label>
        <input
          id="activity-month"
          className="input"
          style={{ width: "auto" }}
          type="month"
          max={kstDate().slice(0, 7)}
          value={month}
          onChange={(e) => setMonth(e.target.value)}
        />
        {month && (
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setMonth("")}>
            전체 기간
          </button>
        )}
      </div>

      {items && items.length > 0 && (
        <ul className={`list ${styles.activities}`}>
          {items.map((a) => (
            <li key={a.id} className="list-row">
              <CatChip cat={categoryOf[a.activity_type]} />
              <span className="grow small">
                {a.title}
                <span className="muted num" style={{ display: "block" }}>
                  {[fmtDate(a.occurred_on, true), timeText(a)].filter(Boolean).join(" · ")}
                </span>
              </span>
              <button
                className="btn btn-outline btn-sm"
                type="button"
                disabled={busy}
                aria-label={`${fmtDate(a.occurred_on, true)} ${a.title}에 연결`}
                onClick={() => onPick(a)}
              >
                연결
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="muted small" role="status">
        {loading ? "활동을 불러오는 중이에요" : items?.length === 0 ? (month ? "이 달에는 활동이 없어요. 다른 달을 골라 보세요." : "아직 저장한 활동이 없어요.") : ""}
      </p>
      {error && (
        <p className="help is-error" role="alert">
          {error}
        </p>
      )}

      <div className="row">
        {!loading && (error || cursor) && (
          <button className="btn btn-outline btn-sm" type="button" onClick={() => load(items && cursor)}>
            {error ? "다시 시도" : "활동 더 보기"}
          </button>
        )}
        <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={onCancel}>
          취소
        </button>
      </div>
    </div>
  );
}
