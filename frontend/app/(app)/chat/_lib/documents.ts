import { api } from "../../../_lib/api";
import type { MedicalDocument } from "../../health/_lib/health";

/** 가릴 곳이나 남길 부분. 이미지 크기에 대한 비율(0~1)로 적는다 */
export type Box = { x: number; y: number; w: number; h: number };

const MAX_SIDE = 2048; // 서버가 남기는 최대 크기와 같다

/** 고른 이미지를 화면에 그릴 수 있게 연다. 촬영 방향을 바로잡고 위치·기기 정보는 버린다 */
export async function openImage(file: File): Promise<HTMLCanvasElement> {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  try {
    const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    const context = canvas.getContext("2d")!;
    context.fillStyle = "white"; // 투명한 부분은 서버와 같이 흰색으로 채운다
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    return canvas;
  } finally {
    bitmap.close();
  }
}

/** 가린 곳을 칠하고 남길 부분만 새 이미지로 만든다. 가린 내용은 이미지에 남지 않는다 (NFR-007) */
export function renderMasked(source: HTMLCanvasElement, masks: Box[], crop: Box | null): Promise<Blob> {
  const { width, height } = source;
  // 경계의 글자가 비치지 않게 가림은 바깥쪽으로, 자르기는 안쪽으로 맞춘다
  const left = crop ? Math.ceil(crop.x * width) : 0;
  const top = crop ? Math.ceil(crop.y * height) : 0;
  const right = crop ? Math.floor((crop.x + crop.w) * width) : width;
  const bottom = crop ? Math.floor((crop.y + crop.h) * height) : height;
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, right - left);
  canvas.height = Math.max(1, bottom - top);
  const context = canvas.getContext("2d")!;
  context.drawImage(source, -left, -top);
  context.fillStyle = "black";
  for (const m of masks) {
    const x = Math.floor(m.x * width);
    const y = Math.floor(m.y * height);
    context.fillRect(x - left, y - top, Math.ceil((m.x + m.w) * width) - x, Math.ceil((m.y + m.h) * height) - y);
  }
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("이미지를 만들지 못했어요."))), "image/jpeg", 0.92),
  );
}

const FILE_NAME = "document.jpg"; // 원래 파일 이름에 개인정보가 있을 수 있어 보내지 않는다

/** 진료 문서 올리기 (API-052). 동의한 뒤에만 부른다 */
export function uploadDocument(petId: string, conversationId: string, image: Blob, key: string) {
  const body = new FormData();
  body.append("file", image, FILE_NAME);
  body.append("conversation_id", conversationId);
  body.append("consent", "true");
  return api<MedicalDocument>(`/pets/${petId}/medical-documents`, { method: "POST", headers: { "Idempotency-Key": key }, body });
}

/** 전송이 보류된 문서를 다시 가린 이미지로 바꿔 검사한다 (API-054) */
export function resendDocument(petId: string, documentId: string, image: Blob) {
  const body = new FormData();
  body.append("file", image, FILE_NAME);
  return api<MedicalDocument>(`/pets/${petId}/medical-documents/${documentId}/masking-confirmation`, { method: "POST", body });
}
