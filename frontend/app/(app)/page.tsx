"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "../_components/Icon";
import { CatChip, Mascot, Tape } from "../_components/ui";
import { api } from "../_lib/api";
import { useSession } from "../_lib/session";
import { calendarHref, fmtDate, postHref, shortDate, speciesLabel, toDate, type ActivityType, type Category } from "../_mock/data";
import { fetchPet, type Pet } from "./account/pets/_lib/pets";
import { FeedPhoto } from "./feed/_components/FeedPhoto";
import { errorText, kstDate, type FeedPost } from "./feed/_lib/feed";

/** 일정 카테고리(서버 값)에 맞는 화면 이름·색·아이콘 */
const scheduleCategory = {
  vet: "vet",
  medication: "medicine",
  vaccination: "vaccine",
  grooming: "grooming",
  hygiene: "hygiene",
  walk: "walk",
  exercise: "exercise",
  care: "care",
  training: "education",
  outing: "outing",
  other: "etc",
} satisfies Record<string, Category>;

const noteLabel = { symptom: "증상", medication: "투약", other: "기타" };
const visitLabel = { consultation: "진료", test: "검사", prescription: "처방", vaccination: "접종" };

/** 홈 요약 (API-019) 중 이 화면에서 쓰는 필드 */
type Home = {
  recent_posts: FeedPost[];
  recent_activities: { id: string; activity_type: ActivityType | "other"; title: string; occurred_on: string }[];
  recent_health_notes: { id: string; noted_on: string; note_type: keyof typeof noteLabel; content: string }[];
  recent_medical_visits: { id: string; visited_on: string; visit_type: keyof typeof visitLabel; summary: string }[];
  upcoming_occurrences: {
    id: string;
    title: string;
    schedule_type: keyof typeof scheduleCategory;
    occurs_on: string;
    start_time: string | null;
  }[];
};
/** 몸무게 (API-043) 중 이 화면에서 쓰는 필드. 측정일 순으로 온다 */
type Weight = { id: string; measured_on: string; weight_kg: number };
type HealthRow = { id: string; label: string; text: string; date: string };

async function fetchSummary(petId: string) {
  const [home, weights] = await Promise.all([
    api<Home>(`/pets/${petId}/home`),
    api<{ items: Weight[] }>(`/pets/${petId}/weights`),
  ]);
  const weight = weights.items.at(-1);
  const health: HealthRow[] = [
    ...(weight ? [{ id: weight.id, label: "몸무게", text: `${weight.weight_kg}kg`, date: weight.measured_on }] : []),
    ...home.recent_health_notes.map((n) => ({ id: n.id, label: noteLabel[n.note_type], text: n.content, date: n.noted_on })),
    ...home.recent_medical_visits.map((v) => ({ id: v.id, label: visitLabel[v.visit_type], text: v.summary, date: v.visited_on })),
  ];
  return { ...home, health };
}
type Summary = Awaited<ReturnType<typeof fetchSummary>>;

const dday = (date: string, today: string) => {
  const days = Math.round((toDate(date).getTime() - toDate(today).getTime()) / 86_400_000);
  return days === 0 ? "오늘" : `D-${days}`;
};

/** 홈: 최근 피드 게시물·활동·건강 기록과 다가오는 일정을 요약하고 상세로 잇는다 (FR-017) */
export default function HomePage() {
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const today = kstDate();
  const [pet, setPet] = useState<Pet | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null); // null = 불러오는 중
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    fetchPet().then(setPet, () => {}); // 프로필이 없어도 기록 요약은 볼 수 있다
    fetchSummary(petId).then(setSummary, (e) => setError(errorText(e)));
  }, [petId]);

  useEffect(load, [load]);

  const cover = pet?.profile_photo_url ?? summary?.recent_posts.find((p) => p.photos.length > 0)?.photos[0].thumbnail_url;

  return (
    <div className="stack-lg">
      <header>
        <p className="muted small">{fmtDate(today, true)}</p>
        <h1>안녕하세요, 보호자님</h1>
      </header>

      {/* 프로필 + 챗봇 진입 */}
      <section className="card card-lg is-raised has-tape">
        <Tape pos="corner-tr" index={1} />
        <div className="row" style={{ gap: "var(--space-4)", flexWrap: "nowrap", alignItems: "flex-start" }}>
          {cover && (
            <div className="profile-polaroid">
              <PhotoFrame src={cover} alt={`${pet?.name ?? "반려동물"} 사진`} caption={pet?.name} />
            </div>
          )}
          {pet && (
            <div className="stack" style={{ gap: 4, justifyItems: "start" }}>
              <h2 className="section-hand" style={{ fontSize: "1.75rem" }}>
                {pet.name}
              </h2>
              <p className="muted small">
                {speciesLabel[pet.species]} · {pet.display_age}
              </p>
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
            오늘 {pet ? `${pet.name}의 ` : ""}하루를 사진이나 한 줄로 알려주세요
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

      {error ? (
        <div className="notice is-danger" role="alert">
          <Icon name="alert" />
          <span style={{ flex: 1 }}>최근 기록을 불러오지 못했어요. {error}</span>
          <button className="btn btn-outline btn-sm" type="button" onClick={load}>
            다시 시도
          </button>
        </div>
      ) : summary ? (
        <SummaryCards summary={summary} today={today} />
      ) : (
        <p className="muted" role="status">
          불러오는 중이에요
        </p>
      )}
    </div>
  );
}

/** 긴 글이 카드를 넘지 않고 말줄임되게 한다 */
const listStyle = { gridTemplateColumns: "minmax(0, 1fr)" };

function SummaryCards({ summary, today }: { summary: Summary; today: string }) {
  return (
    <div className="grid-main">
      <div className="stack">
        <section className="card">
          <div className="card-head">
            <h2>최근 기록</h2>
            <Link href="/feed" className="link-more">
              통합 피드 <Icon name="right" size={16} />
            </Link>
          </div>
          <ul className="list" style={listStyle}>
            {summary.recent_posts.map((p) => (
              <li key={p.id}>
                <Link href={postHref(p.id)} className="list-row">
                  <span style={{ width: 72, flex: "none" }}>
                    {p.photos[0] ? (
                      <PhotoFrame src={p.photos[0].thumbnail_url} alt="" />
                    ) : (
                      <span className="date-box">
                        <Icon name="pencil" size={20} />
                      </span>
                    )}
                  </span>
                  <span className="grow stack" style={{ gap: 2 }}>
                    <span className="ellipsis">{p.content || "설명 없는 사진"}</span>
                    <span className="muted small num">
                      {shortDate(p.activity_date)}
                      {p.photos.length > 1 && ` · 사진 ${p.photos.length}장`}
                    </span>
                  </span>
                  <Icon name="right" size={16} className="muted" />
                </Link>
              </li>
            ))}
          </ul>
          {summary.recent_posts.length === 0 && <p className="muted small">아직 남긴 기록이 없어요.</p>}
        </section>

        <section className="card">
          <div className="card-head">
            <h2>최근 활동</h2>
            <Link href="/calendar" className="link-more">
              캘린더 <Icon name="right" size={16} />
            </Link>
          </div>
          <ul className="list" style={listStyle}>
            {summary.recent_activities.map((a) => (
              <li key={a.id}>
                <Link href={calendarHref({ id: a.id, date: a.occurred_on })} className="list-row">
                  <CatChip cat={scheduleCategory[a.activity_type]} />
                  <span className="grow ellipsis">{a.title}</span>
                  <span className="muted small num">{shortDate(a.occurred_on)}</span>
                  <Icon name="right" size={16} className="muted" />
                </Link>
              </li>
            ))}
          </ul>
          {summary.recent_activities.length === 0 && <p className="muted small">아직 활동 기록이 없어요.</p>}
        </section>
      </div>

      <div className="stack">
        <section className="card">
          <div className="card-head">
            <h2>다가오는 일정</h2>
          </div>
          <ul className="list" style={listStyle}>
            {summary.upcoming_occurrences.map((s) => (
              <li key={s.id}>
                <Link href={calendarHref({ id: s.id, date: s.occurs_on })} className="list-row">
                  <span className="date-box is-planned">
                    <span className="tiny">{Number(s.occurs_on.slice(5, 7))}월</span>
                    <b className="num">{Number(s.occurs_on.slice(8))}</b>
                  </span>
                  <div className="grow">
                    <div className="ellipsis" style={{ fontWeight: 600 }}>
                      {s.title}
                    </div>
                    <div className="muted small num">
                      {s.start_time ?? "시간 미정"} · {dday(s.occurs_on, today)}
                    </div>
                  </div>
                  <CatChip cat={scheduleCategory[s.schedule_type]} dashed />
                </Link>
              </li>
            ))}
          </ul>
          {summary.upcoming_occurrences.length === 0 && <p className="muted small">다가오는 일정이 없어요.</p>}
        </section>

        <section className="card">
          <div className="card-head">
            <h2>최근 건강 기록</h2>
            <Link href="/health" className="link-more">
              건강관리 <Icon name="right" size={16} />
            </Link>
          </div>
          <ul className="list" style={listStyle}>
            {summary.health.map((h) => (
              <li key={h.id}>
                <Link href="/health" className="list-row">
                  <span className="badge">{h.label}</span>
                  <span className="grow ellipsis">{h.text}</span>
                  <span className="muted small num">{shortDate(h.date)}</span>
                </Link>
              </li>
            ))}
          </ul>
          {summary.health.length === 0 && <p className="muted small">아직 건강 기록이 없어요.</p>}
        </section>
      </div>
    </div>
  );
}

/** 서버 사진을 넣는 폴라로이드. 공용 Polaroid는 목업 사진만 받는다 */
function PhotoFrame({ src, alt, caption }: { src: string; alt: string; caption?: string }) {
  return (
    <span className={`polaroid${caption ? "" : " no-cap"}`}>
      <span className="photo-thumb" style={{ aspectRatio: "1 / 1" }}>
        <FeedPhoto key={src} src={src} alt={alt} />
      </span>
      {caption && <span className="polaroid-cap">{caption}</span>}
    </span>
  );
}
