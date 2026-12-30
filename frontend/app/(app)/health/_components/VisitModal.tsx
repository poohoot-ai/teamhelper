"use client";

import { useState } from "react";
import type { MedicalVisit, VisitUpdate } from "../_lib/health";
import { SaveModal } from "./EditModal";
import { MedicalFields, toRequest, toValues } from "./MedicalFields";

/** 진료 이력 수정 (FR-052) */
export function VisitModal({ visit, onSave, onClose }: { visit: MedicalVisit; onSave: (changes: VisitUpdate) => Promise<void>; onClose: () => void }) {
  const [values, setValues] = useState(() => toValues(visit));
  return (
    <SaveModal title="진료 이력 수정" wide onSave={() => onSave(toRequest(values))} onClose={onClose}>
      <MedicalFields editing values={values} onChange={setValues} />
      {visit.activity && <p className="help">진료일을 바꿔도 연결된 병원 활동의 날짜는 그대로예요. 활동 날짜는 캘린더에서 바꿔 주세요.</p>}
    </SaveModal>
  );
}
