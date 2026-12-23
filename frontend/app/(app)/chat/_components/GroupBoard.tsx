"use client";

import { useRef, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { fmtDate } from "../../../_mock/data";
import { FeedPhoto } from "../../feed/_components/FeedPhoto";
import { errorText, kstDate } from "../../feed/_lib/feed";
import { MAX_LENGTH } from "../_lib/chat";
import { confirmGroups, type ActivityType, type PhotoGroup, type PhotoUpload } from "../_lib/photos";
import styles from "./photos.module.css";

type Group = PhotoGroup & { id: number };

const activityLabel: Record<ActivityType, string> = { walk: "산책", vet: "병원", grooming: "미용", other: "기타 활동" };
const choices: (ActivityType | null)[] = ["walk", "vet", "grooming", null];

/** 사진을 상황별로 나눈 초안을 고치고 저장한다. 저장하기 전에는 게시물도 활동도 만들지 않는다 (FR-036) */
export function GroupBoard({
  petId,
  upload,
  cancelling,
  onCancel,
  onRefresh,
}: {
  petId: string;
  upload: PhotoUpload;
  cancelling: boolean;
  onCancel: () => void;
  onRefresh: () => Promise<PhotoUpload | null>;
}) {
  const { photos } = upload;
  const [groups, setGroups] = useState<Group[]>(() => upload.groups.map((g, id) => ({ ...g, id })));
  const [picked, setPicked] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const nextId = useRef(upload.groups.length);
  const lastRequest = useRef({ body: "", key: "" });
  const busy = saving || cancelling;

  const inOrder = (ids: string[]) => photos.filter((p) => ids.includes(p.id));

  /** 고른 사진을 옮긴다. 사진이 남지 않은 상황은 없앤다 */
  const move = (targetId: number, all: Group[]) => {
    setGroups(
      all
        .map((g) => {
          const rest = g.photo_ids.filter((id) => !picked.includes(id));
          return { ...g, photo_ids: g.id === targetId ? inOrder([...rest, ...picked]).map((p) => p.id) : rest };
        })
        .filter((g) => g.photo_ids.length > 0),
    );
    setPicked([]);
  };

  const split = () => {
    const from = groups.find((g) => g.photo_ids.includes(picked[0]));
    if (!from) return;
    const id = nextId.current++;
    move(id, [
      ...groups,
      { id, photo_ids: [], label: "", content: null, activity_type: null, activity_key: null, activity_date: from.activity_date, uncertain: false },
    ]);
  };

  const merge = () => {
    // 같은 글이 두 번 들어가지 않게 하고, 활동은 먼저 나온 것 하나만 남긴다
    const texts = [...new Set(groups.map((g) => g.content?.trim()).filter(Boolean))];
    const base = groups.find((g) => g.activity_type) ?? groups[0];
    setGroups([{ ...base, photo_ids: photos.map((p) => p.id), content: texts.join("\n") || null, uncertain: false }]);
    setPicked([]);
  };

  const patch = (id: number, next: Partial<Group>) => setGroups((xs) => xs.map((g) => (g.id === id ? { ...g, ...next } : g)));

  const save = async () => {
    const input = groups.map(({ photo_ids, content, activity_type, activity_key, activity_date }) => ({
      photo_ids,
      content: content?.trim() || null,
      activity_type,
      activity_key,
      activity_date,
    }));
    const body = JSON.stringify(input);
    if (lastRequest.current.body !== body) lastRequest.current = { body, key: crypto.randomUUID() };
    setSaving(true);
    setError(null);
    try {
      await confirmGroups(petId, upload.id, input, lastRequest.current.key);
      await onRefresh();
    } catch (e) {
      // 저장된 뒤 응답만 끊겼을 수 있어 최신 상태를 먼저 확인한다
      const latest = await onRefresh();
      if (latest?.status !== "completed") setError(errorText(e));
    } finally {
      setSaving(false);
    }
  };

  /** 같은 활동으로 묶여 1회로 세는 앞 상황의 번호 */
  const sharedWith = (g: Group, index: number) =>
    g.activity_type && g.activity_key ? groups.slice(0, index).findIndex((x) => x.activity_type && x.activity_key === g.activity_key) + 1 : 0;

  return (
    <div className={`proposal ${styles.board}`}>
      <div className="row between">
        <strong>상황 {groups.length}개</strong>
        <span className="badge badge-proposal">
          <Icon name="pencil" size={12} /> 초안
        </span>
      </div>
      <p className="help">
        맞는지 확인해 주세요.{photos.length > 1 && " 사진을 눌러 고른 뒤 다른 상황으로 옮기거나 따로 나눌 수 있어요."}
      </p>
      {groups.map((g, i) => {
        const shared = sharedWith(g, i);
        const options = g.activity_type === "other" ? (["other", ...choices] as const) : choices;
        return (
          <section key={g.id} className={styles.group} aria-label={`상황 ${i + 1}`}>
            <div className="row between">
              <span className="row">
                <strong className="num">
                  상황 {i + 1} · {g.photo_ids.length}장
                </strong>
                {g.uncertain && <span className="badge">확인 필요</span>}
              </span>
              {picked.some((id) => !g.photo_ids.includes(id)) && (
                <button className="btn btn-outline btn-sm" type="button" disabled={busy} onClick={() => move(g.id, groups)}>
                  고른 사진을 여기로
                </button>
              )}
            </div>
            <div className={styles.photos}>
              {inOrder(g.photo_ids).map((p) => {
                const no = photos.indexOf(p) + 1;
                const check = p.review_status !== "passed";
                return (
                  <button
                    key={p.id}
                    type="button"
                    className={styles.photo}
                    aria-pressed={picked.includes(p.id)}
                    aria-label={`${no}번 사진${check ? ", 확인 필요" : ""}`}
                    disabled={busy}
                    onClick={() => setPicked((xs) => (xs.includes(p.id) ? xs.filter((x) => x !== p.id) : [...xs, p.id]))}
                  >
                    <span className={styles.thumb}>
                      <FeedPhoto src={p.thumbnail_url} alt="" />
                    </span>
                    <span className="tiny num">
                      {no}번{check && " 확인 필요"}
                    </span>
                  </button>
                );
              })}
            </div>
            <div className="field">
              <label htmlFor={`group-${upload.id}-${g.id}`}>설명 (선택)</label>
              <textarea
                id={`group-${upload.id}-${g.id}`}
                className="input"
                rows={1}
                maxLength={MAX_LENGTH}
                style={{ padding: "var(--space-3) var(--space-4)", resize: "vertical" }}
                disabled={busy}
                value={g.content ?? ""}
                onChange={(e) => patch(g.id, { content: e.target.value })}
              />
            </div>
            <div className="chip-row" role="group" aria-label={`상황 ${i + 1} 활동`}>
              {options.map((type) => (
                <button
                  key={type ?? "none"}
                  type="button"
                  className={`chip${g.activity_type === type ? " is-on" : ""}`}
                  aria-pressed={g.activity_type === type}
                  disabled={busy}
                  // 활동을 바꾸면 다른 상황과 묶여 있던 활동에서 떼어 따로 센다
                  onClick={() => g.activity_type !== type && patch(g.id, { activity_type: type, activity_key: null })}
                >
                  {type ? activityLabel[type] : "활동 없음"}
                </button>
              ))}
            </div>
            <p className="help">
              활동일 {fmtDate(g.activity_date, true)}
              {shared > 0 && ` · 상황 ${shared}과 같은 활동이라 1회로 세요.`}
            </p>
          </section>
        );
      })}
      {photos.length > 1 && (
        <div className="row">
          <button
            className="btn btn-secondary btn-sm"
            type="button"
            disabled={busy || picked.length === 0 || picked.length === photos.length}
            onClick={split}
          >
            고른 사진 {picked.length}장 따로 나누기
          </button>
          <button className="btn btn-secondary btn-sm" type="button" disabled={busy || groups.length < 2} onClick={merge}>
            모두 하나로 합치기
          </button>
        </div>
      )}
      {error && (
        <p className="help is-error" role="alert">
          {error} 다시 눌러도 같은 기록이 두 번 저장되지 않아요.
        </p>
      )}
      <div className="row">
        <button className="btn btn-primary btn-sm" type="button" disabled={busy} onClick={save}>
          {saving ? "저장하는 중" : "이대로 저장하기"}
        </button>
        <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={onCancel}>
          저장 안 함
        </button>
      </div>
      <p className="help">
        확인하기 전에는 게시물도 활동도 저장하지 않아요. {fmtDate(kstDate(upload.expires_at))}까지 저장하지 않으면 올린 사진을 지워요.
      </p>
    </div>
  );
}
