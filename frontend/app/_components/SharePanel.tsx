"use client";

import { useState } from "react";
import { SHARE_DAYS, SHARE_UNTIL, fmtDate, type Photo } from "../_mock/data";
import { Icon } from "./Icon";
import { useMockState } from "./MockState";
import { Polaroid } from "./ui";

export type ShareItem = { id: string; label: string; photo?: Photo; text?: string };

export const sharedMessage = "카카오톡 공유창을 열었어요. 공유 링크는 여기에서 해제할 수 있어요.";
export const revokedMessage = "공유를 해제했어요. 이미 보낸 링크로도 더 이상 볼 수 없어요.";

/**
 * 카카오톡 공유: 보낼 내용을 고르고 미리본 뒤 공유창을 연다 (FR-023, FR-044).
 * 고른 내용만 공유하며 로그인 방식과 관계없이 쓸 수 있다.
 */
export function SharePanel({
  shareKey,
  title,
  items,
  hidden,
  onDone,
  onCancel,
}: {
  shareKey: string;
  title?: string; // 항상 함께 보내는 제목
  items: ShareItem[];
  hidden: string; // 공유하지 않는 정보 안내
  onDone: () => void;
  onCancel: () => void;
}) {
  const { share } = useMockState();
  const [picked, setPicked] = useState(items.map((i) => i.id));
  const chosen = items.filter((i) => picked.includes(i.id));

  return (
    <div className="stack">
      <div className="stack" role="group" aria-label="보낼 내용" style={{ gap: "var(--space-2)" }}>
        <span className="small" style={{ fontWeight: 700 }}>
          보낼 내용
        </span>
        {items.map((i) => (
          <label key={i.id} className="row small" style={{ flexWrap: "nowrap" }}>
            <input
              type="checkbox"
              checked={picked.includes(i.id)}
              onChange={(e) => setPicked((xs) => (e.target.checked ? [...xs, i.id] : xs.filter((x) => x !== i.id)))}
            />
            <span>{i.label}</span>
          </label>
        ))}
      </div>

      <div className="card stack" style={{ background: "var(--color-surface-muted)", gap: "var(--space-2)" }}>
        <span className="muted tiny">받는 사람에게 보이는 내용</span>
        {title && <strong>{title}</strong>}
        {chosen.length === 0 && <span className="muted small">보낼 내용을 하나 이상 골라주세요.</span>}
        <div className="row" style={{ alignItems: "flex-start" }}>
          {chosen.map(
            (i) =>
              i.photo && (
                <div key={i.id} style={{ width: 96 }}>
                  <Polaroid photo={i.photo} caption={null} />
                </div>
              ),
          )}
        </div>
        {chosen.map(
          (i) =>
            i.text && (
              <p key={i.id} className="small">
                {i.text}
              </p>
            ),
        )}
      </div>

      <div className="notice">
        <Icon name="shield" />
        <span>
          링크를 받은 사람은 로그인하지 않아도 {SHARE_DAYS}일 동안({fmtDate(SHARE_UNTIL)}까지) 볼 수 있어요. 다시 공유하면 새 링크로 {SHARE_DAYS}일이 다시 시작돼요. {hidden}
        </span>
      </div>
      <div className="row" style={{ justifyContent: "flex-end" }}>
        <button className="btn btn-ghost" type="button" onClick={onCancel}>
          취소
        </button>
        <button
          className="btn btn-primary"
          type="button"
          disabled={chosen.length === 0}
          onClick={() => {
            share(shareKey, { items: chosen.map((i) => i.label), until: SHARE_UNTIL });
            onDone();
          }}
        >
          카카오톡으로 보내기
        </button>
      </div>
    </div>
  );
}

/** 활성 공유 링크 확인·해제 */
export function ShareStatus({ shareKey, onRevoked }: { shareKey: string; onRevoked: () => void }) {
  const { shares, unshare } = useMockState();
  const link = shares[shareKey];
  if (!link) return null;
  return (
    <div className="notice is-warm">
      <Icon name="link" />
      <div className="row between" style={{ flex: 1 }}>
        <span>
          <b>공유 중</b> · {link.items.join(", ")} · {fmtDate(link.until)}까지
        </span>
        <button
          className="btn btn-outline btn-sm"
          type="button"
          onClick={() => {
            unshare(shareKey);
            onRevoked();
          }}
        >
          공유 해제
        </button>
      </div>
    </div>
  );
}
