"use client";

import { useState } from "react";
import { Icon } from "../../../../_components/Icon";
import { speciesEmoji, speciesLabel } from "../../../../_mock/data";
import { ageFromBirth, currentAge, todayKst, type AgeUnit, type Pet, type PetInput } from "../_lib/pets";

/** 반려동물 등록·정보 수정 폼 (FR-010). 이름·종류·나이는 필수, 생년월일·입양일은 선택 */
export function PetForm({
  pet,
  saving,
  error,
  onSave,
  onCancel,
}: {
  pet?: Pet;
  saving?: boolean;
  error?: string;
  /** 등록할 때는 모든 값을, 수정할 때는 바뀐 값만 넘긴다 */
  onSave: (input: PetInput, changes: Partial<PetInput>) => void;
  onCancel?: () => void;
}) {
  const today = todayKst();
  const initialAge = pet ? String(currentAge(pet)) : "";
  const [name, setName] = useState(pet?.name ?? "");
  const [species, setSpecies] = useState<Pet["species"] | null>(pet?.species ?? null);
  const [age, setAge] = useState(initialAge);
  const [unit, setUnit] = useState<AgeUnit>(pet?.age_unit ?? "year");
  const [birth, setBirth] = useState(pet?.birth_date ?? "");
  const [adoption, setAdoption] = useState(pet?.adopted_on ?? "");

  const fromBirth = birth ? ageFromBirth(birth, unit) : null;
  // 서버와 같이 1 차이까지는 받는다 (API-017 처리 규칙 3)
  const mismatch = fromBirth !== null && age !== "" && Math.abs(fromBirth - Number(age)) > 1;
  const ready = name.trim() !== "" && species !== null && age !== "" && !mismatch && !saving;

  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        if (!ready || !species) return;
        const input: PetInput = {
          name: name.trim(),
          species,
          age_value: Number(age),
          age_unit: unit,
          birth_date: birth || null,
          adopted_on: adoption || null,
        };
        const changes: Partial<PetInput> = {};
        if (input.name !== pet?.name) changes.name = input.name;
        if (input.species !== pet?.species) changes.species = input.species;
        if (input.adopted_on !== pet?.adopted_on) changes.adopted_on = input.adopted_on;
        // 나이를 보내면 기준일이 오늘로 바뀌므로 나이나 생년월일을 고쳤을 때만 함께 보낸다 (API-018 처리 규칙 2)
        if (age !== initialAge || unit !== pet?.age_unit || input.birth_date !== pet?.birth_date) {
          changes.age_value = input.age_value;
          changes.age_unit = input.age_unit;
          changes.birth_date = input.birth_date;
        }
        onSave(input, changes);
      }}
    >
      <div className="field">
        <label htmlFor="pet-name">이름 (필수)</label>
        <input id="pet-name" className="input" required maxLength={20} value={name} onChange={(e) => setName(e.target.value)} />
      </div>
      <div className="field">
        <span className="small" style={{ fontWeight: 700 }} id="species-label">
          종류 (필수)
        </span>
        <div className="grid-2" role="radiogroup" aria-labelledby="species-label">
          {(["dog", "cat"] as const).map((s) => (
            <button key={s} type="button" role="radio" aria-checked={species === s} className="radio-card" onClick={() => setSpecies(s)}>
              <span aria-hidden="true">{speciesEmoji[s]}</span>
              <strong>{speciesLabel[s]}</strong>
            </button>
          ))}
        </div>
      </div>
      <div className="field">
        <label htmlFor="pet-age">나이 (필수)</label>
        <div className="row" style={{ flexWrap: "nowrap" }}>
          <input
            id="pet-age"
            className="input"
            type="number"
            min={0}
            max={480}
            step={1}
            required
            value={age}
            onChange={(e) => setAge(e.target.value)}
            aria-describedby="age-help"
            aria-invalid={mismatch}
          />
          <div className="seg" role="group" aria-label="나이 단위" style={{ flex: "none" }}>
            <button type="button" aria-pressed={unit === "year"} onClick={() => setUnit("year")}>
              세
            </button>
            <button type="button" aria-pressed={unit === "month"} onClick={() => setUnit("month")}>
              개월
            </button>
          </div>
        </div>
        <span id="age-help" className="help">
          생년월일을 모르면 오늘을 기준으로 나이를 저장하고, 시간이 지나면 “약 2살”처럼 나이를 늘려 보여줘요. 12개월부터는 살로 표시해요.
        </span>
      </div>
      <div className="field">
        <label htmlFor="pet-birth">생년월일 (선택)</label>
        <input id="pet-birth" className="input" type="date" max={today} value={birth} onChange={(e) => setBirth(e.target.value)} aria-describedby="birth-help" />
        <span id="birth-help" className="help">
          생일 알림에도 써요 (P1). 나이만 입력하면 생일 알림은 보내지 않아요.
        </span>
        {mismatch && (
          <span className="help is-error" role="alert">
            생년월일로 계산하면 {fromBirth}
            {unit === "year" ? "살이에요" : "개월이에요"}. 나이나 생년월일을 확인해 주세요.
          </span>
        )}
      </div>
      <div className="field">
        <label htmlFor="pet-adoption">입양일 (선택)</label>
        <input
          id="pet-adoption"
          className="input"
          type="date"
          min={birth || undefined}
          max={today}
          value={adoption}
          onChange={(e) => setAdoption(e.target.value)}
          aria-describedby="adoption-help"
        />
        <span id="adoption-help" className="help">
          가족이 된 날이에요. 기념일 알림에 써요 (P1). 나이 계산에는 쓰지 않아요.
        </span>
      </div>
      {error && (
        <div className="notice is-danger" role="alert">
          <Icon name="alert" />
          <span>{error}</span>
        </div>
      )}
      <div className="row" style={{ justifyContent: "flex-end" }}>
        {onCancel && (
          <button className="btn btn-ghost" type="button" disabled={saving} onClick={onCancel}>
            취소
          </button>
        )}
        <button className="btn btn-primary" type="submit" disabled={!ready}>
          {saving ? "저장하는 중" : pet ? "저장하기" : "등록하기"}
        </button>
      </div>
    </form>
  );
}
