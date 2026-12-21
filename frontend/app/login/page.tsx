import { Icon } from "../_components/Icon";
import { Mascot } from "../_components/ui";
import { firstParam, providerLabel, providers, type SearchParams } from "../_mock/data";
import { ProviderLogo } from "./_components/ProviderLogo";
import styles from "./login.module.css";

/** 로그인 화면으로 돌아온 이유. cancelled·provider_error는 소셜 인증 결과(API-006), withdrawn은 회원 탈퇴(P1)다 */
const notices: Record<string, { text: string; warm: boolean }> = {
  cancelled: { text: "로그인을 취소했어요. 계속하려면 다시 시도해 주세요.", warm: true },
  provider_error: { text: "인증에 실패했어요. 잠시 뒤 다시 시도해 주세요.", warm: true },
  withdrawn: { text: "탈퇴가 완료됐어요. 계정과 기록은 복구할 수 없어요.", warm: false },
};

/** 로그인·회원가입: 구글·카카오 간편로그인만 제공한다 (FR-001, FR-002, FR-005, FR-006, NFR-006) */
export default async function LoginPage({ searchParams }: { searchParams: SearchParams }) {
  const result = firstParam((await searchParams).result) ?? "";
  const notice = Object.hasOwn(notices, result) ? notices[result] : null;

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
          {notice && (
            <div className={`notice${notice.warm ? " is-warm" : ""}`} role={notice.warm ? "alert" : "status"}>
              <Icon name="info" />
              <span>{notice.text}</span>
            </div>
          )}
          <h2>크럼비 시작하기</h2>
          <p className="muted small">처음이면 새 계정을 만들고, 가입했다면 바로 로그인해요.</p>
          <div className="stack" style={{ gap: "var(--space-2)" }} role="group" aria-label="간편로그인">
            {/* 카카오·구글 인증 화면으로 이동해야 하므로 Link가 아니라 a를 쓴다 (API-005) */}
            {providers.map((p) => (
              <a key={p} href={`/api/v1/auth/oauth/${p}/start`} className={`btn btn-block ${styles.social} ${styles[p]}`}>
                <ProviderLogo provider={p} />
                {providerLabel[p]}로 계속하기
              </a>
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
    </div>
  );
}
