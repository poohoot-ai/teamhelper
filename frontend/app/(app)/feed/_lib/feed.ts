import { api, ApiError } from "../../../_lib/api";
import type { Activity } from "../../calendar/_lib/calendar";

/** 사진 (API 명세서 6.16) */
export type Photo = {
  id: string;
  post_id: string | null;
  position: number | null;
  image_url: string;
  thumbnail_url: string;
  width: number;
  height: number;
  comment: string | null;
  taken_on: string | null;
  taken_source: "user" | "exif" | null;
  posted_at: string;
  review_status: "pending" | "passed" | "needs_check" | "failed";
  review_reason: string | null;
};

/** 피드 게시물 (6.17) */
export type FeedPost = {
  id: string;
  content: string | null;
  photos: Photo[];
  tags: string[];
  activity_date: string;
  activity_date_source: "user" | "posting_default";
  posted_at: string;
  activity: { type: "activity"; id: string; date: string | null } | null;
};

/** 게시물 수정 (API-086 요청). 보낸 필드만 바뀐다 */
export type FeedPostUpdate = {
  content?: string | null;
  tags?: string[];
  activity_date?: string;
  update_linked_activity?: boolean;
};

/** 월별 개수 (6.29). 기록이 있는 달만 최신순으로 온다 */
export type FeedMonth = { month: string; post_count: number; photo_count: number };

type FeedPage = { items: FeedPost[]; next_cursor: string | null };

const PAGE_SIZE = 12; // 4열·3열 그리드에서 모두 줄이 맞는 수

/** month(YYYY-MM)가 비어 있으면 전체 기간 */
function pageQuery(month: string, cursor: string | null) {
  const query = new URLSearchParams({ limit: String(PAGE_SIZE) });
  if (month) {
    const [y, m] = month.split("-").map(Number);
    query.set("date_from", `${month}-01`);
    query.set("date_to", `${month}-${new Date(y, m, 0).getDate()}`);
  }
  if (cursor) query.set("cursor", cursor);
  return query;
}

/** 통합 피드 (API-083) */
export const fetchFeed = (petId: string, month: string, cursor: string | null) =>
  api<FeedPage>(`/pets/${petId}/feed?${pageQuery(month, cursor)}`);

/** 활동 목록 (API-028). 활동일 최신순 */
export const fetchActivities = (petId: string, month: string, cursor: string | null) =>
  api<{ items: Activity[]; next_cursor: string | null }>(`/pets/${petId}/activities?${pageQuery(month, cursor)}`);

/** 피드 월별 개수 (API-084) */
export const fetchMonths = (petId: string) => api<{ items: FeedMonth[]; next_cursor: null }>(`/pets/${petId}/feed/months`);

/** 게시물 1개 (API-085) */
export const fetchPost = (petId: string, postId: string) =>
  api<FeedPost>(`/pets/${petId}/feed-posts/${encodeURIComponent(postId)}`);

/** 게시물 수정 (API-086) */
export const updatePost = (petId: string, postId: string, changes: FeedPostUpdate) =>
  api<FeedPost>(`/pets/${petId}/feed-posts/${postId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });

/** 게시물 삭제 (API-087). 연결된 활동이 있으면 활동도 지울지 함께 보낸다 */
export const deletePost = (petId: string, postId: string, deleteActivity: boolean | null) =>
  api<void>(`/pets/${petId}/feed-posts/${postId}${deleteActivity === null ? "" : `?delete_activity=${deleteActivity}`}`, {
    method: "DELETE",
  });

/** 게시물에 활동 연결 (API-038). 활동 횟수와 게시물의 활동일은 바뀌지 않는다 */
export const linkActivity = (petId: string, postId: string, activityId: string) =>
  api<FeedPost>(`/pets/${petId}/feed-posts/${postId}/activity`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ activity_id: activityId }),
  });

/** 활동 연결 해제 (API-039). 게시물과 활동은 모두 남는다 */
export const unlinkActivity = (petId: string, postId: string) =>
  api<void>(`/pets/${petId}/feed-posts/${postId}/activity`, { method: "DELETE" });

/** 사진 촬영일 수정 (API-036). null이면 지운다. 활동일은 바뀌지 않는다 */
export const updateTakenOn = (petId: string, photoId: string, takenOn: string | null) =>
  api<Photo>(`/pets/${petId}/photos/${photoId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ taken_on: takenOn }),
  });

/** 사진 1장 삭제 (API-037). 마지막 사진이고 글도 없으면 서버가 게시물을 함께 지운다 */
export const deletePhoto = (petId: string, photoId: string) =>
  api<void>(`/pets/${petId}/photos/${photoId}`, { method: "DELETE" });

/** 같은 게시물은 새 값으로 바꾸고 서버와 같은 순서(활동일 최신순, 같으면 나중에 저장한 것 먼저)로 둔다 */
export function mergePosts(posts: FeedPost[], incoming: FeedPost[]) {
  const byId = new Map([...posts, ...incoming].map((p) => [p.id, p]));
  const key = (p: FeedPost) => p.activity_date + p.id;
  return [...byId.values()].sort((a, b) => (key(a) < key(b) ? 1 : -1));
}

/** 한국 시각 날짜 (YYYY-MM-DD). 값을 주지 않으면 오늘 */
export const kstDate = (at?: string) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul" }).format(at ? new Date(at) : new Date());

export const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404;

export const errorText = (error: unknown) =>
  error instanceof ApiError ? error.message : "크럼비에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.";
