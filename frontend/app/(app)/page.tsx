"use client";

import Link from "next/link";
import { useMockState, usePet } from "../_components/MockState";
import { Icon } from "../_components/Icon";
import { CatChip, Mascot, PetAvatar, Polaroid, Tape } from "../_components/ui";
import {
  TODAY,
  ageText,
  calendarHref,
  fmtDate,
  healthNotes,
  postHref,
  schedules,
  shortDate,
  speciesLabel,
  toDate,
  weights,
} from "../_mock/data";

const dday = (date: string) => Math.round((toDate(date).getTime() - toDate(TODAY).getTime()) / 86_400_000);

/** 홈: 최근 피드 게시물·활동·건강 기록과 다가오는 일정을 요약하고 상세로 잇는다 (FR-017) */
export default function HomePage() {
  const pet = usePet();
  const { posts, activities } = useMockState();
  const byDate = (a: { date: string }, b: { date: string }) => b.date.localeCompare(a.date);
  const recentPosts = [...posts].sort(byDate).slice(0, 4);
  const recentActivities = [...activities].sort(byDate).slice(0, 4);
  const cover = recentPosts.find((p) => p.photos.length > 0)?.photos[0];
  const lastWeight = weights.at(-1);
  const upcoming = schedules.filter((s) => s.date >= TODAY).slice(0, 3);

  return (
    <div className="stack-lg">
      <header>
        <p className="muted small">{fmtDate(TODAY, true)}</p>
        <h1>안녕하세요, 보호자님</h1>
      </header>

      {/* 프로필 + 챗봇 진입 */}
      <section className="card card-lg is-raised has-tape">
        <Tape pos="corner-tr" index={1} />
        <div className="row" style={{ gap: "var(--space-4)", flexWrap: "nowrap", alignItems: "flex-start" }}>
          <div className="profile-polaroid">
            {cover ? <Polaroid photo={cover} caption={pet.name} /> : <PetAvatar pet={pet} size={72} />}
          </div>
          <div className="stack" style={{ gap: 4, justifyItems: "start" }}>
            <h2 className="section-hand" style={{ fontSize: "1.75rem" }}>
              {pet.name}
            </h2>
            <p className="muted small">
              {speciesLabel[pet.species]} · {ageText(pet)}
            </p>
          </div>
        </div>
        <Link
          href="/chat"
          className="composer-box"
          style={{ marginTop: "var(--space-5)", alignItems: "center", paddingLeft: "var(--space-4)" }}
        >
          <Mascot size={28} />
          <span className="muted" style={{ flex: 1 }}>
            오늘 {pet.name}의 하루를 사진이나 한 줄로 알려주세요
          </span>
          <span className="send-btn" aria-hidden="true">
            <Icon name="chat" />
          </span>
        </Link>
        <div className="chip-row" style={{ marginTop: "var(--space-3)" }}>
          {["📷 사진 올리기", "🐾 활동 기록", "⚖️ 건강 기록", "🗓️ 일정 등록"].map((label) => (
            <Link key={label} href="/chat" className="chip">
              {label}
            </Link>
          ))}
        </div>
      </section>

      <div className="grid-main">
        <div className="stack">
          <section className="card">
            <div className="card-head">
              <h2>최근 기록</h2>
              <Link href="/feed" className="link-more">
                통합 피드 <Icon name="right" size={16} />
              </Link>
            </div>
            <ul className="list">
              {recentPosts.map((p) => (
                <li key={p.id}>
                  <Link href={postHref(p.id)} className="list-row">
                    <span style={{ width: 72, flex: "none" }}>
                      {p.photos[0] ? (
                        <Polaroid photo={p.photos[0]} />
                      ) : (
                        <span className="date-box">
                          <Icon name="pencil" size={20} />
                        </span>
                      )}
                    </span>
                    <span className="grow stack" style={{ gap: 2 }}>
                      <span className="ellipsis">{p.text || "설명 없는 사진"}</span>
                      <span className="muted small num">
                        {shortDate(p.date)}
                        {p.photos.length > 1 && ` · 사진 ${p.photos.length}장`}
                      </span>
                    </span>
                    <Icon name="right" size={16} className="muted" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>

          <section className="card">
            <div className="card-head">
              <h2>최근 활동</h2>
              <Link href="/calendar" className="link-more">
                캘린더 <Icon name="right" size={16} />
              </Link>
            </div>
            <ul className="list">
              {recentActivities.map((a) => (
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
          </section>

          <section className="card">
            <div className="card-head">
              <h2>최근 건강 기록</h2>
              <Link href="/health" className="link-more">
                건강관리 <Icon name="right" size={16} />
              </Link>
            </div>
            <ul className="list">
              {lastWeight && (
                <li>
                  <Link href="/health" className="list-row">
                    <span className="badge">몸무게</span>
                    <span className="grow num">{lastWeight.kg.toFixed(1)}kg</span>
                    <span className="muted small num">{shortDate(lastWeight.date)}</span>
                  </Link>
                </li>
              )}
              {healthNotes.slice(0, 2).map((n) => (
                <li key={n.id}>
                  <Link href="/health" className="list-row">
                    <span className="badge">{n.type}</span>
                    <span className="grow ellipsis">{n.text}</span>
                    <span className="muted small num">{shortDate(n.date)}</span>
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
