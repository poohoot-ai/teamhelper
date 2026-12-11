"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { PageHeader, PetName, Polaroid } from "../../_components/ui";
import { diaries, petById, pets, photos } from "../../_mock/data";

export default function DiaryListPage() {
  const [filter, setFilter] = useState("all");
  const [confirm, setConfirm] = useState<string | null>(null);
  const list = diaries.filter((d) => filter === "all" || d.petId === filter);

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

      <div className="notice is-warm" style={{ marginBottom: "var(--space-4)" }}>
        <Icon name="sparkle" />
        <span>
          챗봇에 <b>“지난주 여행 다녀온 거 일지 만들어놔”</b>처럼 편하게 말하면 기간·주제를 알아듣고 초안을 보여드려요. 확인하고 저장한 다이어리만 여기에 모여요.
        </span>
      </div>

      <div className="chip-row" style={{ marginBottom: "var(--space-4)" }}>
        <button type="button" className={`chip${filter === "all" ? " is-on" : ""}`} onClick={() => setFilter("all")}>
          전체
        </button>
        {pets.map((p) => (
          <button key={p.id} type="button" className={`chip${filter === p.id ? " is-on" : ""}`} onClick={() => setFilter(p.id)}>
            {p.name}
            {p.status !== "living" && <span className="memorial-star">✦</span>}
          </button>
        ))}
      </div>

      <ul className="stack">
        {list.map((d) => {
          const pet = petById(d.petId);
          return (
            <li key={d.id} className={`card diary-card${pet.status !== "living" ? " is-memorial-card" : ""}`}>
              <Link href={`/diary/${d.id}`} aria-label={`${d.title} 열기`} style={{ transform: "rotate(-2deg)" }}>
                <Polaroid photo={photos.find((p) => p.id === d.photoIds[0])!} caption={null} showPets={false} />
              </Link>
              <Link href={`/diary/${d.id}`} className="stack" style={{ gap: 4, minWidth: 0 }}>
                <strong className="ellipsis section-hand">
                  {d.title}
                </strong>
                <span className="muted small num">
                  {d.from.replaceAll("-", ".")} ~ {d.to.replaceAll("-", ".")}
                </span>
                <span className="row">
                  <PetName pet={pet} />
                  {d.topic && <span className="badge badge-info">#{d.topic}</span>}
                  <span className="badge">{d.pov}</span>
                </span>
              </Link>
              <button className="icon-btn" type="button" aria-label={`${d.title} 삭제`} onClick={() => setConfirm(d.id)}>
                <Icon name="trash" size={18} />
              </button>
            </li>
          );
        })}
      </ul>

      {confirm && (
        <div className="modal-scrim" onClick={() => setConfirm(null)}>
          <div className="modal" role="alertdialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <h2>다이어리를 삭제할까요?</h2>
            <p className="muted">
              “{diaries.find((d) => d.id === confirm)!.title}”와 이 다이어리 전용 사진 사본이 삭제돼요. 사진첩의 원본 사진과 활동 기록은 그대로 남아요.
            </p>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setConfirm(null)}>
                취소
              </button>
              <button className="btn btn-danger is-filled" type="button" onClick={() => setConfirm(null)}>
                삭제하기
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
