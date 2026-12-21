"use client";

import Link from "next/link";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { PageHeader } from "../../_components/ui";
import { ageText, providerLabel, speciesLabel } from "../../_mock/data";
import { useSession } from "../../_lib/session";
import { NotifyEmailCard } from "./_components/NotifyEmailCard";
import { WithdrawCard } from "./_components/WithdrawCard";

/** 회원 탈퇴는 P1이다. 탈퇴 API를 연결할 때 켠다 (FR-003, FR-009) */
const WITHDRAW_ENABLED = false;

/** 내 계정: 상단 우측 프로필에서 들어온다 (FR-003, FR-007, FR-008, FR-009). 반려동물 관리 진입점도 여기에 둔다 (FR-010) */
export default function AccountPage() {
  const { pet } = useMockState(); // 반려동물 API 연결은 3.6에서 한다
  const { me, logout } = useSession();
  const provider = providerLabel[me.provider];

  return (
    <>
      <PageHeader title="내 계정" desc="반려동물과 계정 정보, 알림용 이메일을 관리해요." />

      <div className="stack-lg" style={{ maxWidth: 720 }}>
        <Link href="/account/pets" className="card row" style={{ flexWrap: "nowrap", gap: "var(--space-3)" }}>
          <span className="date-box" style={{ background: "var(--color-primary-soft)", color: "var(--color-primary)" }}>
            <Icon name="paw" size={24} />
          </span>
          <div style={{ flex: 1 }}>
            <strong>반려동물 관리</strong>
            <div className="muted small">
              {pet ? `${pet.name} · ${speciesLabel[pet.species]} · ${ageText(pet)}` : "아직 등록하지 않았어요"}
            </div>
          </div>
          <Icon name="right" />
        </Link>

        <section className="card card-lg stack">
          <h2>계정 정보</h2>
          <div className="row between">
            <div>
              <div className="muted small">로그인 방법</div>
              <strong>{provider} 간편로그인</strong>
            </div>
            <span className="badge badge-saved">사용 중</span>
          </div>
          <div>
            <div className="muted small">{provider} 계정 이메일</div>
            {me.provider_email ? <strong>{me.provider_email}</strong> : <span className="muted">{provider}에서 제공하지 않음</span>}
          </div>
          <p className="help">
            가입할 때 쓴 {provider} 계정으로만 로그인해요. 다른 로그인 방법을 연결하거나 다른 크럼비 계정과 기록을 합칠 수 없어요. 비밀번호는 {provider}에서 관리해요.
          </p>
          <div>
            <button className="btn btn-ghost btn-sm" type="button" onClick={logout}>
              <Icon name="logout" size={18} /> 로그아웃
            </button>
          </div>
        </section>

        <NotifyEmailCard />

        {WITHDRAW_ENABLED && <WithdrawCard />}
      </div>
    </>
  );
}
