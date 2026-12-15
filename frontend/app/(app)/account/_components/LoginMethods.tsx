"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";
import { Modal } from "../../../_components/ui";
import { providerLabel, providers, type Provider } from "../../../_mock/data";

type Step = "auth" | "confirm" | "taken";

/** 로그인 수단 연결 (FR-007). 공급자 인증을 마치고 사용자가 승인해야 연결한다. */
export function LoginMethods() {
  const { account, setAccount } = useMockState();
  const [target, setTarget] = useState<{ provider: Provider; step: Step } | null>(null);
  const [message, setMessage] = useState("");
  const close = () => setTarget(null);
  const label = target ? providerLabel[target.provider] : "";

  return (
    <section className="card card-lg stack">
      <h2>로그인 수단</h2>
      <p className="muted small">어느 방법으로 로그인해도 같은 기록을 볼 수 있어요.</p>
      {message && (
        <div className="notice" role="status">
          <Icon name="check" />
          <span>{message}</span>
        </div>
      )}
      <ul className="list">
        {account.hasPassword && (
          <li className="list-row">
            <span className="grow">이메일·비밀번호</span>
            <span className="badge badge-saved">사용 중</span>
          </li>
        )}
        {providers.map((p) => (
          <li key={p} className="list-row">
            <span className="grow">{providerLabel[p]}</span>
            {account.linked.includes(p) ? (
              <span className="badge badge-saved">연결됨</span>
            ) : (
              <button
                className="btn btn-outline btn-sm"
                type="button"
                aria-label={`${providerLabel[p]} 연결하기`}
                onClick={() => {
                  setMessage("");
                  setTarget({ provider: p, step: "auth" });
                }}
              >
                연결하기
              </button>
            )}
          </li>
        ))}
      </ul>
      <p className="help">이메일이 같아도 자동으로 연결하지 않아요. 따로 만든 크럼비 계정끼리 기록을 합칠 수는 없어요.</p>

      {target && (
        <Modal label={`${label} 로그인 연결`} onClose={close}>
          {target.step === "auth" && (
            <>
              <span className="badge" style={{ justifySelf: "start" }}>
                목업 확인용
              </span>
              <h2>{label} 인증 결과를 골라주세요</h2>
              <p className="muted small">실제 서비스에서는 {label} 인증 화면이 열려요.</p>
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <button type="button" className="radio-card" onClick={() => setTarget({ ...target, step: "confirm" })}>
                  <strong>인증 성공</strong>
                </button>
                <button type="button" className="radio-card" onClick={() => setTarget({ ...target, step: "taken" })}>
                  <strong>다른 크럼비 계정에 이미 연결된 {label} 계정</strong>
                </button>
              </div>
            </>
          )}
          {target.step === "confirm" && (
            <>
              <h2>이 계정에 {label} 로그인을 연결할까요?</h2>
              <p className="muted">연결하면 {label} 로그인으로도 지금 계정의 기록을 볼 수 있어요.</p>
              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-ghost" type="button" onClick={close}>
                  취소
                </button>
                <button
                  className="btn btn-primary"
                  type="button"
                  onClick={() => {
                    setAccount((a) => ({ ...a, linked: [...a.linked, target.provider] }));
                    setMessage(`${label} 로그인을 연결했어요.`);
                    close();
                  }}
                >
                  연결하기
                </button>
              </div>
            </>
          )}
          {target.step === "taken" && (
            <>
              <h2>연결할 수 없어요</h2>
              <div className="notice is-warm" role="alert">
                <Icon name="info" />
                <span>이 {label} 계정은 다른 크럼비 계정에 연결되어 있어요. 두 계정의 기록을 합치는 기능은 제공하지 않아요.</span>
              </div>
              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button className="btn btn-primary" type="button" onClick={close}>
                  확인
                </button>
              </div>
            </>
          )}
        </Modal>
      )}
    </section>
  );
}
