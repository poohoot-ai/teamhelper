"use client";

import Link from "next/link";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { PageHeader } from "../../_components/ui";
import { petLabel, statusLabel } from "../../_mock/data";

/** 환경설정 (FR-063). 가족 구성원 관리는 P2 예약 메뉴라 화면에 노출하지 않는다 (FR-068). */
export default function SettingsPage() {
  const { pet, everRegistered } = useMockState();
  const summary = pet ? `${petLabel(pet)} · ${statusLabel[pet.status]}` : everRegistered ? "등록된 반려동물이 없어요" : "아직 등록하지 않았어요";

  return (
    <>
      <PageHeader title="환경설정" desc="반려동물 정보를 관리해요." />
      <div className="stack" style={{ maxWidth: 720 }}>
        <Link href="/settings/pets" className="card row" style={{ flexWrap: "nowrap", gap: "var(--space-3)" }}>
          <span className="date-box" style={{ background: "var(--color-primary-soft)", color: "var(--color-primary)" }}>
            <Icon name="paw" size={24} />
          </span>
          <div style={{ flex: 1 }}>
            <strong>반려동물 관리</strong>
            <div className="muted small">{summary}</div>
          </div>
          <Icon name="right" />
        </Link>
        <p className="help">알림 시각과 이메일 알림은 화면 위쪽 종 모양, 비밀번호 변경과 회원 탈퇴는 그 옆 프로필에서 바꿀 수 있어요.</p>
      </div>
    </>
  );
}
