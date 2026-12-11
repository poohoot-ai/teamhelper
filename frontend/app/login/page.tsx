"use client";

import Link from "next/link";
import { useState } from "react";
import { Mascot } from "../_components/ui";

export default function LoginPage() {
  const [mode, setMode] = useState<"login" | "signup">("login");

  return (
    <div className="auth">
      <section className="auth-hero">
        <Mascot size={88} />
        <h1>
          반려동물과의 하루,
          <br />
          작은 조각까지 모아
          <br />
          이야기로 구워드려요
        </h1>
        <ul className="stack" style={{ gap: "var(--space-2)" }}>
          <li>📷 사진 한 장과 한 줄이면 기록 끝</li>
          <li>🎙️ 글·사진·음성, 편한 방법으로 말하면 크럼비가 정리</li>
          <li>📖 “지난주 여행 일지 만들어줘” 한마디로 성장 다이어리 완성</li>
          <li>👨‍👩‍👧 가족과 함께 돌보고 함께 추억해요</li>
        </ul>
      </section>

      <section className="auth-form">
        <div className="card card-lg stack">
          <div className="seg" role="group" aria-label="로그인 또는 회원가입" style={{ justifySelf: "start" }}>
            <button type="button" aria-pressed={mode === "login"} onClick={() => setMode("login")}>
              로그인
            </button>
            <button type="button" aria-pressed={mode === "signup"} onClick={() => setMode("signup")}>
              회원가입
            </button>
          </div>
          <h2>{mode === "login" ? "다시 만나서 반가워요" : "크럼비와 함께 시작해요"}</h2>
          {mode === "signup" && (
            <div className="field">
              <label htmlFor="name">이름</label>
              <input id="name" className="input" placeholder="보호자님의 이름" />
            </div>
          )}
          <div className="field">
            <label htmlFor="email">이메일</label>
            <input id="email" className="input" type="email" placeholder="you@example.com" autoComplete="email" />
            {mode === "signup" && <span className="help is-error">이미 가입된 이메일이에요. 로그인해 주세요. (오류 예시)</span>}
          </div>
          <div className="field">
            <label htmlFor="pw">비밀번호</label>
            <input id="pw" className="input" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} />
            {mode === "signup" && <span className="help">8자 이상, 영문과 숫자를 섞어 주세요.</span>}
          </div>
          <Link href="/" className="btn btn-primary btn-block">
            {mode === "login" ? "로그인하기" : "가입하기"}
          </Link>
          <div className="notice">
            <span>
              챗봇 기록 입력과 사진·다이어리·건강 기록은 로그인한 가족 구성원만 볼 수 있어요.
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
