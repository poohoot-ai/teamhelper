"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { SessionProvider, useSession } from "../_lib/session";
import { Icon } from "./Icon";
import { useMockState } from "./MockState";
import { EmptyState, Mascot } from "./ui";

/** 사이드바 메뉴 (기획서 3.3, FR-078). 앨범 만들기는 통합 피드 안에서 시작한다. 알림·내 계정은 상단 우측 아이콘에서만 들어가고, 반려동물 관리는 내 계정 안에 있다. */
const mainNav = [
  { href: "/", label: "홈", icon: "home" },
  { href: "/chat", label: "AI 챗봇", icon: "chat" },
  { href: "/feed", label: "통합 피드", icon: "image" },
  { href: "/health", label: "건강관리", icon: "heart" },
  { href: "/calendar", label: "캘린더", icon: "calendar" },
  { href: "/stats", label: "통계", icon: "chart" },
];

const tabNav = [
  { href: "/", label: "홈", icon: "home" },
  { href: "/feed", label: "피드", icon: "image" },
  { href: "/chat", label: "챗봇", icon: "chat", center: true },
  { href: "/calendar", label: "캘린더", icon: "calendar" },
];

/** 받은 알림은 아직 예시 데이터라 숨긴다. 알림 API를 연결할 때 켠다 (#83, FR-071, FR-077) */
export const NOTIFICATIONS_ENABLED = false;

/** 반려동물이 없어도 열 수 있는 화면 */
const petFreePaths = ["/notifications", "/account"];

function isActive(path: string, href: string) {
  if (href === "/") return path === href;
  return path === href || path.startsWith(href + "/");
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <Shell>{children}</Shell>
    </SessionProvider>
  );
}

function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const { me, logout, logoutFailed } = useSession();
  const { notifications } = useMockState();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  const [peek, setPeek] = useState(false);

  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
  }, [theme]);

  const toggleTheme = () => {
    const isDark =
      theme === "dark" || (theme === null && window.matchMedia("(prefers-color-scheme: dark)").matches);
    setTheme(isDark ? "light" : "dark");
  };

  const unread = notifications.filter((n) => !n.read).length;
  const needsPet = !petFreePaths.some((p) => isActive(path, p));

  const renderSidebar = () => (
    <nav className="sidebar" aria-label="주요 메뉴">
      <Link href="/" className="brand">
        <Mascot size={34} />
        <span className="nav-label">크럼비</span>
      </Link>
      <ul className="nav-list">
        {mainNav.map((n) => (
          <li key={n.href}>
            <Link
              href={n.href}
              className={`nav-item${isActive(path, n.href) ? " is-active" : ""}`}
              aria-current={isActive(path, n.href) ? "page" : undefined}
            >
              <Icon name={n.icon} />
              <span className="nav-label">{n.label}</span>
            </Link>
          </li>
        ))}
      </ul>
      <div className="sidebar-foot">
        <button className="nav-item" onClick={toggleTheme} type="button">
          <Icon name="sparkle" />
          <span className="nav-label">라이트/다크 전환</span>
        </button>
        <button className="nav-item" onClick={logout} type="button">
          <Icon name="logout" />
          <span className="nav-label">로그아웃</span>
        </button>
      </div>
    </nav>
  );

  return (
    <div className="shell is-rail">
      {/* 데스크톱 사이드바는 아이콘만 보이고, 마우스를 올리거나 키보드로 들어오면 메뉴명을 펼쳐 보여준다.
          터치는 펼치지 않고 바로 이동한다. 펼친 채로 남아 콘텐츠를 가리지 않게 하기 위해서다 (FR-078, NFR-028) */}
      <aside
        className={`shell-side${peek ? " is-peek" : ""}`}
        onPointerEnter={(e) => e.pointerType !== "touch" && setPeek(true)}
        onPointerLeave={(e) => setPeek(e.currentTarget.querySelector(":focus-visible") !== null)}
        onFocus={(e) => e.target.matches(":focus-visible") && setPeek(true)}
        onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setPeek(false)}
      >
        {renderSidebar()}
      </aside>

      <div className={`drawer${open ? " is-open" : ""}`} inert={!open}>
        <div className="drawer-scrim" onClick={() => setOpen(false)} />
        <div className="drawer-panel">
          <button className="icon-btn drawer-close" onClick={() => setOpen(false)} aria-label="메뉴 닫기" type="button">
            <Icon name="x" />
          </button>
          {renderSidebar()}
        </div>
      </div>

      <div className="shell-main">
        <header className="topbar">
          <Link href="/" className="brand">
            <Mascot size={28} />
            <span>크럼비</span>
          </Link>
          {/* 첫 번째 알림, 두 번째 프로필 (FR-077, FR-003) */}
          <div className="topbar-actions">
            {NOTIFICATIONS_ENABLED && (
              <Link
                href="/notifications"
                className="icon-btn"
                aria-label={unread ? `받은 알림, 읽지 않은 알림 ${unread}개` : "받은 알림"}
                title="받은 알림"
              >
                <Icon name="bell" size={22} />
                {unread > 0 && (
                  <span className="topbar-count num" aria-hidden="true">
                    {unread}
                  </span>
                )}
              </Link>
            )}
            <Link href="/account" className="icon-btn" aria-label="내 계정" title="내 계정">
              <span className="profile-avatar">
                <Icon name="user" size={20} />
              </span>
            </Link>
          </div>
        </header>
        <main className="content">
          {logoutFailed && (
            <div className="notice is-warm" role="alert" style={{ marginBottom: "var(--space-4)" }}>
              <Icon name="info" />
              <span>로그아웃하지 못했어요. 아직 로그인된 상태예요. 잠시 뒤 다시 시도해 주세요.</span>
            </div>
          )}
          {!needsPet || me.pet_id ? (
            children
          ) : (
            <EmptyState
              title="먼저 반려동물을 등록해 주세요"
              desc="이름·종류·나이만 알려주시면 바로 기록을 시작할 수 있어요."
              action={
                <Link href="/account/pets" className="btn btn-primary">
                  반려동물 등록하기
                </Link>
              }
            />
          )}
        </main>
      </div>

      <nav className="tabbar" aria-label="하단 메뉴">
        {tabNav.map((t) => (
          <Link
            key={t.href}
            href={t.href}
            className={`tab${t.center ? " is-center" : ""}${isActive(path, t.href) ? " is-active" : ""}`}
          >
            <span className="tab-icon">
              <Icon name={t.icon} size={t.center ? 24 : 22} />
            </span>
            <span>{t.label}</span>
          </Link>
        ))}
        <button className="tab" onClick={() => setOpen(true)} type="button">
          <span className="tab-icon">
            <Icon name="menu" size={22} />
          </span>
          <span>전체 메뉴</span>
        </button>
      </nav>
    </div>
  );
}
