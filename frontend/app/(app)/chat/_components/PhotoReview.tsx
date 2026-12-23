"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { errorText, isNotFound, type Photo } from "../../feed/_lib/feed";
import { cancelUpload, fetchUpload, REVIEW_UNIT, type PhotoUpload } from "../_lib/photos";
import { GroupBoard } from "./GroupBoard";

const POLL_MS = 2000;
const solid = { borderStyle: "solid", borderColor: "var(--color-border)" };

/**
 * 올린 사진의 확인 상태 (FR-035, NFR-026). 확인하는 동안에만 2초마다 조회하고,
 * 한 상황으로 분명하지 않으면 나눈 결과를 확인받는다 (FR-036).
 * onSettled는 저장·취소가 끝나 대화를 다시 불러와야 할 때 부른다.
 */
export function PhotoReview({
  petId,
  uploadId,
  isLast,
  onSettled,
}: {
  petId: string;
  uploadId: string;
  isLast: boolean;
  onSettled: () => void;
}) {
  const [upload, setUpload] = useState<PhotoUpload | null>(null);
  const [gone, setGone] = useState(false);
  const [offline, setOffline] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);
  const [tooLate, setTooLate] = useState(false); // 취소하기 전에 저장이 끝났다
  const cardRef = useRef<HTMLDivElement>(null);
  const seen = useRef<PhotoUpload["status"] | null>(null);

  const refresh = useCallback(async () => {
    try {
      const next = await fetchUpload(petId, uploadId);
      setOffline(false);
      setUpload(next);
      return next;
    } catch (error) {
      if (isNotFound(error)) setGone(true);
      else setOffline(true);
      return null;
    }
  }, [petId, uploadId]);

  const status = upload?.status;
  const polling = !gone && (!status || status === "reviewing");
  useEffect(() => {
    if (!polling) return;
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;
    const tick = async () => {
      await refresh();
      if (!stopped) timer = setTimeout(tick, POLL_MS);
    };
    tick();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [polling, refresh]);

  useEffect(() => {
    if (!status) return;
    const before = seen.current;
    seen.current = status;
    if (before === status) return;
    // 첫 조회 전에 끝났으면 결과 메시지가 아직 없어 이 카드가 대화의 마지막이다
    if (["completed", "cancelled"].includes(status) && (before || isLast)) onSettled();
    if (status === "awaiting_confirmation" && before) cardRef.current?.scrollIntoView({ block: "start" });
  }, [status, isLast, onSettled]);

  const cancel = async () => {
    setCancelling(true);
    setCancelError(null);
    try {
      await cancelUpload(petId, uploadId);
      await refresh();
    } catch (error) {
      // 그사이 저장이 끝났을 수 있어 최신 상태를 먼저 확인한다
      const latest = await refresh();
      if (latest?.status === "completed") setTooLate(true);
      else if (!latest || ["reviewing", "awaiting_confirmation"].includes(latest.status)) setCancelError(errorText(error));
    } finally {
      setCancelling(false);
    }
  };

  if (gone) return <ResultCard text="확인하지 않은 채 보관 기간이 지나 올린 사진을 지웠어요." badge="저장 안 함" />;
  if (status === "cancelled") return <ResultCard text="저장하지 않았어요. 올린 사진도 남기지 않아요." badge="저장 안 함" />;
  if (status === "completed" && tooLate)
    return <ResultCard alert text="이미 저장이 끝나 취소하지 못했어요. 필요 없는 기록은 피드에서 삭제할 수 있어요." badge="취소 못 함" />;
  if (status === "completed") return <ResultCard text="사진 확인을 마쳤어요." badge="확인 완료" />;

  return (
    <div ref={cardRef} style={{ display: "grid", gap: "var(--space-4)" }}>
      {(!upload || status === "reviewing" || upload.photos.some((p) => p.review_status === "failed")) && (
        <div className="proposal" style={solid}>
          <div className="row between">
            <strong>사진 확인</strong>
            {upload && (
              <span className="small muted num" role="status">
                {upload.photos.length}장 중 {upload.reviewed_count}장 확인
              </span>
            )}
          </div>
          {upload ? <Pairs photos={upload.photos} /> : <p className="help">상태를 불러오는 중이에요.</p>}
          {offline && (
            <p className="help is-error" role="alert">
              확인 상태를 불러오지 못했어요. 자동으로 다시 불러올게요.
            </p>
          )}
          {status === "reviewing" && (
            <>
              <p className="help">모두 확인하면 저장하거나, 상황이 섞여 있으면 나눠서 보여드려요. 다른 화면에 다녀와도 계속 확인해요.</p>
              <div>
                <button className="btn btn-ghost btn-sm" type="button" disabled={cancelling} onClick={cancel}>
                  올리기 취소
                </button>
              </div>
            </>
          )}
          {status === "awaiting_confirmation" && (
            <p className="help">확인하지 못한 사진이 있어 자동으로 나누지 않았어요. 사진은 그대로 있으니 아래에서 직접 나눠 저장해 주세요.</p>
          )}
        </div>
      )}
      {upload && status === "awaiting_confirmation" && (
        <GroupBoard petId={petId} upload={upload} cancelling={cancelling} onCancel={cancel} onRefresh={refresh} />
      )}
      {cancelError && (
        <p className="help is-error" role="alert" style={{ marginLeft: 44 }}>
          {cancelError}
        </p>
      )}
    </div>
  );
}

function ResultCard({ text, badge, alert }: { text: string; badge: string; alert?: boolean }) {
  return (
    <div className="proposal" style={solid} role={alert ? "alert" : undefined}>
      <div className="row between">
        <span className="small">{text}</span>
        <span className="badge">{badge}</span>
      </div>
    </div>
  );
}

/** 2장씩 확인한 결과 */
function Pairs({ photos }: { photos: Photo[] }) {
  const pairs = Array.from({ length: Math.ceil(photos.length / REVIEW_UNIT) }, (_, i) =>
    photos.slice(i * REVIEW_UNIT, (i + 1) * REVIEW_UNIT),
  );
  return (
    <ul className="list">
      {pairs.map((pair, i) => {
        const first = i * REVIEW_UNIT + 1;
        const has = (s: Photo["review_status"]) => pair.some((p) => p.review_status === s);
        return (
          <li key={first} className="row between small" style={{ minHeight: 36 }}>
            <span className="num">{pair.length > 1 ? `${first}~${first + pair.length - 1}번 사진` : `${first}번 사진`}</span>
            {has("pending") ? (
              <span className="badge">확인 중</span>
            ) : has("failed") ? (
              <span className="badge">확인 실패</span>
            ) : (
              <span className="badge badge-info">확인 완료</span>
            )}
          </li>
        );
      })}
    </ul>
  );
}
