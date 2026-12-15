"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon } from "../_components/Icon";
import { useMockState } from "../_components/MockState";
import { Mascot, Modal } from "../_components/ui";
import { providerLabel, providers, type Provider } from "../_mock/data";

/** 목업 전용: 실제로는 카카오·구글 인증 화면에서 돌아온 결과에 따라 나뉜다 */
const socialResults = [
  { id: "linked", title: "이미 연결된 계정", desc: "연결된 크럼비 계정으로 로그인해요." },
  { id: "new", title: "처음 로그인 (이메일 제공 안 함)", desc: "이메일 없이 새 계정을 만들고 반려동물 등록으로 이동해요." },
  { id: "conflict", title: "같은 이메일의 크럼비 계정이 있음", desc: "자동으로 연결하지 않고 기존 계정 로그인을 안내해요." },
  { id: "cancelled", title: "인증 취소", desc: "로그인 화면으로 돌아와요." },
] as const;

/** 로그인·회원가입 (FR-001, FR-002, FR-005, FR-006) */
export default function LoginPage() {
  const router = useRouter();
  const { withdrawn, login, signup, socialLogin } = useMockState();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [provider, setProvider] = useState<Provider | null>(null); // 인증 결과를 고르는 중인 공급자
  const [notice, setNotice] = useState<{ kind: "conflict" | "cancelled"; provider: Provider } | null>(null);
  const isSignup = mode === "signup";
  const mismatch = isSignup && confirm !== "" && password !== confirm;

  const changeMode = (next: "login" | "signup") => {
    setMode(next);
    setNotice(null);
    setPassword("");
    setConfirm("");
  };

  const finishSocial = (result: (typeof socialResults)[number]["id"]) => {
    if (!provider) return;
    setProvider(null);
    if (result === "conflict" || result === "cancelled") {
      changeMode("login");
      setNotice({ kind: result, provider });
      return;
    }
    socialLogin(provider, result === "new");
    router.push(result === "new" ? "/account/pets" : "/");
  };

  const submit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isSignup) {
      if (password !== confirm) return;
      signup(String(new FormData(e.currentTarget).get("email")));
      router.push("/account/pets"); // 가입 직후에는 반려동물이 0마리이므로 등록부터 안내한다
    } else {
      login();
      router.push("/");
    }
  };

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
          <li>🎙️ 글·사진·음성, 편한 방법으로 알려주면 크럼비가 정리</li>
          <li>📖 “지난주 여행 일지 만들어줘” 한마디로 성장 다이어리 완성</li>
        </ul>
      </section>

      <section className="auth-form">
        <form className="card card-lg stack" onSubmit={submit}>
          {withdrawn && (
            <div className="notice" role="status">
              <Icon name="info" />
              <span>탈퇴가 완료됐어요. 이 계정으로는 다시 로그인할 수 없어요.</span>
            </div>
          )}
          {notice && (
            <div className="notice is-warm" role="alert">
              <Icon name="info" />
              <span>
                {notice.kind === "conflict"
                  ? `같은 이메일로 만든 크럼비 계정이 있어요. 기록을 지키기 위해 자동으로 연결하지 않아요. 기존 계정으로 로그인한 뒤 내 계정에서 ${providerLabel[notice.provider]} 로그인을 연결해 주세요.`
                  : `${providerLabel[notice.provider]} 로그인을 취소했어요. 다시 시도하거나 이메일로 로그인해 주세요.`}
              </span>
            </div>
          )}
          <div className="seg" role="group" aria-label="로그인 또는 회원가입" style={{ justifySelf: "start" }}>
            <button type="button" aria-pressed={!isSignup} onClick={() => changeMode("login")}>
              로그인
            </button>
            <button type="button" aria-pressed={isSignup} onClick={() => changeMode("signup")}>
              회원가입
            </button>
          </div>
          <h2>{isSignup ? "크럼비와 함께 시작해요" : "다시 만나서 반가워요"}</h2>
          <div className="field">
            <label htmlFor="email">이메일</label>
            <input id="email" name="email" className="input" type="email" placeholder="you@example.com" autoComplete="email" required={isSignup} />
            {isSignup && <span className="help">로그인할 때 쓰는 주소예요. 인증 메일은 보내지 않으니 정확히 입력해 주세요.</span>}
          </div>
          <div className="field">
            <label htmlFor="pw">비밀번호</label>
            <input
              id="pw"
              className="input"
              type="password"
              autoComplete={isSignup ? "new-password" : "current-password"}
              required={isSignup}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {!isSignup && <span className="help">비밀번호를 잊었을 때 재설정하는 기능은 아직 제공하지 않아요.</span>}
          </div>
          {isSignup && (
            <div className="field">
              <label htmlFor="pw2">비밀번호 확인</label>
              <input
                id="pw2"
                className="input"
                type="password"
                autoComplete="new-password"
                required
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                aria-invalid={mismatch}
                aria-describedby="pw2-help"
              />
              <span id="pw2-help" className={`help${mismatch ? " is-error" : ""}`} role={mismatch ? "alert" : undefined}>
                {mismatch ? "비밀번호가 서로 달라요. 다시 확인해 주세요." : "같은 비밀번호를 한 번 더 입력해 주세요."}
              </span>
            </div>
          )}
          <button type="submit" className="btn btn-primary btn-block" disabled={mismatch}>
            {isSignup ? "가입하기" : "로그인하기"}
          </button>
          <div className="stack" style={{ gap: "var(--space-2)" }} role="group" aria-label="간편로그인">
            <span className="muted small" style={{ textAlign: "center" }}>
              또는
            </span>
            {providers.map((p) => (
              <button key={p} type="button" className="btn btn-outline btn-block" onClick={() => setProvider(p)}>
                {providerLabel[p]}로 계속하기
              </button>
            ))}
            <span className="help">처음이면 새 계정을 만들어요. 이메일을 제공하지 않아도 가입할 수 있어요.</span>
          </div>
          <p className="help">기록은 로그인한 본인만 볼 수 있어요. 직접 공유한 사진과 다이어리만 링크로 볼 수 있어요.</p>
        </form>
      </section>

      {provider && (
        <Modal label={`${providerLabel[provider]} 인증 결과 선택`} onClose={() => setProvider(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            목업 확인용
          </span>
          <h2>{providerLabel[provider]} 인증 결과를 골라주세요</h2>
          <p className="muted small">실제 서비스에서는 {providerLabel[provider]} 인증 화면이 열려요. 결과에 따라 달라지는 화면을 볼 수 있어요.</p>
          <div className="stack" style={{ gap: "var(--space-2)" }}>
            {socialResults.map((r) => (
              <button key={r.id} type="button" className="radio-card" onClick={() => finishSocial(r.id)}>
                <span className="stack" style={{ gap: 2 }}>
                  <strong>{r.title}</strong>
                  <span className="muted small">{r.desc}</span>
                </span>
              </button>
            ))}
          </div>
        </Modal>
      )}
    </div>
  );
}
