"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { Tag } from "../../../_components/ui";
import { useSession } from "../../../_lib/session";
import { calendarHref, fmtDate } from "../../../_mock/data";
import styles from "../feed.module.css";
import {
  deletePhoto,
  deletePost,
  errorText,
  fetchPost,
  isNotFound,
  kstDate,
  linkActivity,
  unlinkActivity,
  updatePost,
  updateTakenOn,
  type FeedPost,
  type FeedPostUpdate,
} from "../_lib/feed";
import { ActivityPicker } from "./ActivityPicker";
import { PhotoCarousel } from "./PhotoCarousel";

export type View = "detail" | "edit" | "date" | "link" | "photo" | "delete";

const MAX_TEXT = 2000;
const MAX_TAGS = 10;
const MAX_TAG_LENGTH = 20;

const parseTags = (value: string) => [
  ...new Set(
    value
      .split(",")
      .map((t) => t.trim().replace(/^#/, "").trim())
      .filter(Boolean),
  ),
];

type Props = {
  post: FeedPost;
  petName: string | null;
  view: View;
  setView: (next: View) => void;
  onChanged: (post: FeedPost) => void;
  onDeleted: (id: string) => void;
  onClose: () => void;
};

/** 게시물 상세: 왼쪽에 사진, 오른쪽에 글과 기록 정보. 조회, 글·태그·활동일·촬영일 수정, 활동 연결·해제, 사진 1장과 게시물 삭제 (FR-029, FR-031~FR-034, FR-040) */
export function PostDetail({ post, petName, view, setView, onChanged, onDeleted, onClose }: Props) {
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const [index, setIndex] = useState(0);
  const [text, setText] = useState("");
  const [tags, setTags] = useState("");
  const [date, setDate] = useState("");
  const [takenOn, setTakenOn] = useState("");
  const [removeActivity, setRemoveActivity] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const { activity, photos } = post;
  const photo = photos.at(index);
  const onlyPhoto = photos.length === 1 && !post.content; // 지우면 빈 게시물이 되므로 게시물 삭제만 제공한다

  const go = (next: View) => {
    setError("");
    setView(next);
  };

  const openEdit = () => {
    setText(post.content ?? "");
    setTags(post.tags.join(", "));
    setDate(post.activity_date);
    setTakenOn(photo?.taken_on ?? "");
    go("edit");
  };

  const nextTags = parseTags(tags);
  const tagsOk = nextTags.length <= MAX_TAGS && nextTags.every((t) => t.length <= MAX_TAG_LENGTH);
  const hasBody = text.trim() !== "" || photos.length > 0;
  const canSave = hasBody && tagsOk && !busy;
  const dateChanged = date !== post.activity_date;

  /** withActivity: 활동 날짜도 바꿀지. 물어볼 필요가 없으면 null */
  const save = async (withActivity: boolean | null) => {
    const changes: FeedPostUpdate = {};
    if (text.trim() !== (post.content ?? "")) changes.content = text.trim() || null;
    if (nextTags.join() !== post.tags.join()) changes.tags = nextTags;
    if (dateChanged) changes.activity_date = date;
    if (withActivity !== null) changes.update_linked_activity = withActivity;
    const postChanged = Object.keys(changes).length > 0;
    const takenChanged = photo !== undefined && takenOn !== (photo.taken_on ?? "");
    if (!postChanged && !takenChanged) return go("detail");

    setBusy(true);
    setError("");
    let saved = post; // 촬영일만 저장되고 게시물 수정이 실패해도 저장된 값은 화면에 반영한다
    try {
      if (takenChanged) {
        const updated = await updateTakenOn(petId, photo.id, takenOn || null);
        saved = { ...post, photos: photos.map((p) => (p.id === updated.id ? updated : p)) };
      }
      if (postChanged) saved = await updatePost(petId, post.id, changes);
      setMessage(
        withActivity ? "게시물과 활동 날짜를 함께 바꿨어요." : withActivity === false ? "게시물 날짜만 바꿨어요. 활동 날짜는 그대로예요." : "수정했어요.",
      );
      go("detail");
    } catch (e) {
      setError(saved === post ? errorText(e) : `촬영일은 바꿨지만 나머지는 저장하지 못했어요. ${errorText(e)}`);
    } finally {
      if (saved !== post) onChanged(saved);
      setBusy(false);
    }
  };

  /** activityId가 null이면 연결을 푼다. 어느 쪽이든 활동 횟수는 그대로다 */
  const changeLink = async (activityId: string | null) => {
    setBusy(true);
    setError("");
    try {
      if (activityId) onChanged(await linkActivity(petId, post.id, activityId));
      else {
        await unlinkActivity(petId, post.id);
        onChanged({ ...post, activity: null });
      }
      setMessage(activityId ? "활동에 연결했어요. 활동 횟수는 그대로예요." : "연결만 풀었어요. 활동 기록과 횟수는 그대로예요.");
      go("detail");
    } catch (e) {
      if (!isNotFound(e)) return setError(errorText(e));
      // 다른 탭에서 게시물이나 활동을 지웠을 수 있다. 게시물이 남아 있으면 활동이 없어진 것이다
      await fetchPost(petId, post.id).then(
        (fresh) => {
          onChanged(fresh);
          setError("이미 삭제한 활동이에요. 다른 활동을 골라 주세요.");
        },
        (failed) => (isNotFound(failed) ? onDeleted(post.id) : setError(errorText(failed))),
      );
    } finally {
      setBusy(false);
    }
  };

  const removePhoto = async () => {
    if (!photo) return;
    setBusy(true);
    setError("");
    try {
      await deletePhoto(petId, photo.id).catch((e) => {
        if (!isNotFound(e)) throw e; // 다른 탭에서 이미 지웠을 수 있어 아래에서 확인한다
      });
      // 다른 탭에서 글이나 사진을 바꿨을 수 있으므로 남은 내용은 서버에서 다시 받는다
      const fresh = await fetchPost(petId, post.id);
      if (fresh.photos.some((p) => p.id === photo.id)) {
        setError("사진을 삭제하지 못했어요. 잠시 뒤 다시 시도해 주세요.");
        return;
      }
      setIndex(Math.max(0, Math.min(index, fresh.photos.length - 1)));
      onChanged(fresh);
      setMessage("사진 1장을 삭제했어요.");
      go("detail");
    } catch (e) {
      if (isNotFound(e)) return onDeleted(post.id); // 빈 게시물이 되어 함께 지워졌다
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    setBusy(true);
    setError("");
    try {
      await deletePost(petId, post.id, activity ? removeActivity : null);
      onDeleted(post.id);
    } catch (e) {
      if (isNotFound(e)) return onDeleted(post.id); // 다른 탭에서 이미 지웠다
      setError(errorText(e));
      setBusy(false);
    }
  };

  return (
    <>
      {photo ? (
        <PhotoCarousel photos={photos} index={index} onIndex={setIndex} locked={view !== "detail"} />
      ) : (
        <div className={styles.stage}>
          <p className={styles.stageNote}>{post.content}</p>
        </div>
      )}
      <div className={styles.panel}>
        <div className={styles.panelHead}>
          <div className={styles.panelTitle}>
            <h2>{view === "edit" || view === "date" ? "게시물 수정" : view === "link" ? "활동 연결" : (petName ?? "게시물")}</h2>
            <p className="muted small num">{fmtDate(post.activity_date, true)}</p>
          </div>
          <button className="icon-btn" type="button" aria-label="닫기" onClick={onClose}>
            <Icon name="x" />
          </button>
        </div>

        <div className={styles.panelBody}>
          {message && view === "detail" && (
            <div className="notice" role="status">
              <Icon name="check" />
              <span>{message}</span>
            </div>
          )}
          {error && (
            <div className="notice is-danger" role="alert">
              <Icon name="alert" />
              <span>{error}</span>
            </div>
          )}

          {view === "edit" && (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                if (!canSave) return;
                if (dateChanged && activity) go("date");
                else save(null);
              }}
            >
              <div className="field">
                <label htmlFor="post-text">기록 {photo ? "(선택)" : "(필수)"}</label>
                <textarea
                  id="post-text"
                  className="input"
                  rows={3}
                  maxLength={MAX_TEXT}
                  style={{ padding: "var(--space-3) var(--space-4)", resize: "vertical" }}
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="어디서 무엇을 했나요?"
                />
                {!hasBody && (
                  <span className="help is-error" role="alert">
                    사진이 없는 게시물에는 글이 있어야 해요.
                  </span>
                )}
              </div>
              <div className="field">
                <label htmlFor="post-tags">태그 (선택, 쉼표로 구분)</label>
                <input id="post-tags" className="input" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="공원, 낮잠" />
                {tagsOk ? (
                  <span className="help">태그를 바꿔도 활동 횟수는 바뀌지 않아요.</span>
                ) : (
                  <span className="help is-error" role="alert">
                    태그는 {MAX_TAGS}개까지, 하나에 {MAX_TAG_LENGTH}자까지 적을 수 있어요.
                  </span>
                )}
              </div>
              <div className="field">
                <label htmlFor="post-date">활동일</label>
                <input id="post-date" className="input" type="date" required max={kstDate()} value={date} onChange={(e) => setDate(e.target.value)} />
              </div>
              {photo && (
                <div className="field">
                  <label htmlFor="photo-taken-on">{photos.length > 1 ? `${index + 1}번째 사진의 촬영일` : "촬영일"} (선택)</label>
                  <input id="photo-taken-on" className="input" type="date" max={kstDate()} value={takenOn} onChange={(e) => setTakenOn(e.target.value)} />
                  <span className="help">참고값이에요. 촬영일을 바꿔도 활동일은 그대로예요.</span>
                </div>
              )}
              <div className="row">
                <button className="btn btn-primary" type="submit" disabled={!canSave}>
                  {busy ? "저장하는 중" : "저장하기"}
                </button>
                <button className="btn btn-ghost" type="button" disabled={busy} onClick={() => go("detail")}>
                  취소
                </button>
              </div>
            </form>
          )}

          {view === "date" && (
            <div className="notice is-warm">
              <Icon name="info" />
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <span>
                  게시물 날짜를 <b>{fmtDate(date, true)}</b>로 바꿔요. 연결된 활동의 날짜도 함께 바꿀까요? 함께 바꾸면 캘린더와 통계에도 반영돼요. 이 활동에 연결된 다른 게시물의 날짜는 그대로예요.
                </span>
                <div className="row">
                  <button className="btn btn-primary btn-sm" type="button" disabled={busy} onClick={() => save(true)}>
                    활동 날짜도 변경
                  </button>
                  <button className="btn btn-outline btn-sm" type="button" disabled={busy} onClick={() => save(false)}>
                    게시물만 변경
                  </button>
                  <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => go("edit")}>
                    이전
                  </button>
                </div>
              </div>
            </div>
          )}

          {view === "link" && (
            <ActivityPicker petId={petId} initialMonth={post.activity_date.slice(0, 7)} busy={busy} onPick={(a) => changeLink(a.id)} onCancel={() => go("detail")} />
          )}

          {(view === "detail" || view === "photo" || view === "delete") && (
            <>
              {/* 글만 있는 게시물은 왼쪽 종이에 이미 글이 보인다 */}
              {photo &&
                (post.content ? (
                  <p className={styles.text}>{post.content}</p>
                ) : (
                  <p className="muted small">설명 없이 올린 사진이에요. 장소나 한 일을 적어두면 나중에 찾기 쉬워요.</p>
                ))}
              {post.tags.length > 0 && (
                <div className="row">
                  {post.tags.map((t) => (
                    <Tag key={t}>{t}</Tag>
                  ))}
                </div>
              )}
              <div className="card stack" style={{ background: "var(--color-surface-muted)", gap: "var(--space-2)" }}>
                <div className="row between small">
                  <span className="muted">활동일</span>
                  <span className="row" style={{ gap: 6 }}>
                    {fmtDate(post.activity_date, true)}
                    <span className="badge">{post.activity_date_source === "posting_default" ? "게시일 기본값" : "직접 지정"}</span>
                  </span>
                </div>
                {photo && (
                  <div className="row between small">
                    <span className="muted">{photos.length > 1 ? "이 사진의 촬영일" : "촬영일"} (참고값)</span>
                    {photo.taken_on ? (
                      <span className="row" style={{ gap: 6 }}>
                        {fmtDate(photo.taken_on, true)}
                        <span className="badge">{photo.taken_source === "user" ? "직접 입력" : "사진 정보"}</span>
                      </span>
                    ) : (
                      <span className="muted">확인 안 됨</span>
                    )}
                  </div>
                )}
                <div className="row between small">
                  <span className="muted">게시일</span>
                  <span>{fmtDate(kstDate(post.posted_at), true)}</span>
                </div>
                <div className="row between small">
                  <span className="muted">연결된 활동</span>
                  {activity ? (
                    <span className="row" style={{ gap: 6 }}>
                      <Link className="link" href={calendarHref({ id: activity.id, date: activity.date ?? post.activity_date })}>
                        {fmtDate(activity.date ?? post.activity_date)} 활동 보기
                      </Link>
                      {view === "detail" && (
                        <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => changeLink(null)}>
                          연결 해제
                        </button>
                      )}
                    </span>
                  ) : view === "detail" ? (
                    <button className="btn btn-ghost btn-sm" type="button" onClick={() => go("link")}>
                      <Icon name="link" size={14} /> 기존 활동에 연결
                    </button>
                  ) : (
                    <span className="muted">없음</span>
                  )}
                </div>
                {activity && <p className="help">같은 활동에 게시물이 여러 개여도 활동은 1회로 세요.</p>}
              </div>
            </>
          )}

          {view === "photo" && (
            <div className="notice">
              <Icon name="info" />
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <span>
                  {photos.length > 1 ? `${index + 1}번째 사진을` : "이 사진을"} 삭제할까요? 글, 다른 사진, 연결된 활동과 건강 기록은 그대로 남아요. 이미 내려받은 앨범 파일은 지울 수 없어요.
                </span>
                <div className="row">
                  <button className="btn btn-danger is-filled btn-sm" type="button" disabled={busy} onClick={removePhoto}>
                    {busy ? "삭제하는 중" : "사진 삭제하기"}
                  </button>
                  <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => go("detail")}>
                    취소
                  </button>
                </div>
              </div>
            </div>
          )}

          {view === "delete" && (
            <div className="notice">
              <Icon name="info" />
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <span>
                  이 게시물{photo && `과 사진 ${photos.length}장`}을 삭제할까요? 다른 게시물과 건강 기록은 그대로 남아요. 이미 내려받은 앨범 파일은 지울 수 없어요.
                </span>
                {activity && (
                  <fieldset className="stack" disabled={busy} style={{ gap: "var(--space-1)", border: 0, padding: 0, margin: 0 }}>
                    <legend className="small" style={{ fontWeight: 700 }}>
                      연결된 활동은 어떻게 할까요?
                    </legend>
                    <label className="row small" style={{ flexWrap: "nowrap" }}>
                      <input type="radio" name="activity" checked={!removeActivity} onChange={() => setRemoveActivity(false)} />
                      <span>활동은 남겨요 (캘린더·통계 그대로)</span>
                    </label>
                    <label className="row small" style={{ flexWrap: "nowrap" }}>
                      <input type="radio" name="activity" checked={removeActivity} onChange={() => setRemoveActivity(true)} />
                      <span>활동도 삭제해요 (캘린더·통계에서 1회 빠짐). 다른 게시물이나 진료 기록이 쓰는 활동이면 지우지 않고 남겨요</span>
                    </label>
                  </fieldset>
                )}
                <div className="row">
                  <button className="btn btn-danger is-filled btn-sm" type="button" disabled={busy} onClick={remove}>
                    {busy ? "삭제하는 중" : "삭제하기"}
                  </button>
                  <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={() => go("detail")}>
                    취소
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>

        {view === "detail" && (
          <div className={styles.panelFoot}>
            <button className="btn btn-secondary btn-sm" type="button" onClick={openEdit}>
              <Icon name="pencil" size={16} /> 수정하기
            </button>
            {photo && !onlyPhoto && (
              <button className="btn btn-outline btn-sm" type="button" onClick={() => go("photo")}>
                이 사진 삭제
              </button>
            )}
            <button
              className="btn btn-danger btn-sm"
              type="button"
              onClick={() => {
                setRemoveActivity(false);
                go("delete");
              }}
            >
              <Icon name="trash" size={16} /> 게시물 삭제
            </button>
          </div>
        )}
      </div>
    </>
  );
}
