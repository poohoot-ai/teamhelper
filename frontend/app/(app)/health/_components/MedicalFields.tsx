"use client";

import { useId } from "react";
import { Icon } from "../../../_components/Icon";
import { kstDate } from "../../feed/_lib/feed";
import {
  documentTypeLabel,
  entryMethodLabel,
  itemLabel,
  visitTypeLabel,
  type DocumentType,
  type MedicalDraft,
  type MedicalItem,
  type MedicalVisit,
  type VisitType,
} from "../_lib/health";
import { weightInput } from "./EditModal";

/** 진료 폼에 입력한 값. 빈 문자열은 미기록이다 */
export type MedicalValues = {
  visited_on: string;
  hospital_name: string;
  visit_type: VisitType | "";
  summary: string;
  items: MedicalItem[];
  document_type: DocumentType | "";
  weight_kg: string;
};

export const blankValues: MedicalValues = {
  visited_on: "",
  hospital_name: "",
  visit_type: "",
  summary: "",
  items: [],
  document_type: "",
  weight_kg: "",
};

/** 읽지 못한 값은 추측해 채우지 않고 비워 둔다 */
export const toValues = (v: MedicalDraft | MedicalVisit): MedicalValues => ({
  visited_on: v.visited_on ?? "",
  hospital_name: v.hospital_name ?? "",
  visit_type: v.visit_type ?? "",
  summary: v.summary ?? "",
  items: v.items,
  document_type: v.document_type ?? "",
  weight_kg: "weight_kg" in v && v.weight_kg !== null ? String(v.weight_kg) : "",
});

/** 요청에 담을 값. 필수 칸은 폼이 먼저 확인한다 */
export const toRequest = (v: MedicalValues) => ({
  visited_on: v.visited_on,
  hospital_name: v.hospital_name.trim() || null,
  visit_type: v.visit_type as VisitType,
  summary: v.summary.trim(),
  items: v.items.map((item) => ({
    category: item.category,
    name: item.name.trim(),
    value: item.value?.trim() || null,
    unit: item.unit?.trim() || null,
    note: item.note?.trim() || null,
  })),
});

const options = (labels: Record<string, string>) =>
  Object.entries(labels).map(([value, label]) => (
    <option key={value} value={value}>
      {label}
    </option>
  ));

const MAX_ITEMS = 50;
const itemInputs = [
  { name: "value", label: "값" },
  { name: "unit", label: "단위" },
  { name: "note", label: "설명" },
] as const;

/**
 * 진료 기록 입력 칸. 진료 이력 수정과 챗봇의 문서 검토·직접 입력이 함께 쓴다.
 * draft를 주면 칸마다 문서에서 읽은 값인지 직접 입력한 값인지 보여준다 (FR-052, NFR-014).
 */
export function MedicalFields({
  values,
  onChange,
  draft,
  editing,
}: {
  values: MedicalValues;
  onChange: (values: MedicalValues) => void;
  draft?: MedicalDraft;
  /** 저장한 기록을 고칠 때. 문서 종류와 몸무게는 이 화면에서 바꾸지 않는다 */
  editing?: boolean;
}) {
  const formId = useId(); // 대화에 카드가 여러 개 있어도 칸 이름이 겹치지 않게 한다
  const read = draft && toValues(draft);

  const field = (name: Exclude<keyof MedicalValues, "items">, label: string, required: boolean, control: (id: string) => React.ReactNode) => {
    const id = `${formId}-${name}`;
    const fromDocument = read && read[name] !== "" && read[name] === values[name];
    const unsure = draft?.uncertain.includes(name);
    return (
      <div className="field">
        <div className="row between">
          <label htmlFor={id}>
            {label} {required ? "(필수)" : "(선택)"}
          </label>
          {read && values[name] !== "" && <span className="badge">{entryMethodLabel[fromDocument ? "extracted" : "manual"]}</span>}
        </div>
        {control(id)}
        {read && (read[name] === "" || unsure) && (
          <span className="help">
            {read[name] === "" ? "문서에서 읽지 못했어요." : "정확히 읽었는지 확실하지 않아요."} 문서를 보고 확인해 주세요.
          </span>
        )}
      </div>
    );
  };

  const set = (name: keyof MedicalValues) => (e: { target: { value: string } }) => onChange({ ...values, [name]: e.target.value });
  const setItem = (index: number, changes: Partial<MedicalItem>) =>
    onChange({ ...values, items: values.items.map((item, i) => (i === index ? { ...item, ...changes } : item)) });

  return (
    <>
      {field("visited_on", "진료일", true, (id) => (
        <input id={id} className="input" type="date" required max={kstDate()} value={values.visited_on} onChange={set("visited_on")} />
      ))}
      {field("hospital_name", "병원", false, (id) => (
        <input id={id} className="input" maxLength={100} placeholder="비워두면 미기록" value={values.hospital_name} onChange={set("hospital_name")} />
      ))}
      {field("visit_type", "구분", true, (id) => (
        <select id={id} className="input" required value={values.visit_type} onChange={set("visit_type")}>
          <option value="">골라 주세요</option>
          {options(visitTypeLabel)}
        </select>
      ))}
      {field("summary", "진료 내용", true, (id) => (
        // 띄어쓰기만 적은 내용은 서버가 받지 않는다
        <input id={id} className="input" required pattern=".*\S.*" maxLength={500} value={values.summary} onChange={set("summary")} />
      ))}
      {!editing && (
        <>
          {field("document_type", "문서 종류", true, (id) => (
            <select id={id} className="input" required value={values.document_type} onChange={set("document_type")}>
              <option value="">골라 주세요</option>
              {options(documentTypeLabel)}
            </select>
          ))}
          {field("weight_kg", "몸무게 (kg)", false, (id) => (
            <input id={id} className="input" {...weightInput} placeholder="비워두면 미기록" value={values.weight_kg} onChange={set("weight_kg")} />
          ))}
          {values.weight_kg && <p className="help">진료일의 몸무게로도 저장해요. 그날 기록한 몸무게가 있으면 이 값으로 바꿔요.</p>}
        </>
      )}

      <fieldset className="stack" style={{ gap: "var(--space-3)", border: 0, padding: 0, margin: 0, minWidth: 0 }}>
        <legend className="small" style={{ fontWeight: 700, marginBottom: "var(--space-2)" }}>
          검사·처방·접종·소견 (선택)
        </legend>
        {draft?.uncertain.includes("items") && <span className="help">정확히 읽었는지 확실하지 않은 항목이 있어요. 문서를 보고 확인해 주세요.</span>}
        {values.items.map((item, i) => (
          <div
            key={i}
            role="group"
            aria-label={`항목 ${i + 1}`}
            className="stack"
            style={{ gap: "var(--space-2)", paddingBottom: "var(--space-3)", borderBottom: "1px solid var(--color-border)" }}
          >
            <div className="row" style={{ flexWrap: "nowrap" }}>
              <select
                className="input"
                style={{ width: 96, flex: "none" }}
                aria-label="항목 구분"
                value={item.category}
                onChange={(e) => setItem(i, { category: e.target.value as MedicalItem["category"] })}
              >
                {options(itemLabel)}
              </select>
              <input
                className="input"
                aria-label="항목 이름"
                placeholder="이름 (필수)"
                required
                pattern=".*\S.*"
                value={item.name}
                onChange={(e) => setItem(i, { name: e.target.value })}
              />
              <button
                className="icon-btn"
                type="button"
                aria-label={`${item.name || `항목 ${i + 1}`} 빼기`}
                onClick={() => onChange({ ...values, items: values.items.filter((_, n) => n !== i) })}
              >
                <Icon name="x" size={16} />
              </button>
            </div>
            <div className="grid-3" style={{ gap: "var(--space-2)" }}>
              {itemInputs.map(({ name, label }) => (
                <input
                  key={name}
                  className="input"
                  aria-label={`항목 ${label}`}
                  placeholder={label}
                  value={item[name] ?? ""}
                  onChange={(e) => setItem(i, { [name]: e.target.value })}
                />
              ))}
            </div>
          </div>
        ))}
        <div>
          <button
            className="btn btn-outline btn-sm"
            type="button"
            disabled={values.items.length >= MAX_ITEMS}
            onClick={() => onChange({ ...values, items: [...values.items, { category: "test", name: "", value: null, unit: null, note: null }] })}
          >
            <Icon name="plus" size={16} /> 항목 추가
          </button>
        </div>
      </fieldset>
    </>
  );
}
