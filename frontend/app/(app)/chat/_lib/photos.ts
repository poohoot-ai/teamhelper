import { api } from "../../../_lib/api";
import type { FeedPost, Photo } from "../../feed/_lib/feed";
import type { Ref } from "./chat";

export type ActivityType = "walk" | "vet" | "grooming" | "other";

/** AI가 제안한 사진 그룹 (API 명세서 6.18) */
export type PhotoGroup = {
  photo_ids: string[];
  label: string;
  content: string | null;
  activity_type: ActivityType | null;
  activity_key: string | null;
  activity_date: string;
  uncertain: boolean;
};

/** 보호자가 확인한 그룹 (6.19) */
export type PhotoGroupInput = Omit<PhotoGroup, "label" | "uncertain">;

/** 사진 업로드 (6.20) */
export type PhotoUpload = {
  id: string;
  status: "reviewing" | "awaiting_confirmation" | "completed" | "cancelled";
  photos: Photo[];
  reviewed_count: number;
  groups: PhotoGroup[];
  feed_posts: Ref[];
  expires_at: string;
};

export const MAX_PHOTOS = 10;
export const REVIEW_UNIT = 2; // 서버가 한 번에 확인하는 장수
export const PHOTO_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_BYTES = 10 * 1024 * 1024;

export const photoThumbnail = (petId: string, photoId: string) => `/api/v1/pets/${petId}/photos/${photoId}/image?size=thumbnail`;

/** 고른 사진을 더한다. 하나라도 보낼 수 없으면 아무것도 더하지 않고 이유를 준다 (FR-035) */
export function addPhotos(current: File[], picked: File[]): { files: File[]; error: string | null } {
  const total = current.length + picked.length;
  const reject = (reason: string) => ({ files: current, error: `${reason} 아직 아무 사진도 올리지 않았어요.` });
  if (total > MAX_PHOTOS) return reject(`사진이 모두 ${total}장이에요. 한 번에 ${MAX_PHOTOS}장까지 올릴 수 있으니 나눠서 보내주세요.`);
  const wrongType = picked.find((f) => !PHOTO_TYPES.includes(f.type));
  if (wrongType) return reject(`${wrongType.name}은(는) 올릴 수 없는 형식이에요. JPG, PNG, WebP 사진을 골라주세요.`);
  const tooLarge = picked.find((f) => f.size > MAX_BYTES);
  if (tooLarge) return reject(`${tooLarge.name}이(가) 10MB를 넘어요. 더 작은 사진을 골라주세요.`);
  return { files: [...current, ...picked], error: null };
}

/** 사진 올리기 (API-032). 글과 함께 보내기(API-025)까지 해야 저장으로 넘어간다 */
export function uploadPhotos(petId: string, files: File[], key: string) {
  const body = new FormData();
  files.forEach((file) => body.append("files", file));
  return api<PhotoUpload>(`/pets/${petId}/photo-uploads`, { method: "POST", headers: { "Idempotency-Key": key }, body });
}

/** 확인 상태 조회 (API-092) */
export const fetchUpload = (petId: string, uploadId: string) => api<PhotoUpload>(`/pets/${petId}/photo-uploads/${uploadId}`);

/** 그룹 확인 (API-093). 다시 보낼 때 그룹이 그대로면 같은 key를 쓴다 */
export const confirmGroups = (petId: string, uploadId: string, groups: PhotoGroupInput[], key: string) =>
  api<{ items: FeedPost[] }>(`/pets/${petId}/photo-uploads/${uploadId}/confirmation`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Idempotency-Key": key },
    body: JSON.stringify({ groups }),
  });

/** 저장하지 않고 올린 사진도 지운다 (API-094) */
export const cancelUpload = (petId: string, uploadId: string) =>
  api<void>(`/pets/${petId}/photo-uploads/${uploadId}`, { method: "DELETE" });
