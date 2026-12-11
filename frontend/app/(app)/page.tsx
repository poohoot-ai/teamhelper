"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../_components/Icon";
import { CatChip, Mascot, PetAvatar, PhotoThumb, Polaroid, Tape } from "../_components/ui";
import {
  TODAY,
  age,
  diaries,
  events,
  fmtDate,
  notifications,
  pets,
  photos,
  weights,
} from "../_mock/data";

export default function HomePage() {
  const [petId, setPetId] = useState("choco");
  const pet = pets.find((p) => p.id === petId)!;
  const memorial = pet.status !== "living";

  const myPhotos = photos.filter((p) => p.petIds.includes(petId)).slice(0, 4);
  const recent = events.filter((e) => e.petIds.includes(petId) && !e.planned).slice(-4).reverse();
  const upcoming = events.filter((e) => e.petIds.includes(petId) && e.planned).slice(0, 3);
  const diary = diaries.find((d) => d.petId === petId);
  const w = weights[petId];

  return (
    <div className="stack-lg">
      <header className="stack">
        <div>
          <p className="muted small">{fmtDate(TODAY, true)}</p>
          <h1>안녕하세요, 보호자님 👋</h1>
        </div>
        <div className="pet-switch" role="group" aria-label="반려동물 선택">
          {pets.filter((p) => p.listed).map((p) => (
            <button key={p.id} aria-pressed={p.id === petId} onClick={() => setPetId(p.id)} type="button">
              <PetAvatar pet={p} size={36} />
              {p.name}
              {p.status !== "living" && <span className="memorial-star">✦</span>}
            </button>
          ))}
        </div>
      </header>

      {/* 프로필 + 챗봇 진입 */}
      <section className={`card card-lg is-raised has-tape${memorial ? " is-memorial-card" : ""}`}>
        <Tape pos="corner-tr" index={1} memorial={memorial} />
        <div className="row between" style={{ alignItems: "flex-start", gap: "var(--space-4)" }}>
          <div className="row" style={{ gap: "var(--space-4)", flexWrap: "nowrap" }}>
            <div className="profile-polaroid">
              {myPhotos[0] ? <Polaroid photo={myPhotos[0]} caption={pet.name} showPets={false} /> : <PetAvatar pet={pet} size={72} />}
            </div>
            <div className="stack" style={{ gap: 4 }}>
              <h2 className="section-hand" style={{ fontSize: "1.75rem" }}>
                {pet.name}
                {memorial && <span className="memorial-star"> ✦</span>}
              </h2>
              <p className="muted small">
                {pet.breed} · {pet.sex} · {memorial ? `${pet.birth.slice(0, 4)}년생` : age(pet.birth)}
              </p>
              {memorial ? (
                <span className="badge badge-memorial">무지개다리를 건넜어요 · 추억은 그대로 보관돼요</span>
              ) : (
                <span className="badge badge-saved">함께 생활 중</span>
              )}
            </div>
          </div>
          {!memorial && w && (
            <div className="kpi" style={{ textAlign: "right" }}>
              <span className="muted small">최근 체중 ({w.at(-1)!.date.slice(5).replace("-", "/")})</span>
              <span className="kpi-value">
                {w.at(-1)!.kg}
                <small>kg</small>
              </span>
            </div>
          )}
        </div>
        <Link
          href="/chat"
          className="composer-box"
          style={{ marginTop: "var(--space-5)", alignItems: "center", paddingLeft: "var(--space-4)" }}
        >
          <Mascot size={28} />
          <span className="muted" style={{ flex: 1 }}>
            {memorial
              ? `${pet.name}와(과)의 추억 사진을 정리하거나 다이어리를 만들어보세요`
              : `오늘 ${pet.name}는 뭐 했나요? 사진이나 한 줄로 알려주세요`}
          </span>
          <span className="send-btn" aria-hidden="true">
            <Icon name="chat" />
          </span>
        </Link>
        <div className="chip-row" style={{ marginTop: "var(--space-3)" }}>
          <Link href="/chat" className="chip">
            📖 다이어리 만들기
          </Link>
          {!memorial && (
            <>
              <Link href="/chat" className="chip">
                📷 사진 올리기
              </Link>
              <Link href="/chat" className="chip">
                🐾 활동 기록
              </Link>
              <Link href="/chat" className="chip">
                ⚖️ 건강 기록
              </Link>
              <Link href="/chat" className="chip">
                🗓️ 일정 등록
              </Link>
            </>
          )}
        </div>
      </section>

      {notifications.some((n) => n.kind === "removal_request" && !n.read) && (
        <Link href="/settings/notifications" className="notice is-warm">
          <Icon name="bell" />
          <span>
            <b>가족 내보내기 승인 요청</b>이 도착했어요. 승인하기 전까지는 지금처럼 이용할 수 있어요. 알림에서 확인하기 ›
          </span>
        </Link>
      )}

      {memorial && (
        <div className="notice is-memorial">
          <Icon name="star" />
          <span>
            {pet.name}의 사진·다이어리·건강 기록은 모두 보관되어 있어요. 새 일정과 알림은 멈췄고, 과거 사진 정리와
            추억 다이어리 만들기는 계속할 수 있어요.
          </span>
        </div>
      )}

      <div className="grid-main">
        <div className="stack">
          {/* 최근 사진 */}
          <section className="card">
            <div className="card-head">
              <h2>최근 사진</h2>
              <Link href="/photos" className="link-more">
                사진첩 <Icon name="right" size={16} />
              </Link>
            </div>
            <div className="tilt" style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0,1fr))", gap: "var(--space-4)", padding: "var(--space-2) var(--space-1)" }}>
              {myPhotos.map((p) => (
                <div key={p.id}>
                  <Polaroid photo={p} caption={`${Number(p.date.slice(5, 7))}.${Number(p.date.slice(8))}`} />
                </div>
              ))}
            </div>
            {myPhotos[0] && (
              <p className="hand" style={{ marginTop: "var(--space-3)" }}>
                “{myPhotos[0].comment}”
              </p>
            )}
          </section>

          {/* 최근 활동 */}
          <section className="card">
            <div className="card-head">
              <h2>최근 활동</h2>
              <Link href="/calendar" className="link-more">
                캘린더 <Icon name="right" size={16} />
              </Link>
            </div>
            {recent.length ? (
              <ul className="list">
                {recent.map((e, i) => (
                  <li key={i} className="list-row">
                    <CatChip cat={e.category} />
                    <span className="grow ellipsis">{e.title}</span>
                    <span className="muted small num">{e.date.slice(5).replace("-", "/")}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted small">최근 확정된 활동이 없어요.</p>
            )}
          </section>
        </div>

        <div className="stack">
          {/* 다가오는 일정 */}
          <section className="card">
            <div className="card-head">
              <h2>다가오는 일정</h2>
            </div>
            {memorial ? (
              <p className="muted small">곁에 없는 반려동물은 새 일정이 멈춰 있어요.</p>
            ) : (
              <ul className="list">
                {upcoming.map((e, i) => (
                  <li key={i} className="list-row">
                    <span className="date-box is-planned">
                      <span className="tiny">{Number(e.date.slice(5, 7))}월</span>
                      <b className="num">{Number(e.date.slice(8))}</b>
                    </span>
                    <div className="grow">
                      <div className="ellipsis" style={{ fontWeight: 600 }}>
                        {e.title}
                      </div>
                      <div className="muted small">
                        {e.time ?? "종일"} · {e.date === TODAY ? "오늘" : `D-${Number(e.date.slice(8)) - 10}`}
                      </div>
                    </div>
                    <CatChip cat={e.category} dashed />
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* 다이어리 */}
          {diary && (
            <section className="card">
              <div className="card-head">
                <h2>최근 다이어리</h2>
                <Link href="/diary" className="link-more">
                  전체 <Icon name="right" size={16} />
                </Link>
              </div>
              <Link href={`/diary/${diary.id}`} className="row" style={{ flexWrap: "nowrap", gap: "var(--space-3)" }}>
                <div style={{ width: 72, flex: "none", transform: "rotate(-2deg)" }}>
                  <Polaroid photo={photos.find((p) => p.id === diary.photoIds[0])!} caption={null} showPets={false} />
                </div>
                <div style={{ minWidth: 0 }}>
                  <strong className="ellipsis" style={{ display: "block" }}>
                    {diary.title}
                  </strong>
                  <span className="muted small">
                    {diary.from.replaceAll("-", ".")} ~ {diary.to.slice(5).replace("-", ".")}
                  </span>
                </div>
              </Link>
            </section>
          )}

          {/* 성장 요약 */}
          {w && !memorial && (
            <section className="card">
              <div className="card-head">
                <h2>성장 기록</h2>
                <Link href="/health" className="link-more">
                  건강관리 <Icon name="right" size={16} />
                </Link>
              </div>
              <div className="row between">
                <div className="kpi">
                  <span className="muted small">6개월 전</span>
                  <span className="kpi-value" style={{ fontSize: "1.25rem" }}>
                    {w[0].kg}
                    <small>kg</small>
                  </span>
                </div>
                <Icon name="right" className="muted" />
                <div className="kpi">
                  <span className="muted small">지금</span>
                  <span className="kpi-value" style={{ fontSize: "1.25rem" }}>
                    {w.at(-1)!.kg}
                    <small>kg</small>
                  </span>
                </div>
                <div className="kpi" style={{ textAlign: "right" }}>
                  <span className="muted small">변화</span>
                  <span className="num" style={{ fontWeight: 700 }}>
                    {(w.at(-1)!.kg - w[0].kg >= 0 ? "▲ " : "▼ ") + Math.abs(w.at(-1)!.kg - w[0].kg).toFixed(1)}kg
                  </span>
                </div>
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
