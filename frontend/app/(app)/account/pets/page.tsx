"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState } from "../../../_components/MockState";
import { Modal, PageHeader, PetAvatar } from "../../../_components/ui";
import { ageText, fmtDate, speciesLabel } from "../../../_mock/data";
import { PetForm } from "./_components/PetForm";

export default function AccountPetsPage() {
  const { pet, savePet } = useMockState();
  const [editing, setEditing] = useState(false);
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
              <div className="row" style={{ flexWrap: "nowrap", gap: "var(--space-4)", alignItems: "flex-start" }}>
                <PetAvatar pet={pet} size={64} />
                <div className="stack" style={{ gap: "var(--space-2)", flex: 1 }}>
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
              </div>
            </section>
            <p className="help">
              한 계정에는 반려동물을 한 마리만, 한 번만 등록할 수 있어요. 등록한 뒤에는 다른 반려동물로 바꿀 수 없어요.
            </p>
          </>
        ) : (
          <section className="card card-lg stack">
            <h2>반려동물 등록</h2>
            <div className="notice">
              <Icon name="info" />
              <span>한 계정에는 한 마리만, 한 번만 등록할 수 있어요. 등록한 뒤에는 다른 반려동물로 바꿀 수 없어요.</span>
            </div>
            <PetForm onSave={savePet} />
          </section>
        )}
      </div>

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
