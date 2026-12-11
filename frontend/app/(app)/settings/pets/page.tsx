"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { PageHeader, PetAvatar } from "../../../_components/ui";
import { PET_LIMIT, age, diaries, pets as initialPets, photos, statusLabel, vetRecords, type Pet, type PetStatus } from "../../../_mock/data";

const statusMeta: Record<PetStatus, { icon: string; title: string; desc: string }> = {
  living: { icon: "🏡", title: "함께 생활 중", desc: "모든 기능을 사용해요." },
  moved: { icon: "🤝", title: "다른 가정으로 이동 (양도·분양)", desc: "새 일정·알림은 멈추고, 지금까지의 추억은 모두 보관해요." },
  deceased: { icon: "🌈", title: "무지개다리를 건넜어요", desc: "새 일정·알림은 멈추고, 지금까지의 추억은 모두 보관해요." },
};

export default function PetsSettingsPage() {
  const [pets, setPets] = useState(initialPets);
  const [statusFor, setStatusFor] = useState<Pet | null>(null);
  const [nextStatus, setNextStatus] = useState<PetStatus>("living");
  const [deleteFor, setDeleteFor] = useState<Pet | null>(null);
  const [step, setStep] = useState(1);
  const [typed, setTyped] = useState("");

  const full = pets.length >= PET_LIMIT;

  const openDelete = (p: Pet) => {
    setDeleteFor(p);
    setStep(1);
    setTyped("");
  };

  const toggleListed = (id: string) => setPets((ps) => ps.map((x) => (x.id === id ? { ...x, listed: !x.listed } : x)));

  return (
    <>
      <PageHeader
        title="반려동물 관리"
        desc="환경설정 › 반려동물 관리"
        actions={
          <button className="btn btn-primary" type="button" disabled={full}>
            <Icon name="plus" /> 반려동물 등록
          </button>
        }
      />

      <div className="card row between" style={{ maxWidth: 820, marginBottom: "var(--space-4)", gap: "var(--space-3)" }}>
        <div className="stack" style={{ gap: 2 }}>
          <strong>
            등록 <span className="num">{pets.length}</span> / {PET_LIMIT}마리
          </strong>
          <span className="muted small">곁에 없는 아이와 등록 해제한 아이도 포함돼요. 영구 삭제해야 자리가 생겨요.</span>
        </div>
        <div className="hbar-track" style={{ flex: "1 1 160px", maxWidth: 240 }} aria-hidden="true">
          <div className="hbar-fill" style={{ width: `${(pets.length / PET_LIMIT) * 100}%`, background: "var(--color-primary)" }} />
        </div>
      </div>

      <ul className="stack" style={{ maxWidth: 820 }}>
        {pets.map((p) => {
          const memorial = p.status !== "living";
          return (
            <li key={p.id} className={`card card-lg${memorial || !p.listed ? " is-memorial-card" : ""}`}>
              <div className="row" style={{ flexWrap: "nowrap", gap: "var(--space-4)", alignItems: "flex-start" }}>
                <PetAvatar pet={p} size={64} />
                <div className="grow stack" style={{ gap: 6 }}>
                  <div className="row">
                    <h2>{p.name}</h2>
                    {memorial && <span className="memorial-star">✦</span>}
                    <span className={`badge ${memorial ? "badge-memorial" : "badge-saved"}`}>{statusLabel[p.status]}</span>
                    {!p.listed && <span className="badge">등록 해제됨</span>}
                  </div>
                  <p className="muted small">
                    {p.species === "dog" ? "강아지" : "고양이"} · {p.breed} · {p.sex} · {memorial ? `${p.birth.slice(0, 4)}년생` : age(p.birth)}
                  </p>
                  <div className="row" style={{ marginTop: "var(--space-2)" }}>
                    <button className="btn btn-outline btn-sm" type="button">
                      <Icon name="pencil" size={16} /> 정보 수정
                    </button>
                    <button
                      className="btn btn-outline btn-sm"
                      type="button"
                      onClick={() => {
                        setStatusFor(p);
                        setNextStatus(p.status);
                      }}
                    >
                      생활 상태 변경
                    </button>
                    <button className="btn btn-outline btn-sm" type="button" onClick={() => toggleListed(p.id)}>
                      {p.listed ? "등록 해제" : "목록에 다시 표시"}
                    </button>
                    <button className="btn btn-danger btn-sm" type="button" onClick={() => openDelete(p)}>
                      영구 삭제
                    </button>
                  </div>
                </div>
              </div>
            </li>
          );
        })}
      </ul>

      <p className="help" style={{ marginTop: "var(--space-4)", maxWidth: 820 }}>
        등록 해제는 활성 목록에서만 숨기고 사진·다이어리·건강 기록은 그대로 보관해요. 등록 가능 수는 늘어나지 않아요.
      </p>

      {/* 생활 상태 변경 (FR-009, FR-010) */}
      {statusFor && (
        <div className="modal-scrim" onClick={() => setStatusFor(null)}>
          <div className="modal" role="dialog" aria-modal="true" aria-label="생활 상태 변경" onClick={(e) => e.stopPropagation()}>
            <h2>{statusFor.name}의 생활 상태 변경</h2>
            <div className="stack" role="radiogroup" style={{ gap: "var(--space-2)" }}>
              {(Object.keys(statusMeta) as PetStatus[]).map((s) => (
                <button key={s} type="button" role="radio" aria-checked={nextStatus === s} className="radio-card" onClick={() => setNextStatus(s)}>
                  <span style={{ fontSize: 22 }}>{statusMeta[s].icon}</span>
                  <span className="stack" style={{ gap: 2 }}>
                    <strong>{statusMeta[s].title}</strong>
                    <span className="muted small">{statusMeta[s].desc}</span>
                  </span>
                </button>
              ))}
            </div>
            {nextStatus !== "living" && (
              <div className="notice is-memorial">
                <Icon name="star" />
                <span>
                  상태 변경은 삭제가 아니에요. 과거 사진 정리와 추억 다이어리 만들기는 계속할 수 있어요. 다른 아이와 함께 잡힌 일정은 {statusFor.name}의 알림만
                  멈춰요.
                </span>
              </div>
            )}
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn btn-ghost" type="button" onClick={() => setStatusFor(null)}>
                취소
              </button>
              <button
                className="btn btn-primary"
                type="button"
                onClick={() => {
                  setPets((ps) => ps.map((x) => (x.id === statusFor.id ? { ...x, status: nextStatus } : x)));
                  setStatusFor(null);
                }}
              >
                변경하기
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 영구 삭제 (2단계, FR-011) */}
      {deleteFor && (
        <div className="modal-scrim" onClick={() => setDeleteFor(null)}>
          <div className="modal" role="alertdialog" aria-modal="true" aria-label="영구 삭제" onClick={(e) => e.stopPropagation()}>
            <span className="badge">단계 {step} / 2</span>
            {step === 1 ? (
              <>
                <h2>{deleteFor.name}을(를) 영구 삭제할까요?</h2>
                <p className="muted">영구 삭제하면 되돌릴 수 없어요. 삭제되는 범위를 확인해 주세요.</p>
                <ul className="card" style={{ boxShadow: "none", background: "var(--color-surface-muted)" }}>
                  {[
                    ["삭제 · 단독 사진", `${photos.filter((x) => x.petIds.length === 1 && x.petIds[0] === deleteFor.id).length}장`],
                    ["삭제 · 다이어리와 전용 사진 사본", `${diaries.filter((x) => x.petId === deleteFor.id).length}편`],
                    ["삭제 · 진료·건강 기록", `${vetRecords.filter((x) => x.petId === deleteFor.id).length}건`],
                    ["유지 · 함께 찍힌 공유 사진", `${photos.filter((x) => x.petIds.length > 1 && x.petIds.includes(deleteFor.id)).length}장 (연결만 해제)`],
                  ].map(([k, v]) => (
                    <li key={k} className="row between small" style={{ padding: "4px 0" }}>
                      <span className="muted">{k}</span>
                      <b className="num">{v}</b>
                    </li>
                  ))}
                </ul>
                <div className="notice">
                  <Icon name="info" />
                  <span>
                    다른 반려동물과 공유하는 사진·활동과, 다른 반려동물의 다이어리에 들어간 사진 사본은 그대로 남아요. {deleteFor.name}와(과)의 연결만 정리해요. 삭제 후
                    등록 가능 수가 1 늘어나요.
                  </span>
                </div>
                {deleteFor.status === "living" && (
                  <div className="notice is-memorial">
                    <Icon name="star" />
                    <span>
                      곁을 떠났다면 삭제 대신 <b>생활 상태 변경</b>이나 <b>등록 해제</b>로 추억을 보관할 수 있어요.
                    </span>
                  </div>
                )}
                <div className="row" style={{ justifyContent: "flex-end" }}>
                  <button className="btn btn-ghost" type="button" onClick={() => setDeleteFor(null)}>
                    취소
                  </button>
                  <button className="btn btn-danger" type="button" onClick={() => setStep(2)}>
                    계속하기
                  </button>
                </div>
              </>
            ) : (
              <>
                <h2>마지막으로 확인할게요</h2>
                <div className="field">
                  <label htmlFor="confirm-name">
                    확인을 위해 반려동물 이름 <b>{deleteFor.name}</b>을(를) 입력해 주세요.
                  </label>
                  <input id="confirm-name" className="input" value={typed} onChange={(e) => setTyped(e.target.value)} autoComplete="off" />
                </div>
                <div className="row" style={{ justifyContent: "flex-end" }}>
                  <button className="btn btn-ghost" type="button" onClick={() => setStep(1)}>
                    이전
                  </button>
                  <button
                    className="btn btn-danger is-filled"
                    type="button"
                    disabled={typed !== deleteFor.name}
                    onClick={() => {
                      setPets((ps) => ps.filter((x) => x.id !== deleteFor.id));
                      setDeleteFor(null);
                    }}
                  >
                    영구 삭제하기
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
}
