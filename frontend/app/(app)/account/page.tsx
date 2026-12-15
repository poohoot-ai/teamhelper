"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { Modal, P1Badge, PageHeader } from "../../_components/ui";
import { ageText, providerLabel, speciesLabel } from "../../_mock/data";
import { LoginMethods } from "./_components/LoginMethods";
import { NotifyEmailCard } from "./_components/NotifyEmailCard";

type Panel = "email" | "password" | null;

/** 내 계정: 상단 우측 프로필에서 들어온다 (FR-003, FR-007, FR-059). 반려동물 관리 진입점도 여기에 둔다 (FR-008) */
export default function AccountPage() {
  const router = useRouter();
  const { account, pet, setAccount, withdraw } = useMockState();
  const [panel, setPanel] = useState<Panel>(null);
  const [message, setMessage] = useState("");
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [step, setStep] = useState<1 | 2 | null>(null); // 탈퇴 확인 단계
  const [agree, setAgree] = useState(false);
  const [verified, setVerified] = useState(false); // 소셜 전용 계정의 탈퇴 전 본인 확인
  const mismatch = pw2 !== "" && pw !== pw2;

  const openPanel = (next: Panel) => {
    setPanel(next);
    setMessage("");
    setPw("");
    setPw2("");
  };

  return (
    <>
      <PageHeader title="내 계정" desc="반려동물과 계정 정보, 로그인 수단, 알림용 이메일을 관리해요." />

      <div className="stack-lg" style={{ maxWidth: 720 }}>
        <Link href="/account/pets" className="card row" style={{ flexWrap: "nowrap", gap: "var(--space-3)" }}>
          <span className="date-box" style={{ background: "var(--color-primary-soft)", color: "var(--color-primary)" }}>
            <Icon name="paw" size={24} />
          </span>
          <div style={{ flex: 1 }}>
            <strong>반려동물 관리</strong>
            <div className="muted small">
              {pet ? `${pet.name} · ${speciesLabel[pet.species]} · ${ageText(pet)}` : "아직 등록하지 않았어요"}
            </div>
          </div>
          <Icon name="right" />
        </Link>

        <section className="card card-lg stack">
          <h2>계정 정보</h2>
          {message && (
            <div className="notice" role="status">
              <Icon name="check" />
              <span>{message}</span>
            </div>
          )}

          {panel === "email" ? (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                const email = String(new FormData(e.currentTarget).get("email"));
                setAccount((a) => ({ ...a, email }));
                openPanel(null);
                setMessage("이메일을 바꿨어요. 이제 이 주소로 로그인해요. 알림용 이메일은 그대로예요.");
              }}
            >
              <div className="field">
                <label htmlFor="new-email">새 이메일</label>
                <input id="new-email" name="email" className="input" type="email" required defaultValue={account.email ?? undefined} />
                <span className="help">인증 메일은 보내지 않으니 정확히 입력해 주세요.</span>
              </div>
              <div className="field">
                <label htmlFor="email-pw">현재 비밀번호</label>
                <input id="email-pw" className="input" type="password" required autoComplete="current-password" />
              </div>
              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-ghost" type="button" onClick={() => openPanel(null)}>
                  취소
                </button>
                <button className="btn btn-primary" type="submit">
                  변경하기
                </button>
              </div>
            </form>
          ) : (
            <div className="row between">
              <div>
                <div className="muted small">로그인 이메일</div>
                {account.email ? (
                  <strong>{account.email}</strong>
                ) : (
                  <span className="muted">없음 · {account.linked.map((p) => providerLabel[p]).join(", ")} 로그인 사용 중</span>
                )}
              </div>
              {account.hasPassword && (
                <button className="btn btn-outline btn-sm" type="button" onClick={() => openPanel("email")}>
                  이메일 변경
                </button>
              )}
            </div>
          )}

          {panel === "password" ? (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                if (pw !== pw2) return;
                openPanel(null);
                setMessage("비밀번호를 바꿨어요.");
              }}
            >
              <div className="field">
                <label htmlFor="cur-pw">현재 비밀번호</label>
                <input id="cur-pw" className="input" type="password" required autoComplete="current-password" />
              </div>
              <div className="field">
                <label htmlFor="new-pw">새 비밀번호</label>
                <input id="new-pw" className="input" type="password" required autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="new-pw2">새 비밀번호 확인</label>
                <input id="new-pw2" className="input" type="password" required autoComplete="new-password" aria-invalid={mismatch} value={pw2} onChange={(e) => setPw2(e.target.value)} />
                {mismatch && (
                  <span className="help is-error" role="alert">
                    비밀번호가 서로 달라요. 다시 확인해 주세요.
                  </span>
                )}
              </div>
              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-ghost" type="button" onClick={() => openPanel(null)}>
                  취소
                </button>
                <button className="btn btn-primary" type="submit" disabled={mismatch}>
                  변경하기
                </button>
              </div>
            </form>
          ) : account.hasPassword ? (
            <div className="row between">
              <div>
                <div className="muted small">비밀번호</div>
                <strong aria-label="숨겨진 비밀번호">••••••••</strong>
              </div>
              <button className="btn btn-outline btn-sm" type="button" onClick={() => openPanel("password")}>
                비밀번호 변경
              </button>
            </div>
          ) : null}

          <div>
            <Link href="/login" className="btn btn-ghost btn-sm">
              <Icon name="logout" size={18} /> 로그아웃
            </Link>
          </div>
        </section>

        <LoginMethods />
        <NotifyEmailCard />

        <section className="card card-lg stack">
          <h2 className="row">
            회원 탈퇴 <P1Badge />
          </h2>
          <p className="muted">탈퇴하면 계정과 모든 기록이 바로 삭제되고 되돌릴 수 없어요.</p>
          <div>
            <button
              className="btn btn-danger"
              type="button"
              onClick={() => {
                setAgree(false);
                setVerified(false);
                setStep(1);
              }}
            >
              회원 탈퇴
            </button>
          </div>
        </section>
      </div>

      {step === 1 && (
        <Modal label="회원 탈퇴 안내" alert onClose={() => setStep(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            단계 1 / 2
          </span>
          <h2>탈퇴하면 모두 삭제돼요</h2>
          <ul className="stack small" style={{ gap: "var(--space-2)", paddingLeft: "var(--space-4)", listStyle: "disc" }}>
            <li>사진 원본, 다이어리와 다이어리 전용 사진 사본</li>
            <li>활동, 일정, 몸무게, 건강 메모, 진료 이력</li>
            <li>챗봇 대화, 받은 알림, 예약된 알림, 카카오톡 공유 링크</li>
            <li>반려동물 정보와 등록 이력, 계정 정보와 로그인 수단 연결</li>
          </ul>
          <div className="notice is-danger">
            <Icon name="alert" />
            <span>유예기간이 없고 복구할 수 없어요. 이 계정으로 다시 로그인할 수도 없어요. 법에 따라 보관해야 하는 정보만 따로 보관해요.</span>
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setStep(null)}>
              취소
            </button>
            <button className="btn btn-danger" type="button" onClick={() => setStep(2)}>
              계속하기
            </button>
          </div>
        </Modal>
      )}
      {step === 2 && (
        <Modal label="회원 탈퇴 최종 확인" alert onClose={() => setStep(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            단계 2 / 2
          </span>
          <h2>정말 지금 탈퇴할까요?</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              withdraw();
              router.push("/login");
            }}
          >
            {account.hasPassword ? (
              <div className="field">
                <label htmlFor="withdraw-pw">현재 비밀번호</label>
                <input id="withdraw-pw" className="input" type="password" required autoComplete="current-password" />
              </div>
            ) : (
              <div className="row between">
                <span className="small">{verified ? "본인 확인을 마쳤어요." : "탈퇴하려면 본인 확인이 필요해요."}</span>
                <button className="btn btn-outline btn-sm" type="button" disabled={verified} onClick={() => setVerified(true)}>
                  {providerLabel[account.linked[0]]}로 본인 확인
                </button>
              </div>
            )}
            <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
              <span>모든 기록이 바로 삭제되고 복구할 수 없다는 점을 확인했어요.</span>
            </label>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setStep(null)}>
                취소
              </button>
              <button className="btn btn-danger is-filled" type="submit" disabled={!agree || (!account.hasPassword && !verified)}>
                지금 탈퇴하기
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
