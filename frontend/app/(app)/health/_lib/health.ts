import { api } from "../../../_lib/api";
import type { Ref } from "../../chat/_lib/chat";

export type VisitType = "consultation" | "test" | "prescription" | "vaccination";
export type DocumentType = "diagnosis" | "test_result" | "prescription" | "other";
export type NoteType = "symptom" | "medication" | "other";
type Status = "none" | "exists" | null;

/** 건강 프로필 (API 명세서 6.21). null은 미기록이고 none은 확인한 뒤 없음이다 (FR-049) */
export type HealthProfile = {
  is_neutered: boolean | null;
  allergy_status: Status;
  allergy_note: string | null;
  condition_status: Status;
  condition_note: string | null;
};

/** 몸무게 (6.22). 하루 1건이다 */
export type Weight = {
  id: string;
  measured_on: string;
  weight_kg: number;
  source: "chat" | "document";
  medical_visit_id: string | null;
};

/** 건강 메모 (6.23) */
export type HealthNote = {
  id: string;
  noted_on: string;
  note_type: NoteType;
  content: string;
  medical_visit_id: string | null;
};

/** 진료 세부 항목 (6.24) */
export type MedicalItem = {
  category: "test" | "prescription" | "vaccination" | "finding";
  name: string;
  value: string | null;
  unit: string | null;
  note: string | null;
};

/** 진료 기록 (6.25) */
export type MedicalVisit = {
  id: string;
  activity: Ref | null;
  visited_on: string;
  hospital_name: string | null;
  visit_type: VisitType;
  summary: string;
  items: MedicalItem[];
  document_type: DocumentType;
  entry_method: "extracted" | "manual";
  approved_at: string;
};

/** 진료 문서 초안 (6.26). 읽지 못한 값은 null이고 확실하지 않은 필드 이름은 uncertain에 온다 */
export type MedicalDraft = {
  visited_on: string | null;
  hospital_name: string | null;
  visit_type: VisitType | null;
  summary: string | null;
  items: MedicalItem[];
  document_type: DocumentType | null;
  weight_kg: number | null;
  uncertain: string[];
};

/** 진료 문서 처리 (6.27) */
export type MedicalDocument = {
  id: string;
  status: "uploaded" | "processing" | "needs_confirmation" | "review" | "completed" | "cancelled" | "failed" | "expired";
  masked_count: number;
  unresolved_labels: string[];
  draft: MedicalDraft | null;
  duplicate_visits: Ref[];
  same_visit_activities: Ref[];
  medical_visit_id: string | null;
  error_code: string | null;
  expires_at: string;
};

/** 진료 문서 승인 요청 (API-055) */
export type MedicalApproval = Omit<MedicalDraft, "visited_on" | "visit_type" | "summary" | "document_type" | "uncertain"> &
  Pick<MedicalVisit, "visited_on" | "visit_type" | "summary" | "document_type"> & {
    acknowledge_duplicate: boolean;
    visit_choice: "same_visit" | "new_visit" | null;
    activity_id: string | null;
  };

export type VisitUpdate = Pick<MedicalVisit, "visited_on" | "hospital_name" | "visit_type" | "summary" | "items">;

export const visitTypeLabel: Record<VisitType, string> = { consultation: "진료", test: "검사", prescription: "처방", vaccination: "접종" };
export const documentTypeLabel: Record<DocumentType, string> = {
  diagnosis: "진단서",
  test_result: "검사결과지",
  prescription: "처방전",
  other: "기타",
};
export const noteTypeLabel: Record<NoteType, string> = { symptom: "증상", medication: "투약", other: "기타" };
export const itemLabel: Record<MedicalItem["category"], string> = { test: "검사", prescription: "처방", vaccination: "접종", finding: "소견" };
export const entryMethodLabel: Record<MedicalVisit["entry_method"], string> = { extracted: "문서에서 읽음", manual: "직접 입력" };

/**
 * 건강 프로필 조회·저장(API-041, 042)과 몸무게·건강 메모·진료 기록의 수정·삭제(API-044, 045, 047, 048, 050, 051)가
 * 아직 백엔드에 없다. 그동안 화면에서 숨기고, dev에 들어오면 이 값과 쓰는 곳의 조건을 지운다.
 */
export const EDIT_API_READY: boolean = false;

type Page<T> = { items: T[]; next_cursor: string | null };

const json = { "Content-Type": "application/json" };
const send = <T>(method: "PUT" | "PATCH", path: string, body: object) =>
  api<T>(path, { method, headers: json, body: JSON.stringify(body) });
const remove = (path: string) => api<void>(path, { method: "DELETE" });

export const fetchProfile = (petId: string) => api<HealthProfile>(`/pets/${petId}/health-profile`);
/** 건강 프로필 전체를 저장한다 (API-042) */
export const saveProfile = (petId: string, profile: HealthProfile) => send<HealthProfile>("PUT", `/pets/${petId}/health-profile`, profile);

/** 몸무게 (API-043). 측정일 순으로 한 번에 온다 */
export const fetchWeights = (petId: string) => api<Page<Weight>>(`/pets/${petId}/weights`).then(({ items }) => items);
export const updateWeight = (petId: string, id: string, changes: Pick<Weight, "measured_on" | "weight_kg">) =>
  send<Weight>("PATCH", `/pets/${petId}/weights/${id}`, changes);
export const deleteWeight = (petId: string, id: string) => remove(`/pets/${petId}/weights/${id}`);

/** 건강 메모 (API-046). 최신순 20개씩 */
export const fetchNotes = (petId: string, cursor: string | null) =>
  api<Page<HealthNote>>(`/pets/${petId}/health-notes${cursor ? `?${new URLSearchParams({ cursor })}` : ""}`);
/** 진료 기록과 연결해도 병원 방문 횟수는 늘지 않는다 (API-047, FR-053) */
export const updateNote = (petId: string, id: string, changes: Omit<HealthNote, "id">) =>
  send<HealthNote>("PATCH", `/pets/${petId}/health-notes/${id}`, changes);
export const deleteNote = (petId: string, id: string) => remove(`/pets/${petId}/health-notes/${id}`);

/** 진료 기록 전체 (API-049). 몸무게와 메모에 연결된 진료를 찾으므로 끝까지 받는다 */
export async function fetchVisits(petId: string) {
  const visits: MedicalVisit[] = [];
  let cursor: string | null = null;
  do {
    const query: string = new URLSearchParams({ limit: "100", ...(cursor && { cursor }) }).toString();
    const page: Page<MedicalVisit> = await api(`/pets/${petId}/medical-visits?${query}`);
    visits.push(...page.items);
    cursor = page.next_cursor;
  } while (cursor);
  return visits;
}
/** 진료일을 바꿔도 연결된 병원 활동의 날짜는 그대로다 (API-050) */
export const updateVisit = (petId: string, id: string, changes: VisitUpdate) =>
  send<MedicalVisit>("PATCH", `/pets/${petId}/medical-visits/${id}`, changes);
/** 연결된 병원 활동은 캘린더와 통계에 남긴다. 함께 지우려면 캘린더에서 지운다 (API-051) */
export const deleteVisit = (petId: string, visit: MedicalVisit) =>
  remove(`/pets/${petId}/medical-visits/${visit.id}${visit.activity ? "?delete_activity=false" : ""}`);

/** 진료 문서 처리 조회 (API-053) */
export const fetchDocument = (petId: string, id: string) => api<MedicalDocument>(`/pets/${petId}/medical-documents/${id}`);
/** 취소. 올린 이미지와 초안을 지운다 (API-056) */
export const cancelDocument = (petId: string, id: string) => remove(`/pets/${petId}/medical-documents/${id}`);
/** 초안 승인 (API-055). 같은 내용을 다시 보낼 때는 같은 key를 쓴다 */
export const approveDocument = (petId: string, id: string, body: MedicalApproval, key: string) =>
  postVisit(`/pets/${petId}/medical-documents/${id}/approval`, body, key);
/** 직접 입력 (API-095). 외부 AI를 부르지 않는다. 처리 중이던 문서가 있으면 함께 지운다 */
export const createVisit = (petId: string, body: MedicalApproval & { document_id: string | null }, key: string) =>
  postVisit(`/pets/${petId}/medical-visits`, body, key);

const postVisit = (path: string, body: MedicalApproval, key: string) =>
  api<MedicalVisit>(path, { method: "POST", headers: { ...json, "Idempotency-Key": key }, body: JSON.stringify(body) });

/** 그날 활동을 알아볼 수 있는 글. 활동 ID로 찾는다. 후보에는 ID와 날짜만 있어 게시물과 진료 기록에서 찾는다 (FR-054) */
export async function describeActivities(petId: string, date: string) {
  const [feed, visits] = await Promise.all([
    api<Page<{ content: string | null; activity: Ref | null }>>(`/pets/${petId}/feed?limit=100&date_from=${date}&date_to=${date}`),
    fetchVisits(petId),
  ]);
  const text: Record<string, string> = {};
  for (const v of visits) if (v.activity) text[v.activity.id] = [v.hospital_name, v.summary].filter(Boolean).join(" · ");
  for (const p of feed.items) if (p.activity && p.content) text[p.activity.id] = p.content;
  return text;
}
