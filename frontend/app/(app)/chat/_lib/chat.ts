import { api, ApiError } from "../../../_lib/api";

/** 기록 참조 (API 명세서 6.1) */
export type Ref = {
  type:
    | "activity"
    | "feed_post"
    | "photo"
    | "weight"
    | "health_note"
    | "medical_visit"
    | "medical_document"
    | "schedule"
    | "occurrence"
    | "album";
  id: string;
  date: string | null;
};

/** 결과 카드 (6.8~6.10) */
export type Card = {
  kind: "saved" | "question" | "follow_up" | "photo_review" | "draft" | "warning" | "answer" | "search_results" | "notice";
  title: string;
  body: string | null;
  target: Ref | null;
  target_deleted: boolean;
  details: { label: string; value: string; badge: string | null }[];
  post_ids: string[];
  photo_upload_id: string | null;
  actions: { id: string; label: string }[];
};

/** 메시지 (6.12) */
export type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  input_source: "text" | "voice" | null;
  photo_upload_id: string | null;
  photo_ids: string[];
  cards: Card[];
  sources: { title: string; source_org: string; source_url: string; source_updated_on: string }[];
  created_at: string;
};

/** 챗봇 응답 (6.13) */
type ChatReply = {
  user_message: Message;
  assistant_message: Message;
  conversation_state: "idle" | "awaiting_clarification";
};

export const MAX_LENGTH = 2000;

const json = { "Content-Type": "application/json" };

const opening = new Map<string, Promise<string>>();

/**
 * 이 탭의 대화 ID. 없으면 새 대화를 시작한다 (API-020). 서버는 이때 첫인사를 첫 메시지로 남긴다.
 * 화면이 다시 그려지며 거의 동시에 불러도 대화를 하나만 만든다.
 */
export function openConversation(storageKey: string): Promise<string> {
  const saved = sessionStorage.getItem(storageKey);
  if (saved) return Promise.resolve(saved);
  let request = opening.get(storageKey);
  if (!request) {
    request = api<{ id: string }>("/conversations", { method: "POST" })
      .then(({ id }) => {
        sessionStorage.setItem(storageKey, id);
        return id;
      })
      .finally(() => opening.delete(storageKey));
    opening.set(storageKey, request);
  }
  return request;
}

/** 최근 메시지 100개를 오래된 순으로 (API-024). 서버는 최신순으로 준다 */
export const fetchMessages = (conversationId: string) =>
  api<{ items: Message[] }>(`/conversations/${conversationId}/messages?limit=100`).then(({ items }) => items.reverse());

/** 다시 불러온 메시지는 새 값으로 바꾸고, 같은 메시지가 두 번 나오지 않게 시간순으로 합친다 */
export const mergeMessages = (messages: Message[], incoming: Message[]) =>
  [...new Map([...messages, ...incoming].map((m) => [m.id, m])).values()].sort(
    (a, b) => Date.parse(a.created_at) - Date.parse(b.created_at),
  );

/** 글과 사진 보내기 (API-025). 다시 시도할 때는 같은 key를 보내 두 번 저장되지 않게 한다 (NFR-013) */
export const sendMessage = (conversationId: string, content: string, photoUploadId: string | null, key: string) =>
  api<ChatReply>(`/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: { ...json, "Idempotency-Key": key },
    body: JSON.stringify({ content: content || null, input_source: "text", photo_upload_id: photoUploadId }),
  });

/** 활동이 연결된 피드 게시물 ID (API-083). 카드에는 활동 ID만 있어 활동일의 게시물에서 찾는다 */
export async function findPostId(petId: string, activity: Ref) {
  const range = activity.date ? `&date_from=${activity.date}&date_to=${activity.date}` : "";
  const { items } = await api<{ items: { id: string; activity: Ref | null }[] }>(`/pets/${petId}/feed?limit=100${range}`);
  return items.find((post) => post.activity?.id === activity.id)?.id ?? null;
}

/** 서버가 저장하지 않았다고 확실히 답한 오류. 이때만 글을 고쳐 새로 보내도 중복되지 않는다 */
export const isRejected = (error: unknown) =>
  error instanceof ApiError && !["internal_error", "request_in_progress"].includes(error.code);
