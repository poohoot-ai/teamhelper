"use client";

import { useMemo, useState } from "react";
import { Icon } from "../../_components/Icon";
import { CatChip, EmptyState, PageHeader, PetAvatar, PetName, Polaroid, Tag } from "../../_components/ui";
import { categories, fmtDate, petById, pets, photos, type Photo } from "../../_mock/data";
import Link from "next/link";

export default function PhotosPage() {
  const [mode, setMode] = useState<"all" | "pet">("all");
  const [petId, setPetId] = useState("choco");
  const [q, setQ] = useState("");
  const [open, setOpen] = useState<Photo | null>(null);
  const [dateEdit, setDateEdit] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const close = () => {
    setOpen(null);
    setDateEdit(false);
    setDeleting(false);
  };

  const list = useMemo(
    () =>
      photos.filter(
        (p) =>
          (mode === "all" || p.petIds.includes(petId)) &&
          (!q ||
            p.comment.includes(q) ||
            p.tags.some((t) => t.includes(q.replace("#", ""))) ||
            (p.activity && categories[p.activity].label.includes(q.replace("#", ""))) ||
            p.date.includes(q)),
      ),
    [mode, petId, q],
  );

  const byMonth = list.reduce<Record<string, Photo[]>>((acc, p) => {
    const k = `${p.date.slice(0, 4)}년 ${Number(p.date.slice(5, 7))}월`;
    (acc[k] ??= []).push(p);
    return acc;
  }, {});

  return (
    <>
      <PageHeader
        title="사진첩"
        desc="챗봇에서 등록·승인한 사진을 모아봐요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="camera" /> 챗봇으로 사진 올리기
          </Link>
        }
      />

      <div className="stack" style={{ marginBottom: "var(--space-5)" }}>
        <div className="row between">
          <div className="seg" role="group" aria-label="보기 방식">
            <button type="button" aria-pressed={mode === "all"} onClick={() => setMode("all")}>
              전체 보기
            </button>
            <button type="button" aria-pressed={mode === "pet"} onClick={() => setMode("pet")}>
              반려동물별
            </button>
          </div>
          <div className="composer-box" style={{ padding: "0 4px 0 12px", alignItems: "center", flex: "1 1 220px", maxWidth: 320 }}>
            <Icon name="search" className="muted" />
            <label htmlFor="photo-q" className="sr-only">
              날짜·태그·코멘트 검색
            </label>
            <input
              id="photo-q"
              className="input"
              style={{ border: 0, background: "transparent", minHeight: 42 }}
              placeholder="#산책, 2026-12, 코멘트"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
        </div>
        {mode === "pet" && (
          <div className="pet-switch" role="group" aria-label="반려동물 필터">
            {pets.map((p) => (
              <button key={p.id} type="button" aria-pressed={petId === p.id} onClick={() => setPetId(p.id)}>
                <PetAvatar pet={p} size={36} />
                {p.name}
                {p.status !== "living" && <span className="memorial-star">✦</span>}
                <span className="muted small num">{photos.filter((x) => x.petIds.includes(p.id)).length}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {list.length === 0 ? (
        <EmptyState
          title="조건에 맞는 사진이 없어요"
          desc="검색어를 바꾸거나 챗봇에 새 사진을 보내볼까요?"
          action={
            <Link href="/chat" className="btn btn-secondary">
              챗봇 열기
            </Link>
          }
        />
      ) : (
        <div className="stack-lg">
          {Object.entries(byMonth).map(([month, items]) => (
            <section key={month} className="stack" style={{ gap: "var(--space-2)" }}>
              <h2 className="row section-hand">
                {month} <span className="sticker">{items.length}장</span>
              </h2>
              <div className="photo-grid tilt">
                {items.map((p, i) => (
                  <button key={p.id} type="button" onClick={() => setOpen(p)} aria-label={`${fmtDate(p.date)} 사진 상세`}>
                    <Polaroid photo={p} tape={i % 3 === 0} tapeIndex={i} caption={`${Number(p.date.slice(5, 7))}.${Number(p.date.slice(8))}`} />
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {/* 사진 상세 */}
      {open && (
        <div className="modal-scrim" onClick={close}>
          <div className="modal modal-wide" role="dialog" aria-modal="true" aria-label="사진 상세" onClick={(e) => e.stopPropagation()}>
            <div className="grid-2" style={{ alignItems: "start" }}>
              <div className="has-tape" style={{ padding: "var(--space-2)" }}>
                <Polaroid photo={open} ratio="4 / 5" tape caption={open.comment} />
              </div>
              <div className="stack">
                <div className="row between">
                  <h2>사진 상세</h2>
                  <button className="icon-btn" type="button" aria-label="닫기" onClick={close}>
                    <Icon name="x" />
                  </button>
                </div>
                <div className="row">
                  {open.activity && <CatChip cat={open.activity} />}
                  {open.tags.map((t) => (
                    <Tag key={t}>{t}</Tag>
                  ))}
                </div>
                <div className="card" style={{ boxShadow: "none", background: "var(--color-surface-muted)" }}>
                  <div className="stack" style={{ gap: "var(--space-2)" }}>
                    <div className="row between small">
                      <span className="muted">함께 찍힌 반려동물</span>
                      <span className="row">
                        {open.petIds.map((id) => (
                          <PetName key={id} pet={petById(id)} />
                        ))}
                      </span>
                    </div>
                    <div className="row between small">
                      <span className="muted">사진 날짜</span>
                      <span className="row" style={{ gap: 6 }}>
                        {fmtDate(open.date, true)}
                        <span className="badge">{open.dateSource === "posting_default" ? "게시일 기본값" : "직접 지정"}</span>
                      </span>
                    </div>
                    <div className="row between small">
                      <span className="muted">촬영일 (EXIF 참고값)</span>
                      <span>{open.takenAt ? fmtDate(open.takenAt, true) : <span className="muted">확인 안 됨</span>}</span>
                    </div>
                    <div className="row between small">
                      <span className="muted">게시일</span>
                      <span>{fmtDate(open.postedAt, true)}</span>
                    </div>
                    <div className="row between small">
                      <span className="muted">연결된 활동</span>
                      {open.activity ? (
                        <CatChip cat={open.activity} label={`${categories[open.activity].label} 1건`} />
                      ) : (
                        <button className="btn btn-ghost btn-sm" type="button">
                          <Icon name="link" size={14} /> 기존 활동에 연결
                        </button>
                      )}
                    </div>
                  </div>
                </div>

                {deleting && (
                  <div className="notice">
                    <Icon name="info" />
                    <div className="stack" style={{ gap: "var(--space-2)" }}>
                      <span>
                        사진첩에서 이 사진을 삭제할까요?
                        {open.petIds.length > 1 && ` ${open.petIds.map((id) => petById(id).name).join("·")} 모두의 사진첩에서 사라져요.`}
                        {open.activity && " 연결된 활동 기록은 남고 사진 연결만 해제돼요."} 이미 저장된 다이어리 속 사진 사본은 그대로 남아요.
                      </span>
                      <div className="row">
                        <button className="btn btn-danger is-filled btn-sm" type="button" onClick={close}>
                          삭제하기
                        </button>
                        <button className="btn btn-ghost btn-sm" type="button" onClick={() => setDeleting(false)}>
                          취소
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {dateEdit && (
                  <div className="notice is-warm">
                    <Icon name="info" />
                    <div className="stack" style={{ gap: "var(--space-2)" }}>
                      <span>
                        사진 날짜를 <b>하루 앞으로</b> 바꿔요.{" "}
                        {open.activity ? (
                          <>
                            이 사진에 연결된 <b>{categories[open.activity].label} 활동</b> 날짜도 함께 바꿀까요? 바꾸면 캘린더·통계에도 반영돼요.
                          </>
                        ) : (
                          "연결된 활동이 없어서 사진 날짜만 바뀌어요."
                        )}
                      </span>
                      <div className="row">
                        {open.activity && (
                          <button className="btn btn-primary btn-sm" type="button" onClick={() => setDateEdit(false)}>
                            활동 날짜도 변경
                          </button>
                        )}
                        <button className="btn btn-outline btn-sm" type="button" onClick={() => setDateEdit(false)}>
                          사진만 변경
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                <div className="row">
                  <button className="btn btn-secondary" type="button" onClick={() => setDateEdit(true)}>
                    <Icon name="pencil" size={18} /> 수정하기
                  </button>
                  <button className="btn btn-danger" type="button" onClick={() => setDeleting(true)}>
                    <Icon name="trash" size={18} /> 삭제
                  </button>
                </div>
                <p className="help">여러 반려동물과 연결된 사진은 하나의 원본으로 보관돼요. 태그를 바꿔도 활동 횟수는 바뀌지 않아요.</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
