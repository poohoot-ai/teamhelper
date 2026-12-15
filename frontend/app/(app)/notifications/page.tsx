"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { P1Badge, PageHeader } from "../../_components/ui";
import type { MailStatus } from "../../_mock/data";

const leadOptions = ["정시", "1시간 전", "하루 전 오후 8시"];
const mailLabel: Record<MailStatus, string> = { sent: "이메일 발송됨", failed: "이메일 발송 실패", none: "앱 알림만" };

/** 받은 알림: 상단 우측 첫 번째 아이콘에서 들어온다 (FR-051, FR-052, FR-058, FR-068) */
export default function NotificationsPage() {
  const { notifyEmail, notifications, setNotifications } = useMockState();
  const [lead, setLead] = useState(leadOptions[2]);
  const unread = notifications.filter((n) => !n.read).length;

  return (
    <>
      <PageHeader title="받은 알림" desc="일정 알림을 확인해요." />

      <div className="stack-lg" style={{ maxWidth: 720 }}>
        <section className="card card-lg">
          <div className="card-head">
            <h2>알림 목록</h2>
            {unread > 0 && (
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => setNotifications((xs) => xs.map((n) => ({ ...n, read: true })))}>
                모두 읽음
              </button>
            )}
          </div>
          {notifications.length === 0 && <p className="muted small">받은 알림이 없어요. 챗봇으로 일정을 등록하면 알려드려요.</p>}
          <ul className="list">
            {notifications.map((n) => (
              <li key={n.id}>
                <Link
                  href={n.href}
                  className="list-row"
                  style={{ alignItems: "flex-start" }}
                  onClick={() => setNotifications((xs) => xs.map((x) => (x.id === n.id ? { ...x, read: true } : x)))}
                >
                  <span
                    className="date-box"
                    style={{ background: n.read ? "var(--color-surface-muted)" : "var(--color-primary-soft)", color: "var(--color-primary)" }}
                  >
                    <Icon name="bell" size={20} />
                  </span>
                  <div className="grow stack" style={{ gap: 4 }}>
                    <strong>{n.title}</strong>
                    <span className="small">{n.body}</span>
                    <span className="row">
                      <span className={`badge${n.read ? "" : " badge-info"}`}>{n.read ? "확인함" : "새 알림"}</span>
                      <span className="badge">{mailLabel[n.mail]}</span>
                      <span className="muted tiny num">{n.at}</span>
                    </span>
                  </div>
                  <Icon name="right" size={16} className="muted" />
                </Link>
              </li>
            ))}
          </ul>
          {notifyEmail?.enabled && notifications.some((n) => n.mail === "failed") && (
            <div className="notice" style={{ marginTop: "var(--space-3)" }}>
              <Icon name="alert" />
              <span>
                이메일을 보내지 못한 알림이 있어요. 주소가 맞는지{" "}
                <Link href="/account#notify-email" className="link">
                  내 계정
                </Link>
                에서 확인해 주세요.
              </span>
            </div>
          )}
        </section>

        <section className="card card-lg stack">
          <h2>알림 받는 방법</h2>
          <div className="field">
            <span className="small row" style={{ fontWeight: 700 }}>
              기본 알림 시각 <P1Badge />
            </span>
            <div className="row" role="radiogroup" aria-label="기본 알림 시각">
              {leadOptions.map((o) => (
                <button key={o} type="button" role="radio" aria-checked={lead === o} className={`chip${lead === o ? " is-on" : ""}`} onClick={() => setLead(o)}>
                  {o}
                </button>
              ))}
            </div>
            <span className="help">새로 등록하는 일정에 적용돼요. 반복 일정은 회차마다 한 번씩 알려드려요.</span>
          </div>
          <div className="row between" style={{ flexWrap: "nowrap" }}>
            <div>
              <strong>이메일 알림</strong>
              <div className="muted small">
                {!notifyEmail
                  ? "등록한 이메일이 없어 앱 안에서만 알려드려요."
                  : !notifyEmail.verified
                    ? `${notifyEmail.address} 주소를 확인하기 전이라 앱 안에서만 알려드려요.`
                    : notifyEmail.enabled
                      ? `${notifyEmail.address}로도 보내요.`
                      : "이메일 발송을 멈췄어요. 앱 안의 알림은 계속 받아요."}
              </div>
            </div>
            <Link href="/account#notify-email" className="btn btn-outline btn-sm" style={{ flex: "none" }}>
              {notifyEmail ? "이메일 관리" : "이메일 등록"}
            </Link>
          </div>
          <p className="help">이메일에는 “확인할 일정이 있어요”라고만 적고, 반려동물 이름이나 일정·건강 내용은 넣지 않아요.</p>
        </section>
      </div>
    </>
  );
}
