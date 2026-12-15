"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { EmptyState, Modal, PageHeader, Polaroid } from "../../_components/ui";
import { diaries, diaryShareKey, fmtDate, photoById } from "../../_mock/data";

export default function DiaryListPage() {
  const { shares, unshare } = useMockState();
  const [items, setItems] = useState(diaries);
  const [confirmId, setConfirmId] = useState<string | null>(null);
  const target = items.find((d) => d.id === confirmId);

  return (
    <>
      <PageHeader
        title="다이어리"
        desc="원하는 기간의 기록으로 만든 성장 이야기를 모아봐요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="book" /> 챗봇으로 다이어리 만들기
          </Link>
        }
      />

      {items.length === 0 ? (
        <EmptyState title="저장한 다이어리가 없어요" desc="챗봇에 “지난주 여행 일지 만들어줘”처럼 기간과 주제를 말해보세요." />
      ) : (
        <>
          <div className="notice is-warm" style={{ marginBottom: "var(--space-4)" }}>
            <Icon name="sparkle" />
            <span>
              챗봇에 <b>“지난주 여행 일지 만들어줘”</b>처럼 말하면 초안을 보여드려요. 확인하고 저장한 다이어리만 여기에 모여요.
            </span>
          </div>
          <ul className="stack">
            {items.map((d) => (
              <li key={d.id} className="card diary-card">
                <Link href={`/diary/${d.id}`} aria-label={`${d.title} 열기`} style={{ transform: "rotate(-2deg)" }}>
                  <Polaroid photo={photoById(d.photoIds[0])} caption={null} />
                </Link>
                <Link href={`/diary/${d.id}`} className="stack" style={{ gap: 4, minWidth: 0 }}>
                  <strong className="ellipsis section-hand">{d.title}</strong>
                  <span className="muted small num">
                    {d.from.replaceAll("-", ".")} ~ {d.to.replaceAll("-", ".")}
                  </span>
                  <span className="row">
                    {d.topic && <span className="badge badge-info">#{d.topic}</span>}
                    <span className="muted small">{fmtDate(d.created)}에 만듦</span>
                  </span>
                </Link>
                <button className="icon-btn" type="button" aria-label={`${d.title} 삭제`} onClick={() => setConfirmId(d.id)}>
                  <Icon name="trash" size={18} />
                </button>
              </li>
            ))}
          </ul>
        </>
      )}

      {target && (
        <Modal label="다이어리 삭제" alert onClose={() => setConfirmId(null)}>
          <h2>다이어리를 삭제할까요?</h2>
          <p className="muted">
            “{target.title}”와 이 다이어리 전용 사진 사본이 삭제돼요. 사진첩의 원본 사진과 활동 기록은 그대로 남아요.
            {shares[diaryShareKey(target.id)] && " 카카오톡으로 공유한 링크는 바로 볼 수 없게 돼요."}
          </p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setConfirmId(null)}>
              취소
            </button>
            <button
              className="btn btn-danger is-filled"
              type="button"
              onClick={() => {
                setItems((xs) => xs.filter((x) => x.id !== target.id));
                unshare(diaryShareKey(target.id));
                setConfirmId(null);
              }}
            >
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
