import type { Provider } from "../_mock/data";

/** 내 계정 (API-007) */
export type Me = {
  id: string;
  provider: Provider;
  provider_email: string | null;
  pet_id: string | null;
  created_at: string;
};

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    /** 어떤 값이 문제인지. 고를 수 있는 후보의 ID가 담겨 오기도 한다 (API 설계서 2.8) */
    readonly details: { field: string; reason: string }[] = [],
  ) {
    super(message);
  }
}

const SAFE_METHODS = ["GET", "HEAD"];

function send(path: string, init: RequestInit) {
  const headers = new Headers(init.headers);
  if (!SAFE_METHODS.includes(init.method ?? "GET")) {
    const csrf = document.cookie.match(/(?:^|; )csrf_token=([^;]*)/)?.[1];
    if (csrf) headers.set("X-CSRF-Token", decodeURIComponent(csrf));
  }
  return fetch(`/api/v1${path}`, { ...init, headers, cache: "no-store" });
}

async function toError(res: Response) {
  const body = (await res.json().catch(() => null)) as { error?: { code: string; message: string; details?: ApiError["details"] } } | null;
  return new ApiError(
    res.status,
    body?.error?.code ?? "internal_error",
    body?.error?.message ?? "문제가 생겼어요. 잠시 뒤 다시 시도해 주세요.",
    body?.error?.details,
  );
}

/**
 * 로그인 연장 (API-003). 이미 바꾼 토큰을 다시 보내면 서버가 세션을 끊으므로
 * 여러 요청과 탭이 동시에 연장하지 않게 한 번에 하나씩 보낸다.
 */
function refresh() {
  return navigator.locks.request("crumbie-auth-refresh", async () => {
    const res = await send("/auth/refresh", { method: "POST" });
    if (!res.ok) throw await toError(res);
  });
}

/**
 * 백엔드 호출. 로그인이 만료됐으면 한 번 연장하고 다시 보낸다.
 * 로그인하지 않았거나 연장하지 못하면 로그인 화면으로 보낸다 (FR-002, API 설계서 5.2).
 */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  try {
    let res = await send(path, init);
    if (!res.ok) {
      const error = await toError(res);
      if (error.code !== "token_expired") throw error;
      await refresh();
      res = await send(path, init);
      if (!res.ok) throw await toError(res);
    }
    return (res.status === 204 ? undefined : await res.json()) as T;
  } catch (error) {
    if (error instanceof ApiError && ["unauthorized", "token_expired"].includes(error.code)) goToLogin();
    throw error;
  }
}

/** 화면에 남은 개인 기록까지 비우도록 페이지를 새로 연다 */
export function goToLogin() {
  window.location.replace("/login");
}
