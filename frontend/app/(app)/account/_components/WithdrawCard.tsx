"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { Modal } from "../../../_components/ui";
import { useSession } from "../../../_lib/session";
import { providerLabel } from "../../../_mock/data";

/** 회원 탈퇴 2단계 확인 (FR-009, P1). 화면만 있고 아직 실제로 탈퇴하지 않는다 */
export function WithdrawCard() {
  const router = useRouter();
  const provider = providerLabel[useSession().me.provider];
  const [step, setStep] = useState<1 | 2 | null>(null); // 탈퇴 확인 단계
  const [agree, setAgree] = useState(false);
  const [verified, setVerified] = useState(false); // 탈퇴 전 카카오·구글 본인 확인

  return (
    <>
      <section className="card card-lg stack">
        <h2>회원 탈퇴</h2>
        <p className="muted">탈퇴하면 계정과 모든 기록이 바로 삭제되고 되돌릴 수 없어요.</p>
        <div>
          <button
            className="btn btn-danger"
            type="button"
            onClick={() => {
              setAgree(false);
              setVerified(false);
              setStep(1);
            }}
          >
            회원 탈퇴
          </button>
        </div>
      </section>

      {step === 1 && (
        <Modal label="회원 탈퇴 안내" alert onClose={() => setStep(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            단계 1 / 2
          </span>
          <h2>탈퇴하면 모두 삭제돼요</h2>
          <ul className="stack small" style={{ gap: "var(--space-2)", paddingLeft: "var(--space-4)", listStyle: "disc" }}>
            <li>피드 게시물과 사진, 만들던 앨범의 임시 파일</li>
            <li>활동, 일정, 몸무게, 건강 메모, 진료 이력</li>
            <li>챗봇 대화, 받은 알림, 예약된 알림</li>
            <li>반려동물 정보와 등록 이력, 계정 정보와 알림용 이메일</li>
          </ul>
          <div className="notice is-danger">
            <Icon name="alert" />
            <span>유예기간이 없고 복구할 수 없어요. 탈퇴하는 즉시 로그인과 기록 접근이 막혀요. 백업에 남은 정보는 보관 기간이 지나면 사라져요.</span>
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setStep(null)}>
              취소
            </button>
            <button className="btn btn-danger" type="button" onClick={() => setStep(2)}>
              계속하기
            </button>
          </div>
        </Modal>
      )}
      {step === 2 && (
        <Modal label="회원 탈퇴 최종 확인" alert onClose={() => setStep(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            단계 2 / 2
          </span>
          <h2>정말 지금 탈퇴할까요?</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              // TODO(#46): 탈퇴 API(P1)가 준비되면 먼저 호출한다
              router.push("/login?result=withdrawn");
            }}
          >
            <div className="row between">
              <span className="small">{verified ? "본인 확인을 마쳤어요." : "탈퇴하려면 본인 확인이 필요해요."}</span>
              <button className="btn btn-outline btn-sm" type="button" disabled={verified} onClick={() => setVerified(true)}>
                {provider}로 본인 확인
              </button>
            </div>
            <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
              <span>모든 기록이 바로 삭제되고 복구할 수 없다는 점을 확인했어요.</span>
            </label>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setStep(null)}>
                취소
              </button>
              <button className="btn btn-danger is-filled" type="submit" disabled={!agree || !verified}>
                지금 탈퇴하기
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
