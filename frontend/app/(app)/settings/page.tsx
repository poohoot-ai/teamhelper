"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { PageHeader } from "../../_components/ui";

const hubs = [
  { href: "/settings/pets", icon: "paw", title: "반려동물 관리", desc: "등록·생활 상태·등록 해제·영구 삭제", tone: "primary" },
  { href: "/settings/family", icon: "users", title: "가족 관리", desc: "초대·구성원 내보내기 요청", tone: "accent" },
  { href: "/settings/notifications", icon: "bell", title: "알림 설정", desc: "인앱·외부 알림, 받은 알림", tone: "accent" },
  { href: "/settings/account", icon: "shield", title: "회원 탈퇴·복구", desc: "30일 탈퇴 예약과 복구", tone: "primary" },
];

export default function SettingsPage() {
  const [pov, setPov] = useState<"guardian" | "pet">("guardian");

  return (
    <>
      <PageHeader title="환경설정" desc="계정과 서비스 설정을 관리해요." />
      <div className="stack-lg" style={{ maxWidth: 720 }}>
        <div className="grid-2">
          {hubs.map((h) => (
            <Link key={h.href} href={h.href} className="card row" style={{ flexWrap: "nowrap", gap: "var(--space-3)" }}>
              <span className="date-box" style={{ background: `var(--color-${h.tone}-soft)`, color: `var(--color-${h.tone})` }}>
                <Icon name={h.icon} size={24} />
              </span>
              <div className="grow">
                <strong>{h.title}</strong>
                <div className="muted small">{h.desc}</div>
              </div>
              <Icon name="right" />
            </Link>
          ))}
        </div>

        <section className="card card-lg stack">
          <h2>계정 정보</h2>
          <div className="field">
            <label htmlFor="name">이름</label>
            <input id="name" className="input" defaultValue="김보호" />
          </div>
          <div className="field">
            <label htmlFor="email">이메일</label>
            <input id="email" className="input" defaultValue="me@example.com" disabled />
            <span className="help">이메일은 변경할 수 없어요.</span>
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-outline" type="button">
              비밀번호 변경
            </button>
            <button className="btn btn-primary" type="button">
              저장하기
            </button>
          </div>
        </section>

        {/* FR-061 (P1) */}
        <section className="card card-lg stack">
          <div className="row between">
            <h2>다이어리 서술 시점</h2>
            <span className="badge">P1</span>
          </div>
          <div className="grid-2" role="radiogroup" aria-label="다이어리 서술 시점">
            <button type="button" role="radio" aria-checked={pov === "guardian"} className="radio-card" onClick={() => setPov("guardian")}>
              <span style={{ fontSize: 28 }}>🧑</span>
              <span className="stack" style={{ gap: 4 }}>
                <strong>보호자 시점 (기본)</strong>
                <span className="muted small">“초코는 첫눈을 보고 신나서 뛰어다녔다.”</span>
              </span>
            </button>
            <button type="button" role="radio" aria-checked={pov === "pet"} className="radio-card" onClick={() => setPov("pet")}>
              <span style={{ fontSize: 28 }}>🐶</span>
              <span className="stack" style={{ gap: 4 }}>
                <strong>반려동물 시점</strong>
                <span className="muted small">“하얀 게 하늘에서 떨어졌다! 코가 차가웠다.”</span>
              </span>
            </button>
          </div>
          <p className="help">설정을 바꾸면 새로 만드는 다이어리부터 적용돼요. 이미 저장한 다이어리는 바뀌지 않아요.</p>
        </section>

        <div className="row">
          <Link href="/login" className="btn btn-ghost">
            <Icon name="logout" size={18} /> 로그아웃
          </Link>
        </div>
      </div>
    </>
  );
}
