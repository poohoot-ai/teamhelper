"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { PageHeader } from "../../_components/ui";

const leadOptions = ["정시", "1시간 전", "하루 전 오후 8시"];

/** 받은 알림: 상단 우측 첫 번째 아이콘에서 들어온다 (FR-057~FR-059, FR-064) */
export default function NotificationsPage() {
  const { pet, email, notifications, setNotifications } = useMockState();
  const [mail, setMail] = useState(true);
  const [lead, setLead] = useState(leadOptions[2]);
  const unread = notifications.filter((n) => !n.read).length;

  return (
    <>
      <PageHeader title="받은 알림" desc="일정 알림을 확인하고 알림 시각을 정해요." />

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
                      <span className="badge">{n.mail === "sent" ? "이메일 발송됨" : "이메일 발송 실패"}</span>
                      <span className="muted tiny num">{n.at}</span>
                    </span>
                  </div>
                  <Icon name="right" size={16} className="muted" />
                </Link>
              </li>
            ))}
          </ul>
          {mail && notifications.some((n) => n.mail === "failed") && (
            <div className="notice" style={{ marginTop: "var(--space-3)" }}>
              <Icon name="alert" />
              <span>
                이메일을 보내지 못한 알림이 있어요. 주소가 맞는지{" "}
                <Link href="/account" className="link">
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
            <span className="small" style={{ fontWeight: 700 }}>
              기본 알림 시각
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
              <strong>이메일로도 받기</strong>
              <div className="muted small">{mail ? `${email}로 보내요.` : "이메일 발송을 멈췄어요. 앱 안의 알림은 계속 받아요."}</div>
            </div>
            <button type="button" role="switch" aria-checked={mail} aria-label="이메일로도 받기" className="switch" onClick={() => setMail((v) => !v)} />
          </div>
          <p className="help">이메일에는 “확인할 일정이 있어요”라고만 적고, 반려동물 이름이나 일정·건강 내용은 넣지 않아요.</p>
          {pet && pet.status !== "living" && (
            <div className="notice is-memorial">
              <Icon name="bell" />
              <span>앞으로의 일정 알림은 멈췄어요. 지난 알림은 계속 볼 수 있어요.</span>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
