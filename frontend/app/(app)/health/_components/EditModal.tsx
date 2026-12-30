"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { Modal } from "../../../_components/ui";
import { errorText, kstDate } from "../../feed/_lib/feed";

export type Field = {
  name: string;
  label: string;
  type: "text" | "textarea" | "date" | "weight" | "select";
  value: string;
  options?: [value: string, label: string][];
  required?: boolean;
  maxLength?: number;
  help?: string;
  /** 다른 칸의 값이 이것일 때만 보여준다 */
  when?: [name: string, value: string];
};

/** 저장하는 동안 닫히지 않고, 실패하면 입력한 내용을 그대로 두는 모달 */
export function SaveModal({
  title,
  wide,
  onSave,
  onClose,
  children,
}: {
  title: string;
  wide?: boolean;
  onSave: () => Promise<void>;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const close = () => !saving && onClose();

  const submit = async () => {
    setSaving(true);
    setError("");
    try {
      await onSave();
      onClose();
    } catch (e) {
      setError(errorText(e));
      setSaving(false);
    }
  };

  return (
    <Modal label={title} wide={wide} onClose={close}>
      <h2>{title}</h2>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        {children}
        {error && (
          <div className="notice is-danger" role="alert">
            <Icon name="alert" />
            <span>{error}</span>
          </div>
        )}
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn btn-ghost" type="button" disabled={saving} onClick={close}>
            취소
          </button>
          <button className="btn btn-primary" type="submit" disabled={saving}>
            {saving ? "저장하는 중" : "저장하기"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

/** 건강 기록 수정 폼. 어떤 값을 고치는지는 호출하는 쪽이 fields로 정한다. */
export function EditModal({
  title,
  fields,
  onSave,
  onClose,
}: {
  title: string;
  fields: Field[];
  onSave: (values: Record<string, string>) => Promise<void>;
  onClose: () => void;
}) {
  const [values, setValues] = useState(() => Object.fromEntries(fields.map((f) => [f.name, f.value])));
  return (
    <SaveModal title={title} onSave={() => onSave(values)} onClose={onClose}>
      {fields
        .filter((f) => !f.when || values[f.when[0]] === f.when[1])
        .map((f) => {
          const props = {
            id: `edit-${f.name}`,
            className: "input",
            required: f.required,
            value: values[f.name],
            onChange: (e: { target: { value: string } }) => setValues({ ...values, [f.name]: e.target.value }),
          };
          return (
            <div className="field" key={f.name}>
              <label htmlFor={props.id}>{f.label}</label>
              {f.type === "select" ? (
                <select {...props}>
                  {f.options?.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              ) : f.type === "textarea" ? (
                <textarea {...props} rows={4} maxLength={f.maxLength} style={{ padding: "var(--space-3) var(--space-4)" }} />
              ) : f.type === "weight" ? (
                <input {...props} {...weightInput} />
              ) : (
                <input {...props} type={f.type} maxLength={f.maxLength} max={f.type === "date" ? kstDate() : undefined} />
              )}
              {f.help && <span className="help">{f.help}</span>}
            </div>
          );
        })}
    </SaveModal>
  );
}

/** 서버가 받는 몸무게 범위: 0 초과 150kg 이하, 소수 2자리 */
export const weightInput = { type: "number", step: "0.01", min: "0.01", max: "150" };
