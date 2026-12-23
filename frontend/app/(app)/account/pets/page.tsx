"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { EmptyState, Modal, PageHeader } from "../../../_components/ui";
import { ApiError } from "../../../_lib/api";
import { useSession } from "../../../_lib/session";
import { fmtDate, speciesLabel } from "../../../_mock/data";
import { PetForm } from "./_components/PetForm";
import { createPet, fetchPet, previewAge, updatePet, type Pet, type PetInput } from "./_lib/pets";

const errorText = (error: unknown) =>
  error instanceof ApiError ? error.message : "크럼비에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.";

export default function AccountPetsPage() {
  const [pet, setPet] = useState<Pet | null | undefined>(undefined); // undefined = 불러오는 중
  const [loadFailed, setLoadFailed] = useState(false);
  const [editing, setEditing] = useState(false);
  // 등록 전 재확인 (FR-004). key는 다시 시도해도 두 번 등록되지 않게 한다
  const [pending, setPending] = useState<{ input: PetInput; key: string } | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const { setPetId } = useSession();

  const showPet = useCallback(
    (next: Pet | null) => {
      setPet(next);
      if (next) setPetId(next.id);
    },
    [setPetId],
  );

  const load = useCallback(() => {
    setLoadFailed(false);
    fetchPet().then(showPet, () => setLoadFailed(true));
  }, [showPet]);

  useEffect(load, [load]);

  const close = () => {
    if (saving) return;
    setPending(null);
    setEditing(false);
    setError("");
  };

  const save = async (request: () => Promise<Pet>) => {
    setSaving(true);
    setError("");
    try {
      showPet(await request());
      setPending(null);
      setEditing(false);
    } catch (e) {
      setError(errorText(e));
      // 다른 탭에서 이미 등록했으면 그 반려동물을 보여준다
      if (e instanceof ApiError && e.code === "pet_already_registered") {
        const registered = await fetchPet().catch(() => null);
        if (registered) {
          showPet(registered);
          setPending(null);
        }
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div>
        <Link href="/account" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 내 계정
        </Link>
      </div>
      <PageHeader title="반려동물 관리" desc="반려동물 정보를 등록하고 수정해요." />

      <div className="stack" style={{ maxWidth: 720 }}>
        {loadFailed ? (
          <EmptyState
            title="반려동물 정보를 불러오지 못했어요"
            desc="잠시 뒤 다시 시도해 주세요."
            action={
              <button className="btn btn-primary" type="button" onClick={load}>
                다시 시도
              </button>
            }
          />
        ) : pet === undefined ? (
          <p className="muted" role="status">
            불러오는 중이에요
          </p>
        ) : pet ? (
          <>
            {error && !editing && (
              <div className="notice" role="alert">
                <Icon name="info" />
                <span>{error}</span>
              </div>
            )}
            <section className="card card-lg">
              <div className="stack" style={{ gap: "var(--space-2)" }}>
                <div className="row">
                  <h2>{pet.name}</h2>
                </div>
                <p className="muted small">
                  {speciesLabel[pet.species]} · {pet.display_age}
                  {pet.birth_date && ` · ${fmtDate(pet.birth_date, true)} 출생`}
                  {pet.adopted_on && ` · ${fmtDate(pet.adopted_on, true)} 입양`}
                </p>
                <div className="row">
                  <button
                    className="btn btn-outline btn-sm"
                    type="button"
                    onClick={() => {
                      setError("");
                      setEditing(true);
                    }}
                  >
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
            <PetForm onSave={(input) => setPending({ input, key: crypto.randomUUID() })} />
          </section>
        )}
      </div>

      {pending && (
        <Modal label="반려동물 등록 확인" alert onClose={close}>
          <h2>{pending.input.name}, 이대로 등록할까요?</h2>
          <p>
            {speciesLabel[pending.input.species]} · {previewAge(pending.input)}
          </p>
          <p className="muted">이 계정에는 한 마리만, 한 번만 등록할 수 있어요. 등록한 뒤에는 다른 반려동물로 바꾸거나 다시 등록할 수 없어요.</p>
          {error && (
            <div className="notice is-danger" role="alert">
              <Icon name="alert" />
              <span>{error}</span>
            </div>
          )}
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" disabled={saving} onClick={close}>
              다시 보기
            </button>
            <button
              className="btn btn-primary"
              type="button"
              disabled={saving}
              onClick={() => save(() => createPet(pending.input, pending.key))}
            >
              {saving ? "등록하는 중" : "확인하고 등록하기"}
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
            saving={saving}
            error={error}
            onSave={(_, changes) => (Object.keys(changes).length ? save(() => updatePet(pet.id, changes)) : close())}
          />
        </Modal>
      )}
    </>
  );
}
