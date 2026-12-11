"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { PageHeader } from "../../../_components/ui";
import { family, pendingInvites, removalRequests, type RemovalRequest } from "../../../_mock/data";

const memberName = (id: string) => family.find((m) => m.id === id)?.name ?? "탈퇴한 회원";

export default function FamilySettingsPage() {
  const [requests, setRequests] = useState<RemovalRequest[]>(removalRequests);
  const [confirmFor, setConfirmFor] = useState<string | null>(null);

  const pendingFor = (target: string) => requests.find((r) => r.target === target && r.status === "pending");

  const requestRemoval = (target: string) => {
    setRequests((rs) => [...rs, { id: `r${rs.length + 1}`, requester: "u1", target, requested: "2026-12-10", status: "pending" }]);
    setConfirmFor(null);
  };
  const cancelRemoval = (id: string) => setRequests((rs) => rs.map((r) => (r.id === id ? { ...r, status: "cancelled" } : r)));

  return (
    <>
      <PageHeader title="가족 관리" desc="환경설정 › 가족 관리 · 가족 구성원은 모두 같은 권한으로 반려동물과 기록을 함께 관리해요." />

      <div className="stack-lg" style={{ maxWidth: 900 }}>
        <section className="card card-lg">
          <div className="card-head">
            <h2>가족 구성원</h2>
            <span className="muted small num">{family.length}명</span>
          </div>
          <ul className="list">
            {family.map((m) => {
              const req = pendingFor(m.id);
              return (
                <li key={m.id} className="list-row" style={{ alignItems: "flex-start" }}>
                  <div className="grow stack" style={{ gap: 2 }}>
                    <span className="row">
                      <strong>{m.name}</strong>
                      {m.me && <span className="badge badge-proposal">나</span>}
                      {req && <span className="badge badge-info">내보내기 승인 대기</span>}
                    </span>
                    <span className="muted small">
                      {m.email} · {m.joined.replaceAll("-", ".")} 참여
                    </span>
                    {req && (
                      <span className="help">
                        {memberName(req.requester)}님이 {req.requested.slice(5).replace("-", "/")}에 요청했어요. {m.name}님이 승인하기 전까지는 지금처럼 이용할 수 있어요.
                      </span>
                    )}
                  </div>
                  {!m.me &&
                    (req ? (
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => cancelRemoval(req.id)}>
                        요청 취소
                      </button>
                    ) : (
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setConfirmFor(m.id)}>
                        내보내기 요청
                      </button>
                    ))}
                </li>
              );
            })}
          </ul>
          <div className="notice" style={{ marginTop: "var(--space-4)" }}>
            <Icon name="users" />
            <span>
              모든 구성원이 기록 작성·수정·삭제, 가족 초대, 구성원 관리, 공간 설정을 똑같이 할 수 있어요. 구성원 내보내기는 <b>대상자 본인이 알림에서 승인해야만</b> 완료되고,
              거절하거나 응답하지 않으면 그대로 남아요. 본인이 가족을 떠나려면{" "}
              <Link href="/settings/account" style={{ color: "var(--color-primary)", fontWeight: 600 }}>
                회원 탈퇴·복구
              </Link>
              를 이용해요.
            </span>
          </div>
        </section>

        <div className="grid-2" style={{ alignItems: "start" }}>
          <section className="card card-lg stack">
            <h2>가족 초대하기</h2>
            <div className="field">
              <label htmlFor="invite-email">이메일</label>
              <input id="invite-email" className="input" type="email" placeholder="family@example.com" />
            </div>
            <button className="btn btn-primary" type="button">
              <Icon name="send" size={18} /> 초대 보내기
            </button>
            <p className="help">초대를 수락하면 이 가족 공간의 모든 반려동물과 기록을 함께 관리해요. 수락하기 전에는 기록을 볼 수 없어요.</p>
          </section>

          <section className="card card-lg">
            <div className="card-head">
              <h2>수락 대기 중</h2>
            </div>
            <ul className="list">
              {pendingInvites.map((i) => (
                <li key={i.email} className="list-row">
                  <div className="grow">
                    <strong className="ellipsis" style={{ display: "block" }}>
                      {i.email}
                    </strong>
                    <span className="muted small">{i.sent.slice(5).replace("-", "/")} 보냄</span>
                  </div>
                  <button className="btn btn-ghost btn-sm" type="button">
                    초대 취소
                  </button>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      {confirmFor && (
        <div className="modal-scrim" onClick={() => setConfirmFor(null)}>
          <div className="modal" role="alertdialog" aria-modal="true" aria-label="내보내기 요청" onClick={(e) => e.stopPropagation()}>
            <h2>{memberName(confirmFor)}님에게 내보내기를 요청할까요?</h2>
            <p className="muted">
              {memberName(confirmFor)}님에게 인앱 알림으로 승인 요청을 보내요. 본인이 승인해야만 가족 공간에서 나가며, 그전까지는 접근 권한이 그대로 유지돼요. 요청은 언제든
              취소할 수 있어요.
            </p>
            <div className="notice">
              <Icon name="info" />
              <span>내보내도 {memberName(confirmFor)}님이 남긴 공동 기록은 삭제되지 않아요.</span>
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setConfirmFor(null)}>
                취소
              </button>
              <button className="btn btn-danger" type="button" onClick={() => requestRemoval(confirmFor)}>
                승인 요청 보내기
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
