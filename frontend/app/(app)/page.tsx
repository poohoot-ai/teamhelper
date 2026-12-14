"use client";

import Link from "next/link";
import { usePet } from "../_components/MockState";
import { Icon } from "../_components/Icon";
import { CatChip, Mascot, PetAvatar, Polaroid, Tape } from "../_components/ui";
import {
  TODAY,
  activities,
  ageText,
  calendarHref,
  diaries,
  fmtDate,
  petLabel,
  photoById,
  photoHref,
  photos,
  schedules,
  shortDate,
  speciesLabel,
  statusLabel,
  toDate,
} from "../_mock/data";

const dday = (date: string) => Math.round((toDate(date).getTime() - toDate(TODAY).getTime()) / 86_400_000);

export default function HomePage() {
  const pet = usePet();
  const memorial = pet.status !== "living";
  const recentPhotos = photos.slice(0, 4);
  const upcoming = schedules.filter((s) => s.date >= TODAY).slice(0, 3);

  return (
    <div className="stack-lg">
      <header>
        <p className="muted small">{fmtDate(TODAY, true)}</p>
        <h1>안녕하세요, 보호자님</h1>
      </header>

      {/* 프로필 + 챗봇 진입 */}
      <section className={`card card-lg is-raised has-tape${memorial ? " is-memorial-card" : ""}`}>
        <Tape pos="corner-tr" index={1} />
        <div className="row" style={{ gap: "var(--space-4)", flexWrap: "nowrap", alignItems: "flex-start" }}>
          <div className="profile-polaroid">
            {photos[0] ? <Polaroid photo={photos[0]} caption={petLabel(pet)} /> : <PetAvatar pet={pet} size={72} />}
          </div>
          <div className="stack" style={{ gap: 4, justifyItems: "start" }}>
            <h2 className="section-hand" style={{ fontSize: "1.75rem" }}>
              {petLabel(pet)}
            </h2>
            <p className="muted small">
              {speciesLabel[pet.species]} · {ageText(pet)}
            </p>
            <span className={`badge ${memorial ? "badge-memorial" : "badge-saved"}`}>{statusLabel[pet.status]}</span>
          </div>
        </div>
        <Link
          href="/chat"
          className="composer-box"
          style={{ marginTop: "var(--space-5)", alignItems: "center", paddingLeft: "var(--space-4)" }}
        >
          <Mascot size={28} />
          <span className="muted" style={{ flex: 1 }}>
            {memorial
              ? `${petLabel(pet)}의 추억 사진을 찾거나 다이어리를 만들어보세요`
              : `오늘 ${pet.name}의 하루를 사진이나 한 줄로 알려주세요`}
          </span>
          <span className="send-btn" aria-hidden="true">
            <Icon name="chat" />
          </span>
        </Link>
        <div className="chip-row" style={{ marginTop: "var(--space-3)" }}>
          {(memorial
            ? ["📖 다이어리 만들기", "🔎 사진 찾기"]
            : ["📷 사진 올리기", "🐾 활동 기록", "⚖️ 건강 기록", "🗓️ 일정 등록", "📖 다이어리 만들기"]
          ).map((label) => (
            <Link key={label} href="/chat" className="chip">
              {label}
            </Link>
          ))}
        </div>
      </section>

      {memorial && (
        <div className="notice is-memorial">
          <Icon name="book" />
          <span>
            {petLabel(pet)}의 사진·다이어리·건강 기록은 모두 보관되어 있어요. 앞으로의 일정과 알림은 멈췄고, 지난 기록 보기와 추억 다이어리 만들기는 계속할 수
            있어요.
          </span>
        </div>
      )}

      <div className="grid-main">
        <div className="stack">
          <section className="card">
            <div className="card-head">
              <h2>최근 사진</h2>
              <Link href="/photos" className="link-more">
                사진첩 <Icon name="right" size={16} />
              </Link>
            </div>
            <div className="tilt" style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0,1fr))", gap: "var(--space-4)", padding: "var(--space-2) var(--space-1)" }}>
              {recentPhotos.map((p) => (
                <Link key={p.id} href={photoHref(p.id)} aria-label={`${fmtDate(p.date)} 사진 상세 보기`}>
                  <Polaroid photo={p} caption={shortDate(p.date)} />
                </Link>
              ))}
            </div>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>최근 활동</h2>
              <Link href="/calendar" className="link-more">
                캘린더 <Icon name="right" size={16} />
              </Link>
            </div>
            <ul className="list">
              {activities.slice(0, 4).map((a) => (
                <li key={a.id}>
                  <Link href={calendarHref(a)} className="list-row">
                    <CatChip cat={a.category} />
                    <span className="grow ellipsis">{a.title}</span>
                    <span className="muted small num">{shortDate(a.date)}</span>
                    <Icon name="right" size={16} className="muted" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <div className="stack">
          <section className="card">
            <div className="card-head">
              <h2>다가오는 일정</h2>
            </div>
            {memorial ? (
              <p className="muted small">앞으로의 일정은 멈춰 있어요.</p>
            ) : (
              <ul className="list">
                {upcoming.map((s) => (
                  <li key={s.id}>
                    <Link href={calendarHref(s)} className="list-row">
                      <span className="date-box is-planned">
                        <span className="tiny">{Number(s.date.slice(5, 7))}월</span>
                        <b className="num">{Number(s.date.slice(8))}</b>
                      </span>
                      <div className="grow">
                        <div className="ellipsis" style={{ fontWeight: 600 }}>
                          {s.title}
                        </div>
                        <div className="muted small num">
                          {s.time ?? "시간 미정"} · {s.date === TODAY ? "오늘" : `D-${dday(s.date)}`}
                        </div>
                      </div>
                      <CatChip cat={s.category} dashed />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card">
            <div className="card-head">
              <h2>최근 다이어리</h2>
              <Link href="/diary" className="link-more">
                전체 <Icon name="right" size={16} />
              </Link>
            </div>
            <ul className="list">
              {diaries.slice(0, 2).map((d) => (
                <li key={d.id}>
                  <Link href={`/diary/${d.id}`} className="list-row">
                    <div style={{ width: 64, flex: "none", transform: "rotate(-2deg)" }}>
                      <Polaroid photo={photoById(d.photoIds[0])} caption={null} />
                    </div>
                    <div className="grow">
                      <strong className="ellipsis" style={{ display: "block" }}>
                        {d.title}
                      </strong>
                      <span className="muted small num">
                        {d.from.replaceAll("-", ".")} ~ {shortDate(d.to)}
                      </span>
                    </div>
                    <Icon name="right" size={16} className="muted" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}
