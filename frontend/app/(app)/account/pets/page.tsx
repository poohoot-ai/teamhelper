"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";
import { Modal, PageHeader } from "../../../_components/ui";
import { ageText, fmtDate, speciesLabel, type Pet } from "../../../_mock/data";
import { PetForm } from "./_components/PetForm";

export default function AccountPetsPage() {
  const { pet, savePet } = useMockState();
  const [editing, setEditing] = useState(false);
  const [pending, setPending] = useState<Pet | null>(null); // 등록 전 재확인 (FR-004)
  const close = () => setEditing(false);

  return (
    <>
      <div>
        <Link href="/account" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 내 계정
        </Link>
      </div>
      <PageHeader title="반려동물 관리" desc="반려동물 정보를 등록하고 수정해요." />

      <div className="stack" style={{ maxWidth: 720 }}>
        {pet ? (
          <>
            <section className="card card-lg">
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <div className="row">
                  <h2>{pet.name}</h2>
                </div>
                <p className="muted small">
                  {speciesLabel[pet.species]} · {ageText(pet)}
                  {pet.birth && ` · ${fmtDate(pet.birth, true)} 출생`}
                  {pet.adoption && ` · ${fmtDate(pet.adoption, true)} 입양`}
                </p>
                <div className="row">
                  <button className="btn btn-outline btn-sm" type="button" onClick={() => setEditing(true)}>
                    <Icon name="pencil" size={16} /> 정보 수정
                  </button>
                </div>
              </div>
            </section>
            <p className="help">
              한 계정에는 반려동물을 한 마리만, 한 번만 등록할 수 있어요. 잘못 적은 내용은 정보 수정에서 고칠 수 있어요.
            </p>
          </>
        ) : (
          <section className="card card-lg stack">
            <h2>반려동물 등록</h2>
            <div className="notice">
              <Icon name="info" />
              <span>한 계정에는 한 마리만, 한 번만 등록할 수 있어요. 나중에 삭제해도 다시 등록할 수 없어요. 잘못 적은 내용은 등록한 뒤에도 고칠 수 있어요.</span>
            </div>
            <PetForm onSave={setPending} />
          </section>
        )}
      </div>

      {pending && (
        <Modal label="반려동물 등록 확인" alert onClose={() => setPending(null)}>
          <h2>{pending.name}, 이대로 등록할까요?</h2>
          <p>
            {speciesLabel[pending.species]} · {ageText(pending)}
          </p>
          <p className="muted">이 계정에는 한 마리만, 한 번만 등록할 수 있어요. 등록한 뒤에는 다른 반려동물로 바꾸거나 다시 등록할 수 없어요.</p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setPending(null)}>
              다시 보기
            </button>
            <button
              className="btn btn-primary"
              type="button"
              onClick={() => {
                savePet(pending);
                setPending(null);
              }}
            >
              확인하고 등록하기
            </button>
          </div>
        </Modal>
      )}

      {pet && editing && (
        <Modal label="반려동물 정보 수정" onClose={close}>
          <h2>정보 수정</h2>
          <PetForm
            pet={pet}
            onCancel={close}
            onSave={(next) => {
              savePet(next);
              close();
            }}
          />
        </Modal>
      )}
    </>
  );
}
