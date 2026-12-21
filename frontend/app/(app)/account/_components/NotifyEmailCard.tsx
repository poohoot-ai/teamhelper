"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";

/** 알림용 이메일: 등록 → 수신 확인 → 발송·중지 (FR-007, FR-070, NFR-025) */
export function NotifyEmailCard() {
  const { notifyEmail, setNotifyEmail } = useMockState();
  const [editing, setEditing] = useState(false);
  const [message, setMessage] = useState("");

  return (
    <section className="card card-lg stack" id="notify-email">
      <h2>알림용 이메일</h2>
      <p className="muted small">일정 알림을 그날 오전 6시에 이메일로도 받을 수 있어요. 확인된 주소로만 보내고, 앱 안의 알림은 항상 받아요.</p>
      {message && (
        <div className="notice" role="status">
          <Icon name="check" />
          <span>{message}</span>
        </div>
      )}

      {editing || !notifyEmail ? (
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            setNotifyEmail({ address: String(new FormData(e.currentTarget).get("notify")), verified: false, enabled: false });
            setEditing(false);
            setMessage("확인 메일을 보냈어요. 메일의 링크를 누르면 등록이 끝나요.");
          }}
        >
          <div className="field">
            <label htmlFor="notify">알림 받을 이메일</label>
            <input id="notify" name="notify" className="input" type="email" required placeholder="you@example.com" defaultValue={notifyEmail?.address} />
            <span className="help">로그인한 계정의 이메일과 달라도 괜찮아요. 주소를 바꾸면 다시 확인해야 해요. 확인을 마쳐도 로그인이나 계정 찾기에는 쓰지 않아요.</span>
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            {notifyEmail && (
              <button className="btn btn-ghost" type="button" onClick={() => setEditing(false)}>
                취소
              </button>
            )}
            <button className="btn btn-primary" type="submit">
              확인 메일 보내기
            </button>
          </div>
        </form>
      ) : (
        <>
          <div className="row between">
            <div className="row">
              <strong>{notifyEmail.address}</strong>
              <span className={`badge${notifyEmail.verified ? " badge-saved" : ""}`}>{notifyEmail.verified ? "확인됨" : "확인 대기"}</span>
            </div>
            <button
              className="btn btn-outline btn-sm"
              type="button"
              onClick={() => {
                setMessage("");
                setEditing(true);
              }}
            >
              주소 변경
            </button>
          </div>
          {notifyEmail.verified ? (
            <div className="row between" style={{ flexWrap: "nowrap" }}>
              <div>
                <strong>이메일로도 알림 받기</strong>
                <div className="muted small">{notifyEmail.enabled ? "앱 알림과 함께 이메일을 보내요." : "이메일 발송을 멈췄어요. 앱 안의 알림은 계속 받아요."}</div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={notifyEmail.enabled}
                aria-label="이메일로도 알림 받기"
                className="switch"
                onClick={() => {
                  setMessage("");
                  setNotifyEmail({ ...notifyEmail, enabled: !notifyEmail.enabled });
                }}
              />
            </div>
          ) : (
            <div className="row">
              <button className="btn btn-secondary btn-sm" type="button" onClick={() => setMessage("확인 메일을 다시 보냈어요.")}>
                확인 메일 다시 보내기
              </button>
              <button
                className="btn btn-ghost btn-sm"
                type="button"
                onClick={() => {
                  setNotifyEmail({ ...notifyEmail, verified: true, enabled: true });
                  setMessage("이메일을 확인했어요. 이제 이메일로도 알려드려요.");
                }}
              >
                메일 링크 누르기 <span className="badge">목업 확인용</span>
              </button>
            </div>
          )}
        </>
      )}
      <p className="help">이메일에는 “오늘 초코 미용하는 날이에요!”처럼 일정 종류와 날짜·시간만 적어요. 병원·투약·접종·기타는 종류도 적지 않아요. 직접 쓴 일정 이름, 진료·건강 내용, 사진은 넣지 않아요.</p>
    </section>
  );
}
