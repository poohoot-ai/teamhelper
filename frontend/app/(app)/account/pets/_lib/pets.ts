import { api } from "../../../../_lib/api";

export type AgeUnit = "year" | "month";

/** 반려동물 (API 명세서 6.4) */
export type Pet = {
  id: string;
  name: string;
  species: "dog" | "cat";
  age_value: number;
  age_unit: AgeUnit;
  age_reference_date: string;
  birth_date: string | null;
  adopted_on: string | null;
  display_age: string;
  profile_photo_url: string | null;
};

/** 등록·수정 폼에 입력한 값 (API-017 요청) */
export type PetInput = Pick<Pet, "name" | "species" | "age_value" | "age_unit" | "birth_date" | "adopted_on">;

const json = { "Content-Type": "application/json" };

/** 내 반려동물 (API-016). 계정당 한 마리라서 첫 항목만 쓴다 */
export const fetchPet = () => api<{ items: Pet[] }>("/pets").then(({ items }) => items[0] ?? null);

/** 반려동물 등록 (API-017). 다시 시도할 때는 같은 key를 보낸다 */
export const createPet = (input: PetInput, key: string) =>
  api<Pet>("/pets", { method: "POST", headers: { ...json, "Idempotency-Key": key }, body: JSON.stringify(input) });

/** 반려동물 수정 (API-018). 보낸 필드만 바뀐다 */
export const updatePet = (id: string, changes: Partial<PetInput>) =>
  api<Pet>(`/pets/${id}`, { method: "PATCH", headers: json, body: JSON.stringify(changes) });

/** 오늘 날짜 (한국 시각, YYYY-MM-DD) */
export const todayKst = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul" }).format(new Date());

/** 오늘까지 지난 개월 수. 같은 날짜가 없는 달은 말일에 한 달이 찬 것으로 본다 (1/31 → 2/28) */
function monthsSince(from: string) {
  const [y, m, d] = from.split("-").map(Number);
  const [ty, tm, td] = todayKst().split("-").map(Number);
  const lastDay = new Date(ty, tm, 0).getDate();
  return Math.max((ty - y) * 12 + (tm - m) - (td < Math.min(d, lastDay) ? 1 : 0), 0);
}

const inUnit = (months: number, unit: AgeUnit) => (unit === "year" ? Math.floor(months / 12) : months);

export const ageFromBirth = (birth: string, unit: AgeUnit) => inUnit(monthsSince(birth), unit);

/** 지금 나이. 등록한 뒤 지난 시간을 반영해 수정 폼에 채운다 */
export function currentAge(pet: Pet) {
  if (pet.birth_date) return ageFromBirth(pet.birth_date, pet.age_unit);
  return inUnit(pet.age_value * (pet.age_unit === "year" ? 12 : 1) + monthsSince(pet.age_reference_date), pet.age_unit);
}

/** 등록 전 확인 창에 보여줄 나이. 등록한 뒤에는 서버가 준 display_age를 쓴다 (FR-010) */
export function previewAge({ age_value, age_unit, birth_date }: PetInput) {
  const months = birth_date ? monthsSince(birth_date) : age_value * (age_unit === "year" ? 12 : 1);
  return `${birth_date ? "" : "약 "}${months < 12 ? `${months}개월` : `${Math.floor(months / 12)}살`}`;
}
