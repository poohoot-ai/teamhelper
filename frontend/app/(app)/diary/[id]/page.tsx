"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState, usePet } from "../../../_components/MockState";
import { SharePanel, ShareStatus, revokedMessage, sharedMessage, type ShareItem } from "../../../_components/SharePanel";
import { CatChip, EmptyState, Modal, P1Badge, Polaroid, Tape } from "../../../_components/ui";
import { activities, activityById, activityTypes, calendarHref, categories, diaries, diaryShareKey, fmtDate, photoById, type Activity, type Diary } from "../../../_mock/data";

export default function DiaryDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const diary = diaries.find((x) => x.id === id);
  if (!diary)
    return (
      <EmptyState
        title="다이어리를 찾을 수 없어요"
        desc="삭제했거나 주소가 바뀌었을 수 있어요."
        action={
          <Link href="/diary" className="btn btn-secondary">
            다이어리 목록 보기
          </Link>
        }
      />
    );
  return <DiaryDetail diary={diary} />;
}

function DiaryDetail({ diary }: { diary: Diary }) {
  const pet = usePet();
  const router = useRouter();
  const [title, setTitle] = useState(diary.title);
  const [texts, setTexts] = useState(diary.body.map((b) => b.text));
  const [draft, setDraft] = useState<{ title: string; texts: string[] } | null>(null); // null이 아니면 수정 중
  const [evidence, setEvidence] = useState<Activity | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [message, setMessage] = useState("");
  const { shares, unshare } = useMockState();
  const shareKey = diaryShareKey(diary.id);
  const shareItems: ShareItem[] = [
    { id: "text", label: "본문", text: texts.join(" ") },
    ...diary.photoIds.map((id, i) => ({ id, label: `사진 ${i + 1}`, photo: photoById(id) })),
  ];

  const inPeriod = activities.filter((a) => a.date >= diary.from && a.date <= diary.to);

  return (
    <div className="stack-lg">
      <div className="row between">
        <Link href="/diary" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 다이어리 목록
        </Link>
        {!draft && (
          <div className="row">
            <button
              className="btn btn-outline btn-sm"
              type="button"
              onClick={() => {
                setMessage("");
                setSharing(true);
              }}
            >
              <Icon name="send" size={16} /> 카카오톡 공유
            </button>
            <button className="btn btn-outline btn-sm" type="button">
              <Icon name="download" size={16} /> PDF 저장 <P1Badge />
            </button>
            <button className="btn btn-outline btn-sm" type="button" onClick={() => setDraft({ title, texts })}>
              <Icon name="pencil" size={16} /> 수정
            </button>
            <button className="btn btn-danger btn-sm" type="button" onClick={() => setDeleting(true)}>
              <Icon name="trash" size={16} /> 삭제
            </button>
          </div>
        )}
      </div>

      {message && (
        <div className="notice" role="status">
          <Icon name="check" />
          <span>{message}</span>
        </div>
      )}
      <ShareStatus shareKey={shareKey} onRevoked={() => setMessage(revokedMessage)} />

      {draft ? (
        <form
          className="card card-lg stack"
          onSubmit={(e) => {
            e.preventDefault();
            setTitle(draft.title);
            setTexts(draft.texts);
            setDraft(null);
          }}
        >
          <h1>다이어리 수정</h1>
          <div className="field">
            <label htmlFor="diary-title">제목</label>
            <input id="diary-title" className="input" required value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
          </div>
          {draft.texts.map((text, i) => (
            <div className="field" key={i}>
              <label htmlFor={`diary-text-${i}`}>본문 {i + 1}</label>
              <textarea
                id={`diary-text-${i}`}
                className="input"
                rows={3}
                style={{ padding: "var(--space-3) var(--space-4)", resize: "vertical" }}
                value={text}
                onChange={(e) => setDraft({ ...draft, texts: draft.texts.map((t, j) => (j === i ? e.target.value : t)) })}
              />
            </div>
          ))}
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setDraft(null)}>
              취소
            </button>
            <button className="btn btn-primary" type="submit">
              저장하기
            </button>
          </div>
        </form>
      ) : (
        <>
          <header className="diary-cover">
            <Tape pos="corner-tl" />
            <Tape pos="corner-tr" index={1} />
            <div className="cover-photo">
              <Polaroid photo={photoById(diary.photoIds[0])} caption={pet.name} />
            </div>
            <div className="stack" style={{ gap: "var(--space-2)" }}>
              {diary.topic && (
                <span className="row">
                  <span className="badge badge-info">#{diary.topic}</span>
                </span>
              )}
              <h1>
                <span className="highlight">{title}</span>
              </h1>
              <p className="muted num">
                {fmtDate(diary.from, true)} ~ {fmtDate(diary.to)}
              </p>
              <p className="small muted">
                {fmtDate(diary.created, true)}에 만들었어요. 나중에 기록을 고쳐도 이 다이어리는 바뀌지 않아요. 사진은 전용 사본이라 사진첩에서 원본을 지워도 남아요.
              </p>
            </div>
          </header>

          <div className="diary-paper">
            <article className="diary-body">
              {diary.body.map((b, i) => (
                <div key={i} className="stack" style={{ gap: 36 }}>
                  <p>
                    {texts[i]}
                    <button type="button" className="evidence" onClick={() => setEvidence(activityById(b.activityId))}>
                      <Icon name="link" size={10} /> 근거
                    </button>
                  </p>
                  {b.photoId && <Polaroid photo={photoById(b.photoId)} ratio="4 / 3" caption={photoById(b.photoId).comment} />}
                </div>
              ))}
            </article>
          </div>

          <section className="card">
            <div className="card-head">
              <h2>이 기간의 활동</h2>
            </div>
            <div className="row">
              {activityTypes
                .map((c) => ({ c, count: inPeriod.filter((a) => a.category === c).length }))
                .filter((x) => x.count > 0)
                .map(({ c, count }) => (
                  <CatChip key={c} cat={c} label={`${categories[c].label} ${count}회`} />
                ))}
            </div>
          </section>
        </>
      )}

      {evidence && (
        <Modal label="원본 기록" onClose={() => setEvidence(null)}>
          <div className="row between">
            <h2>원본 기록</h2>
            <button className="icon-btn" type="button" aria-label="닫기" onClick={() => setEvidence(null)}>
              <Icon name="x" />
            </button>
          </div>
          <div className="list-row">
            <CatChip cat={evidence.category} />
            <div className="grow">
              <strong>{evidence.title}</strong>
              <div className="muted small">{fmtDate(evidence.date, true)}</div>
            </div>
          </div>
          <p className="help">다이어리는 저장된 기록을 바탕으로 만들었어요. 사실과 다르면 본문을 고칠 수 있어요.</p>
          <Link href={calendarHref(evidence)} className="btn btn-secondary">
            캘린더에서 보기
          </Link>
        </Modal>
      )}

      {sharing && (
        <Modal label="다이어리 카카오톡 공유" onClose={() => setSharing(false)}>
          <h2>카카오톡으로 공유</h2>
          <SharePanel
            shareKey={shareKey}
            title={title}
            items={shareItems}
            hidden="근거 기록, 건강 기록, 다른 다이어리는 공유하지 않아요."
            onCancel={() => setSharing(false)}
            onDone={() => {
              setMessage(sharedMessage);
              setSharing(false);
            }}
          />
        </Modal>
      )}

      {deleting && (
        <Modal label="다이어리 삭제" alert onClose={() => setDeleting(false)}>
          <h2>다이어리를 삭제할까요?</h2>
          <p className="muted">
            이 다이어리와 전용 사진 사본이 삭제돼요. 사진첩의 원본 사진과 활동 기록은 그대로 남아요.
            {shares[shareKey] && " 카카오톡으로 공유한 링크는 바로 볼 수 없게 돼요."}
          </p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setDeleting(false)}>
              취소
            </button>
            <button
              className="btn btn-danger is-filled"
              type="button"
              onClick={() => {
                unshare(shareKey);
                router.push("/diary");
              }}
            >
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
