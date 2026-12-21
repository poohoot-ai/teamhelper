"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon } from "../_components/Icon";
import { useMockState } from "../_components/MockState";
import { Mascot, Modal } from "../_components/ui";
import { providerLabel, providers, type Provider } from "../_mock/data";
import { ProviderLogo } from "./_components/ProviderLogo";
import styles from "./login.module.css";

/** 목업 전용: 실제로는 카카오·구글 인증 화면에서 돌아온 결과에 따라 나뉜다 */
const socialResults = [
  { id: "existing", title: "가입한 계정", desc: "이 공급자로 만든 크럼비 계정으로 로그인해요." },
  { id: "new", title: "처음 로그인 (이메일 제공 안 함)", desc: "새 크럼비 계정을 만들고 반려동물 등록으로 이동해요." },
  { id: "cancelled", title: "인증 취소", desc: "계정과 세션을 만들지 않고 로그인 화면으로 돌아와요." },
  { id: "failed", title: "인증 실패", desc: "계정과 세션을 만들지 않고 다시 시도하도록 안내해요." },
] as const;

type Result = (typeof socialResults)[number]["id"];

/** 로그인·회원가입: 구글·카카오 간편로그인만 제공한다 (FR-001, FR-002, FR-005, FR-006, NFR-006) */
export default function LoginPage() {
  const router = useRouter();
  const { withdrawn, socialLogin } = useMockState();
  const [provider, setProvider] = useState<Provider | null>(null); // 인증 결과를 고르는 중인 공급자
  const [notice, setNotice] = useState<{ kind: "cancelled" | "failed"; provider: Provider } | null>(null);

  const finish = (result: Result) => {
    if (!provider) return;
    setProvider(null);
    if (result === "cancelled" || result === "failed") {
      setNotice({ kind: result, provider });
      return;
    }
    socialLogin(provider, result === "new");
    router.push(result === "new" ? "/account/pets" : "/");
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
          <li>🩺 진료 문서와 몸무게도 확인하고 차곡차곡 정리</li>
        </ul>
      </section>

      <section className="auth-form">
        <div className="card card-lg stack">
          {withdrawn && (
            <div className="notice" role="status">
              <Icon name="info" />
              <span>탈퇴가 완료됐어요. 계정과 기록은 복구할 수 없어요.</span>
            </div>
          )}
          {notice && (
            <div className="notice is-warm" role="alert">
              <Icon name="info" />
              <span>
                {notice.kind === "cancelled"
                  ? `${providerLabel[notice.provider]} 로그인을 취소했어요. 계속하려면 다시 시도해 주세요.`
                  : `${providerLabel[notice.provider]} 인증에 실패했어요. 잠시 뒤 다시 시도해 주세요.`}
              </span>
            </div>
          )}
          <h2>크럼비 시작하기</h2>
          <p className="muted small">처음이면 새 계정을 만들고, 가입했다면 바로 로그인해요.</p>
          <div className="stack" style={{ gap: "var(--space-2)" }} role="group" aria-label="간편로그인">
            {providers.map((p) => (
              <button
                key={p}
                type="button"
                className={`btn btn-block ${styles.social} ${styles[p]}`}
                onClick={() => {
                  setNotice(null);
                  setProvider(p);
                }}
              >
                <ProviderLogo provider={p} />
                {providerLabel[p]}로 계속하기
              </button>
            ))}
          </div>
          <ul className="help stack" style={{ gap: "var(--space-1)", paddingLeft: "var(--space-4)", listStyle: "disc" }}>
            <li>크럼비는 비밀번호를 따로 만들지 않아요. 카카오·구글 계정으로만 로그인해요.</li>
            <li>가입할 때 쓴 방법으로 다시 로그인해 주세요. 이메일이 같아도 카카오와 구글은 서로 다른 크럼비 계정이에요.</li>
            <li>카카오·구글 계정에 로그인할 수 없다면 각 서비스의 계정 찾기를 이용해 주세요.</li>
          </ul>
          <p className="help">기록은 로그인한 본인만 볼 수 있어요.</p>
        </div>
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
              <button key={r.id} type="button" className="radio-card" onClick={() => finish(r.id)}>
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
