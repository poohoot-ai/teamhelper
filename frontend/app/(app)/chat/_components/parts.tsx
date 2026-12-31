"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { Mascot } from "../../../_components/ui";
import { useSession } from "../../../_lib/session";
import { fmtDate, postHref } from "../../../_mock/data";
import { FeedPhoto } from "../../feed/_components/FeedPhoto";
import { findPostId, type Card, type Message, type Ref } from "../_lib/chat";
import { photoThumbnail } from "../_lib/photos";
import { PhotoReview } from "./PhotoReview";
import styles from "./photos.module.css";

const fmtTime = (iso: string) =>
  new Intl.DateTimeFormat("ko-KR", { timeZone: "Asia/Seoul", hour: "numeric", minute: "2-digit" }).format(new Date(iso));

const badgeLabel: Record<string, string> = { posting_default: "게시일 기본값" };

export function UserMessage({ time, photos, children }: { time?: string; photos?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div className="msg msg-user">
      {time && <span className="msg-time">{fmtTime(time)}</span>}
      <div>
        {photos}
        {children && <div className="bubble">{children}</div>}
      </div>
    </div>
  );
}

function SentPhotos({ petId, ids }: { petId: string; ids: string[] }) {
  return (
    <div className={`${styles.strip} ${styles.sent}`} role="group" aria-label={`보낸 사진 ${ids.length}장`}>
      {ids.map((id, i) => (
        <span key={id}>
          <FeedPhoto src={photoThumbnail(petId, id)} alt={`보낸 사진 ${i + 1}`} />
        </span>
      ))}
    </div>
  );
}

export function AiMessage({ children }: { children: React.ReactNode }) {
  return (
    <div className="msg msg-ai">
      <Mascot size={36} />
      <div className="bubble">{children}</div>
    </div>
  );
}

export function MessageView({
  message,
  petId,
  isLast,
  onSettled,
}: {
  message: Message;
  petId: string;
  isLast: boolean;
  onSettled: () => void;
}) {
  if (message.role === "user") {
    const hasPhotos = message.photo_ids.length > 0;
    return (
      <UserMessage time={message.created_at} photos={hasPhotos && <SentPhotos petId={petId} ids={message.photo_ids} />}>
        {message.content || (!hasPhotos && <span className="muted">지운 사진이에요</span>)}
      </UserMessage>
    );
  }
  return (
    <>
      <AiMessage>{message.content}</AiMessage>
      {message.cards.map((card, i) =>
        card.kind === "saved" ? (
          <SavedCard key={i} card={card} said={message.content} />
        ) : card.kind === "photo_review" && card.photo_upload_id ? (
          <PhotoReview key={i} petId={petId} uploadId={card.photo_upload_id} isLast={isLast} onSettled={onSettled} />
        ) : (
          <InfoCard key={i} card={card} said={message.content} />
        ),
      )}
    </>
  );
}

function Details({ card }: { card: Card }) {
  if (card.details.length === 0) return null;
  return (
    <dl>
      {card.details.map((d) => (
        <div key={d.label} style={{ display: "contents" }}>
          <dt>{d.label}</dt>
          <dd style={{ gridColumn: "2 / -1" }}>
            {/^\d{4}-\d{2}-\d{2}$/.test(d.value) ? fmtDate(d.value, true) : d.value}
            {d.badge && <span className="badge">{badgeLabel[d.badge] ?? d.badge}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}

const plainCard = { borderStyle: "solid", borderColor: "var(--color-border)" };

/** 저장 카드의 이름. 저장했다는 말은 말풍선과 배지가 하므로 "산책 기록을 저장했어요"에서 "산책 기록"만 쓴다 */
const savedName = (title: string) => title.split(/[을를에] /)[0];

/** 제목을 숨긴 답변이 무엇에 대한 것인지. "포도 관련 자료를 찾았어요"에서 "포도"만 쓴다 */
const answerTopic = (title: string) => title.match(/^(.+?)(?: 관련|에 대한) /)?.[1];

/** 질문과 안내. 말풍선(said)에 이미 나온 문장은 빼고, 남는 내용이 없으면 카드를 만들지 않는다 (FR-024) */
function InfoCard({ card, said }: { card: Card; said: string }) {
  const repeated = said.includes(card.title);
  const body = card.body && !said.includes(card.body) ? card.body : null;
  if (repeated && !body && card.details.length === 0) return null;
  const heading = !repeated ? card.title : card.kind === "warning" ? "주의" : card.kind === "answer" ? answerTopic(card.title) : null;
  return (
    <div className="proposal" style={plainCard} role={card.kind === "warning" ? "alert" : undefined}>
      {heading && (
        <strong className="row">
          {card.kind === "warning" && <Icon name="alert" />}
          {heading}
        </strong>
      )}
      {body && <p className="small">{body}</p>}
      <Details card={card} />
    </div>
  );
}

/** 자동 저장 결과. 저장한 기록을 보고 수정·삭제할 화면으로 연결한다 (FR-045) */
function SavedCard({ card, said }: { card: Card; said: string }) {
  return (
    <div className={`proposal${card.target_deleted ? "" : " is-saved"}`} style={card.target_deleted ? plainCard : undefined}>
      <div className="row between">
        <strong>{savedName(card.title)}</strong>
        {card.target_deleted ? (
          <span className="badge">삭제됨</span>
        ) : (
          <span className="badge badge-saved">
            <Icon name="check" size={12} /> 저장됨
          </span>
        )}
      </div>
      {card.target_deleted ? (
        <p className="help">저장한 뒤 삭제한 기록이에요.</p>
      ) : (
        <>
          {card.body && !said.includes(card.body) && <p className="small">{card.body}</p>}
          <Details card={card} />
          {card.target && <RecordLink target={card.target} />}
        </>
      )}
    </div>
  );
}

function RecordLink({ target }: { target: Ref }) {
  if (target.type === "activity") return <ActivityLink activity={target} />;
  const link =
    target.type === "feed_post"
      ? { href: postHref(target.id), label: "피드에서 보기·수정·삭제" }
      : ["weight", "health_note", "medical_visit"].includes(target.type)
        ? { href: "/health", label: "건강관리에서 보기·수정·삭제" }
        : null;
  if (!link) return null;
  return (
    <div>
      <Link href={link.href} className="btn btn-outline btn-sm">
        {link.label}
      </Link>
    </div>
  );
}

/** 활동은 연결된 게시물을 찾아 피드 상세로 보낸다. 게시물만 지웠다면 피드 목록을 연다 */
function ActivityLink({ activity }: { activity: Ref }) {
  const { me } = useSession();
  const router = useRouter();
  const [state, setState] = useState<"idle" | "opening" | "failed">("idle");

  const open = async () => {
    if (!me.pet_id) return;
    setState("opening");
    try {
      const postId = await findPostId(me.pet_id, activity);
      router.push(postId ? postHref(postId) : "/feed");
    } catch {
      setState("failed");
    }
  };

  return (
    <div className="stack" style={{ gap: "var(--space-1)", justifyItems: "start" }}>
      <button className="btn btn-outline btn-sm" type="button" disabled={state === "opening"} onClick={open}>
        피드에서 보기·수정·삭제
      </button>
      {state === "failed" && (
        <p className="help is-error" role="alert">
          기록을 열지 못했어요. 잠시 뒤 다시 눌러 주세요.
        </p>
      )}
    </div>
  );
}

/** 저장 실패 (FR-045). onEdit은 저장되지 않은 것이 확실할 때만 준다 */
export function FailedCard({ reason, onRetry, onEdit }: { reason: string; onRetry: () => void; onEdit?: () => void }) {
  return (
    <div className="proposal" style={plainCard} role="alert">
      <div className="row between">
        <strong>기록을 저장하지 못했어요</strong>
        <span className="badge">저장 실패</span>
      </div>
      <p className="help">{reason} 다시 시도해도 같은 기록이 두 번 저장되지 않아요.</p>
      <div className="row">
        <button className="btn btn-primary btn-sm" type="button" onClick={onRetry}>
          다시 시도하기
        </button>
        {onEdit && (
          <button className="btn btn-ghost btn-sm" type="button" onClick={onEdit}>
            고쳐서 보내기
          </button>
        )}
      </div>
    </div>
  );
}
