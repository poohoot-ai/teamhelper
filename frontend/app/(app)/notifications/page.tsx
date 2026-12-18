"use client";

import Link from "next/link";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { P1Badge, PageHeader } from "../../_components/ui";
import type { MailStatus } from "../../_mock/data";

const mailLabel: Record<MailStatus, string> = { sent: "이메일 발송됨", failed: "이메일 발송 실패", none: "앱 알림만" };

/** 받은 알림: 상단 우측 첫 번째 아이콘에서 들어온다 (FR-051, FR-052, FR-058). P1 알림 유형은 FR-068 */
export default function NotificationsPage() {
  const { notifyEmail, notifications, setNotifications } = useMockState();
  const unread = notifications.filter((n) => !n.read).length;

  return (
    <>
      <PageHeader title="받은 알림" desc="일정 알림을 확인해요. 일정 알림은 그날 오전 6시에 보내요." />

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
                    <strong className="row">
                      {n.title}
                      {n.p1 && <P1Badge />}
                    </strong>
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
                이메일을 보내지 못한 알림이 있어요. 15분 뒤 한 번 더 보냈지만 실패했어요. 주소가 맞는지{" "}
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
          <div className="row between" style={{ flexWrap: "nowrap" }}>
            <div>
              <strong>알림 시각</strong>
              <div className="muted small">일정이 있는 날 오전 6시(한국 시간)에 알려드려요. 반복 일정은 회차마다 한 번씩 알려드려요.</div>
            </div>
            <span className="badge" style={{ flex: "none" }}>
              오전 6시 고정
            </span>
          </div>
          <p className="help">
            기념일, 요청한 다이어리 완성, 오랜만의 방문 알림도 같은 수신함으로 받아요 <P1Badge />. 이미 보낸 알림은 일정을 바꾸거나 지워도 다시 보내지 않아요.
          </p>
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
          <p className="help">이메일에는 “오늘 초코 미용하는 날이에요!”처럼 일정 종류와 날짜·시간만 적어요. 직접 쓴 일정 이름, 진료·건강 내용, 사진은 넣지 않아요.</p>
        </section>
      </div>
    </>
  );
}
