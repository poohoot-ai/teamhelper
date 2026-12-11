"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { PageHeader } from "../../../_components/ui";

export default function AccountSettingsPage() {
  const [reserved, setReserved] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [agree, setAgree] = useState(false);

  return (
    <>
      <PageHeader title="회원 탈퇴·복구" desc="환경설정 › 회원 탈퇴·복구" />

      <div className="stack-lg" style={{ maxWidth: 720 }}>
        {reserved ? (
          <section className="card card-lg stack">
            <span className="badge badge-info" style={{ justifySelf: "start" }}>
              탈퇴 예약됨
            </span>
            <h2>2027년 1월 9일에 계정이 삭제돼요</h2>
            <p className="muted">
              그때까지 계정은 비활성 상태이고 알림도 오지 않아요. 마음이 바뀌었다면 본인 확인 후 바로 복구할 수 있어요.
            </p>
            <div className="row">
              <button className="btn btn-primary" type="button" onClick={() => setReserved(false)}>
                계정 복구하기
              </button>
            </div>
          </section>
        ) : (
          <section className="card card-lg stack">
            <h2>회원 탈퇴 예약</h2>
            <ul className="stack small" style={{ gap: "var(--space-2)", paddingLeft: "var(--space-4)", listStyle: "disc" }}>
              <li>탈퇴를 예약하면 30일 동안 계정이 비활성화되고 서비스 이용과 알림이 멈춰요.</li>
              <li>30일 안에는 본인 확인 후 언제든 복구할 수 있어요.</li>
              <li>기간이 지나면 법적으로 보관해야 하는 정보를 제외하고 개인정보를 파기해요.</li>
              <li>
                가족과 함께 남긴 공동 기록과 다이어리는 다른 구성원을 위해 남고, 작성자는 <b>‘탈퇴한 회원’</b>으로 표시돼요.
              </li>
              <li>내가 가족 공간의 마지막 구성원이라면, 공간의 반려동물·기록 처리 범위를 다음 단계에서 안내해 드려요.</li>
            </ul>
            <div className="row">
              <button className="btn btn-danger" type="button" onClick={() => setConfirming(true)}>
                탈퇴 예약하기
              </button>
            </div>
          </section>
        )}

        <section className="card card-lg stack">
          <h2>개인정보 삭제·동의 철회</h2>
          <p className="muted small">
            30일 유예 없이 개인정보 삭제나 동의 철회를 요청할 수 있어요. 요청은 법에 정해진 절차에 따라 별도로 처리돼요.
          </p>
          <div className="row">
            <button className="btn btn-outline" type="button">
              <Icon name="file" size={18} /> 삭제·철회 요청하기
            </button>
          </div>
        </section>
      </div>

      {confirming && (
        <div className="modal-scrim" onClick={() => setConfirming(false)}>
          <div className="modal" role="alertdialog" aria-modal="true" aria-label="탈퇴 예약 확인" onClick={(e) => e.stopPropagation()}>
            <h2>정말 탈퇴를 예약할까요?</h2>
            <p className="muted">오늘부터 30일 뒤(2027년 1월 9일)에 계정이 삭제돼요. 그전까지는 복구할 수 있어요.</p>
            <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
              <span>공동 기록은 가족에게 남고 작성자가 ‘탈퇴한 회원’으로 바뀐다는 점을 확인했어요.</span>
            </label>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setConfirming(false)}>
                취소
              </button>
              <button
                className="btn btn-danger is-filled"
                type="button"
                disabled={!agree}
                onClick={() => {
                  setReserved(true);
                  setConfirming(false);
                  setAgree(false);
                }}
              >
                탈퇴 예약하기
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
