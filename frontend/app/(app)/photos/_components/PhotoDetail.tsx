"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";
import { SharePanel, ShareStatus, revokedMessage, sharedMessage, type ShareItem } from "../../../_components/SharePanel";
import { CatChip, Modal, P1Badge, Polaroid, Tag } from "../../../_components/ui";
import { activities, activityById, categories, fmtDate, photoShareKey, shortDate, type Photo } from "../../../_mock/data";

type View = "detail" | "edit" | "date" | "link" | "share" | "delete";

/** 사진 상세: 조회, 설명·태그·날짜 수정, 활동 연결, 카카오톡 공유, 삭제 (FR-017, FR-019~FR-023, FR-064, FR-065) */
export function PhotoDetail({
  photo,
  onClose,
  onSave,
  onDelete,
}: {
  photo: Photo;
  onClose: () => void;
  onSave: (next: Photo) => void;
  onDelete: () => void;
}) {
  const [view, setView] = useState<View>("detail");
  const [comment, setComment] = useState(photo.comment);
  const [tags, setTags] = useState(photo.tags.join(", "));
  const [date, setDate] = useState(photo.date);
  const [takenAt, setTakenAt] = useState(photo.takenAt ?? "");
  const [message, setMessage] = useState("");
  const { shares } = useMockState();
  const shareKey = photoShareKey(photo.id);
  const shareItems: ShareItem[] = [{ id: "photo", label: "사진", photo }];
  if (photo.comment) shareItems.push({ id: "comment", label: "한 줄 설명", text: photo.comment });
  const activity = activityById(photo.activityId);
  const bare = !photo.comment && photo.tags.length === 0;

  const save = (text: string) => {
    onSave({
      ...photo,
      comment: comment.trim(),
      tags: tags
        .split(",")
        .map((t) => t.trim().replace(/^#/, ""))
        .filter(Boolean),
      date,
      dateSource: date === photo.date ? photo.dateSource : "user",
      takenAt: takenAt || null,
      takenSource: takenAt && takenAt !== photo.takenAt ? "user" : photo.takenSource,
    });
    setMessage(text);
    setView("detail");
  };

  const cancelEdit = () => {
    setComment(photo.comment);
    setTags(photo.tags.join(", "));
    setDate(photo.date);
    setTakenAt(photo.takenAt ?? "");
    setView("detail");
  };

  return (
    <Modal label="사진 상세" wide onClose={onClose}>
      <div className="grid-2" style={{ alignItems: "start" }}>
        <div className="has-tape" style={{ padding: "var(--space-2)" }}>
          <Polaroid photo={photo} ratio="4 / 5" tape caption={photo.comment || shortDate(photo.date)} />
        </div>
        <div className="stack">
          <div className="row between">
            <h2>{view === "edit" || view === "date" ? "사진 정보 수정" : view === "share" ? "카카오톡으로 공유" : "사진 상세"}</h2>
            <button className="icon-btn" type="button" aria-label="닫기" onClick={onClose}>
              <Icon name="x" />
            </button>
          </div>

          {message && view === "detail" && (
            <div className="notice" role="status">
              <Icon name="check" />
              <span>{message}</span>
            </div>
          )}

          {view === "edit" ? (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                if (date !== photo.date && activity) setView("date");
                else save("수정했어요.");
              }}
            >
              <div className="field">
                <label htmlFor="photo-comment">한 줄 설명 (선택)</label>
                <input id="photo-comment" className="input" value={comment} onChange={(e) => setComment(e.target.value)} placeholder="어디서 무엇을 했나요?" />
              </div>
              <div className="field">
                <label htmlFor="photo-tags">태그 (선택, 쉼표로 구분)</label>
                <input id="photo-tags" className="input" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="공원, 낮잠" />
                <span className="help">태그를 바꿔도 활동 횟수는 바뀌지 않아요.</span>
              </div>
              <div className="field">
                <label htmlFor="photo-date">활동일</label>
                <input id="photo-date" className="input" type="date" required value={date} onChange={(e) => setDate(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="photo-taken">촬영일 (선택)</label>
                <input id="photo-taken" className="input" type="date" value={takenAt} onChange={(e) => setTakenAt(e.target.value)} />
                <span className="help">참고용이에요. 바꿔도 활동일은 그대로예요.</span>
              </div>
              <div className="row">
                <button className="btn btn-primary" type="submit">
                  저장하기
                </button>
                <button className="btn btn-ghost" type="button" onClick={cancelEdit}>
                  취소
                </button>
              </div>
            </form>
          ) : view === "date" && activity ? (
            <div className="notice is-warm">
              <Icon name="info" />
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <span>
                  사진 날짜를 <b>{fmtDate(date)}</b>로 바꿔요. 연결된 <b>{activity.title}</b> 활동의 날짜도 함께 바꿀까요? 함께 바꾸면 캘린더와 통계에도 반영돼요.
                </span>
                <div className="row">
                  <button className="btn btn-primary btn-sm" type="button" onClick={() => save("사진과 활동 날짜를 함께 바꿨어요. 캘린더와 통계에도 반영돼요.")}>
                    활동 날짜도 변경
                  </button>
                  <button className="btn btn-outline btn-sm" type="button" onClick={() => save("사진 날짜만 바꿨어요. 활동 날짜는 그대로예요.")}>
                    사진만 변경
                  </button>
                  <button className="btn btn-ghost btn-sm" type="button" onClick={() => setView("edit")}>
                    이전
                  </button>
                </div>
              </div>
            </div>
          ) : view === "share" ? (
            <SharePanel
              shareKey={shareKey}
              items={shareItems}
              hidden="날짜, 태그, 연결한 활동, 건강 기록은 공유하지 않아요."
              onCancel={() => setView("detail")}
              onDone={() => {
                setMessage(sharedMessage);
                setView("detail");
              }}
            />
          ) : view === "link" ? (
            <div className="stack" style={{ gap: "var(--space-2)" }}>
              <strong>연결할 활동을 골라주세요</strong>
              <ul className="list" style={{ maxHeight: 260, overflowY: "auto" }}>
                {activities.slice(0, 8).map((a) => (
                  <li key={a.id} className="list-row">
                    <CatChip cat={a.category} />
                    <span className="grow ellipsis small">
                      {shortDate(a.date)} {a.title}
                    </span>
                    <button
                      className="btn btn-outline btn-sm"
                      type="button"
                      onClick={() => {
                        onSave({ ...photo, activityId: a.id });
                        setMessage(`${a.title}에 연결했어요. 활동 횟수는 늘어나지 않아요.`);
                        setView("detail");
                      }}
                    >
                      연결
                    </button>
                  </li>
                ))}
              </ul>
              <button className="btn btn-ghost btn-sm" type="button" style={{ justifySelf: "start" }} onClick={() => setView("detail")}>
                취소
              </button>
            </div>
          ) : (
            <>
              <ShareStatus shareKey={shareKey} onRevoked={() => setMessage(revokedMessage)} />
              {bare ? (
                <div className="notice">
                  <Icon name="info" />
                  <span>설명 없이 올린 사진이에요. 장소나 한 일을 적어두면 나중에 찾기 쉬워요. 적지 않아도 괜찮아요.</span>
                </div>
              ) : (
                <div className="row">
                  {photo.tags.map((t) => (
                    <Tag key={t}>{t}</Tag>
                  ))}
                </div>
              )}
              <div className="card stack" style={{ background: "var(--color-surface-muted)", gap: "var(--space-2)" }}>
                <div className="row between small">
                  <span className="muted">활동일</span>
                  <span className="row" style={{ gap: 6 }}>
                    {fmtDate(photo.date, true)}
                    <span className="badge">{photo.dateSource === "posting_default" ? "게시일 기본값" : "직접 지정"}</span>
                  </span>
                </div>
                <div className="row between small">
                  <span className="muted">촬영일 (참고값)</span>
                  {photo.takenAt ? (
                    <span className="row" style={{ gap: 6 }}>
                      {fmtDate(photo.takenAt, true)}
                      <span className="badge">{photo.takenSource === "user" ? "직접 입력" : "사진 정보"}</span>
                      {photo.takenSource !== "user" && <P1Badge />}
                    </span>
                  ) : (
                    <span className="muted">확인 안 됨</span>
                  )}
                </div>
                <div className="row between small">
                  <span className="muted">게시일</span>
                  <span>{fmtDate(photo.postedAt, true)}</span>
                </div>
                <div className="row between small">
                  <span className="muted">연결된 활동</span>
                  {activity ? (
                    <span className="row" style={{ gap: 4 }}>
                      <CatChip cat={activity.category} label={activity.title} />
                      <button
                        className="btn btn-ghost btn-sm"
                        type="button"
                        onClick={() => {
                          onSave({ ...photo, activityId: null });
                          setMessage("활동과의 연결만 풀었어요. 활동 기록은 그대로 남아요.");
                        }}
                      >
                        연결 해제 <P1Badge />
                      </button>
                    </span>
                  ) : (
                    <button className="btn btn-ghost btn-sm" type="button" onClick={() => setView("link")}>
                      <Icon name="link" size={14} /> 기존 활동에 연결 <P1Badge />
                    </button>
                  )}
                </div>
              </div>

              {view === "delete" ? (
                <div className="notice">
                  <Icon name="info" />
                  <div className="stack" style={{ gap: "var(--space-2)" }}>
                    <span>
                      사진첩에서 이 사진을 삭제할까요?
                      {activity && ` 연결된 ${categories[activity.category].label} 활동 기록은 남고 사진 연결만 해제돼요.`} 저장한 다이어리 속 사진 사본은 그대로
                      남아요.
                      {shares[shareKey] && " 카카오톡으로 공유한 링크는 바로 볼 수 없게 돼요."}
                    </span>
                    <div className="row">
                      <button className="btn btn-danger is-filled btn-sm" type="button" onClick={onDelete}>
                        삭제하기
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setView("detail")}>
                        취소
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="row">
                  <button className="btn btn-secondary" type="button" onClick={() => setView("edit")}>
                    <Icon name="pencil" size={18} /> {bare ? "설명·태그 추가" : "수정하기"}
                  </button>
                  <button
                    className="btn btn-outline"
                    type="button"
                    onClick={() => {
                      setMessage("");
                      setView("share");
                    }}
                  >
                    <Icon name="send" size={18} /> 카카오톡 공유
                  </button>
                  <button className="btn btn-danger" type="button" onClick={() => setView("delete")}>
                    <Icon name="trash" size={18} /> 삭제
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </Modal>
  );
}
