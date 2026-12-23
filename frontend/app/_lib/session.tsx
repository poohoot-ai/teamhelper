"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { EmptyState, Mascot } from "../_components/ui";
import { api, ApiError, goToLogin, type Me } from "./api";

type Session = {
  me: Me;
  /** 등록된 반려동물을 계정 정보에 반영한다. 새로고침 없이 기록 화면이 열린다 (FR-004) */
  setPetId: (id: string) => void;
  /** 로그아웃 (API-004). 실패하면 로그인된 채로 두고 logoutFailed를 켠다 */
  logout: () => Promise<void>;
  logoutFailed: boolean;
};

const Ctx = createContext<Session | null>(null);

/** 로그인한 계정을 확인한 뒤에만 회원 화면을 보여준다 (FR-002, NFR-004). 실제 접근 검사는 백엔드가 한다. */
export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [failed, setFailed] = useState(false);
  const [logoutFailed, setLogoutFailed] = useState(false);

  const load = useCallback(() => {
    setFailed(false);
    // 로그인이 필요하면 api()가 로그인 화면으로 보내므로 그동안 불러오는 중으로 둔다
    api<Me>("/me").then(setMe, (error) => setFailed(!(error instanceof ApiError && error.status === 401)));
  }, []);

  useEffect(load, [load]);

  const setPetId = useCallback((id: string) => setMe((prev) => prev && { ...prev, pet_id: id }), []);

  // 로그아웃한 뒤 뒤로 가기로 이전 화면이 그대로 되살아나지 않게 한다
  useEffect(() => {
    const onShow = (e: PageTransitionEvent) => e.persisted && window.location.reload();
    window.addEventListener("pageshow", onShow);
    return () => window.removeEventListener("pageshow", onShow);
  }, []);

  const logout = async () => {
    setLogoutFailed(false);
    try {
      await api("/auth/logout", { method: "POST" });
      goToLogin();
    } catch (error) {
      setLogoutFailed(!(error instanceof ApiError && error.status === 401));
    }
  };

  if (me) return <Ctx.Provider value={{ me, setPetId, logout, logoutFailed }}>{children}</Ctx.Provider>;

  return (
    <main style={{ display: "grid", placeItems: "center", minHeight: "100dvh", padding: "var(--space-4)" }}>
      {failed ? (
        <EmptyState
          title="크럼비에 연결하지 못했어요"
          desc="잠시 뒤 다시 시도해 주세요."
          action={
            <button className="btn btn-primary" type="button" onClick={load}>
              다시 시도
            </button>
          }
        />
      ) : (
        <div className="stack muted" role="status" style={{ justifyItems: "center" }}>
          <Mascot size={56} />
          불러오는 중이에요
        </div>
      )}
    </main>
  );
}

export function useSession() {
  const session = useContext(Ctx);
  if (!session) throw new Error("SessionProvider 안에서만 쓸 수 있어요.");
  return session;
}
