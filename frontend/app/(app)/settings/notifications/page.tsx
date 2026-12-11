"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { PageHeader } from "../../../_components/ui";
import { notifications as initial, type AppNotification } from "../../../_mock/data";

const leadOptions = ["정시", "1시간 전", "하루 전 오후 8시"];

export default function NotificationSettingsPage() {
  const [items, setItems] = useState<AppNotification[]>(initial);
  const [inApp, setInApp] = useState(true);
  const [external, setExternal] = useState(true);
  const [lead, setLead] = useState(leadOptions[2]);
  const [answered, setAnswered] = useState<Record<string, "approved" | "rejected">>({});

  const markRead = (id: string) => setItems((xs) => xs.map((n) => (n.id === id ? { ...n, read: true } : n)));

  return (
    <>
      <PageHeader title="알림 설정" desc="환경설정 › 알림 설정 · 일정 알림과 가족 요청을 받아요." />

      <div className="stack-lg" style={{ maxWidth: 720 }}>
        {/* 받은 알림 (인앱) */}
        <section className="card card-lg">
          <div className="card-head">
            <h2>받은 알림</h2>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setItems((xs) => xs.map((n) => ({ ...n, read: true })))}>
              모두 읽음
            </button>
          </div>
          <ul className="list">
            {items.map((n) => (
              <li key={n.id} className="list-row" style={{ alignItems: "flex-start" }}>
                <span className="date-box" style={{ background: n.read ? "var(--color-surface-muted)" : "var(--color-primary-soft)", color: "var(--color-primary)" }}>
                  <Icon name={n.kind === "removal_request" ? "users" : "bell"} size={20} />
                </span>
                <div className="grow stack" style={{ gap: 4 }}>
                  <span className="row">
                    <strong>{n.title}</strong>
                    {!n.read && <span className="badge badge-proposal">새 알림</span>}
                  </span>
                  <span className="small">{n.body}</span>
                  <span className="muted tiny num">{n.at}</span>
                  {n.kind === "removal_request" &&
                    (answered[n.id] ? (
                      <span className={`badge ${answered[n.id] === "approved" ? "" : "badge-saved"}`}>
                        {answered[n.id] === "approved" ? "승인함 · 가족 공간에서 나갔어요" : "거절함 · 가족 공간에 계속 남아요"}
                      </span>
                    ) : (
                      <div className="row" style={{ marginTop: 4 }}>
                        <button
                          className="btn btn-outline btn-sm"
                          type="button"
                          onClick={() => {
                            setAnswered((a) => ({ ...a, [n.id]: "rejected" }));
                            markRead(n.id);
                          }}
                        >
                          거절
                        </button>
                        <button
                          className="btn btn-danger btn-sm"
                          type="button"
                          onClick={() => {
                            setAnswered((a) => ({ ...a, [n.id]: "approved" }));
                            markRead(n.id);
                          }}
                        >
                          승인하고 나가기
                        </button>
                      </div>
                    ))}
                </div>
              </li>
            ))}
          </ul>
        </section>

        {/* 알림 선호 (FR-004, FR-055) */}
        <section className="card card-lg stack">
          <h2>일정 알림 받기</h2>
          <div className="row between" style={{ flexWrap: "nowrap" }}>
            <div>
              <strong>인앱 알림</strong>
              <div className="muted small">크럼비 안에서 알림을 받아요.</div>
            </div>
            <button type="button" role="switch" aria-checked={inApp} aria-label="인앱 알림" className="switch" onClick={() => setInApp((v) => !v)} />
          </div>
          <div className="row between" style={{ flexWrap: "nowrap" }}>
            <div>
              <strong>외부 알림</strong>
              <div className="muted small">앱을 열지 않아도 알려드려요. 전달 방식(이메일 등)은 준비 중이에요.</div>
            </div>
            <button type="button" role="switch" aria-checked={external} aria-label="외부 알림" className="switch" onClick={() => setExternal((v) => !v)} />
          </div>
          <div className="field">
            <span className="small" style={{ fontWeight: 700 }}>
              기본 알림 시각
            </span>
            <div className="seg" role="group" aria-label="기본 알림 시각">
              {leadOptions.map((o) => (
                <button key={o} type="button" aria-pressed={lead === o} onClick={() => setLead(o)}>
                  {o}
                </button>
              ))}
            </div>
            <span className="help">일정마다 챗봇에서 따로 정할 수도 있어요. 반복 일정은 회차마다 알려드려요.</span>
          </div>
          <div className="notice">
            <Icon name="info" />
            <span>가족 내보내기 승인 요청처럼 중요한 알림은 설정과 관계없이 인앱으로 전달돼요. 곁에 없는 반려동물의 일정 알림은 자동으로 멈춰요.</span>
          </div>
        </section>
      </div>
    </>
  );
}
