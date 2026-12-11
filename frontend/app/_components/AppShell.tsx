"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Icon } from "./Icon";
import { Mascot } from "./ui";
import { notifications } from "../_mock/data";

const mainNav = [
  { href: "/", label: "홈", icon: "home" },
  { href: "/chat", label: "AI 챗봇", icon: "chat" },
  { href: "/photos", label: "사진첩", icon: "image" },
  { href: "/diary", label: "다이어리", icon: "book" },
  { href: "/health", label: "건강관리", icon: "heart" },
  { href: "/calendar", label: "캘린더", icon: "calendar" },
  { href: "/stats", label: "통계", icon: "chart" },
];

const settingsNav = [
  { href: "/settings", label: "환경설정", icon: "settings" },
  { href: "/settings/pets", label: "반려동물 관리", icon: "paw", sub: true },
  { href: "/settings/family", label: "가족 관리", icon: "users", sub: true },
  { href: "/settings/notifications", label: "알림 설정", icon: "bell", sub: true },
  { href: "/settings/account", label: "회원 탈퇴·복구", icon: "shield", sub: true },
];

const unread = notifications.filter((n) => !n.read).length;

const tabNav = [
  { href: "/", label: "홈", icon: "home" },
  { href: "/photos", label: "사진첩", icon: "image" },
  { href: "/chat", label: "챗봇", icon: "chat", center: true },
  { href: "/calendar", label: "캘린더", icon: "calendar" },
];

function isActive(path: string, href: string) {
  if (href === "/" || href === "/settings") return path === href;
  return path === href || path.startsWith(href + "/");
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);

  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
  }, [theme]);

  const toggleTheme = () => {
    const isDark =
      theme === "dark" || (theme === null && window.matchMedia("(prefers-color-scheme: dark)").matches);
    setTheme(isDark ? "light" : "dark");
  };

  const sidebar = (
    <nav className="sidebar" aria-label="주요 메뉴">
      <Link href="/" className="brand">
        <Mascot size={34} />
        <span>크럼비</span>
      </Link>
      <ul className="nav-list">
        {mainNav.map((n) => (
          <li key={n.href}>
            <Link href={n.href} className={`nav-item${isActive(path, n.href) ? " is-active" : ""}`}>
              <Icon name={n.icon} />
              {n.label}
            </Link>
          </li>
        ))}
      </ul>
      <div className="nav-section-label">계정 및 관리</div>
      <ul className="nav-list">
        {settingsNav.map((n) => (
          <li key={n.href}>
            <Link
              href={n.href}
              className={`nav-item${n.sub ? " is-sub" : ""}${isActive(path, n.href) ? " is-active" : ""}`}
            >
              <Icon name={n.icon} size={n.sub ? 18 : 20} />
              {n.label}
              {n.href === "/settings/notifications" && unread > 0 && (
                <span className="badge badge-proposal num" style={{ marginLeft: "auto" }} aria-label={`읽지 않은 알림 ${unread}개`}>
                  {unread}
                </span>
              )}
            </Link>
          </li>
        ))}
      </ul>
      <div className="sidebar-foot">
        <button className="nav-item" onClick={toggleTheme} type="button">
          <Icon name="sparkle" />
          라이트/다크 전환
        </button>
        <Link href="/login" className="nav-item">
          <Icon name="logout" />
          로그아웃
        </Link>
      </div>
    </nav>
  );

  return (
    <div className="shell">
      <aside className="shell-side">{sidebar}</aside>

      <div className={`drawer${open ? " is-open" : ""}`} aria-hidden={!open}>
        <div className="drawer-scrim" onClick={() => setOpen(false)} />
        <div className="drawer-panel">
          <button className="icon-btn drawer-close" onClick={() => setOpen(false)} aria-label="메뉴 닫기" type="button">
            <Icon name="x" />
          </button>
          {sidebar}
        </div>
      </div>

      <div className="shell-main">
        <header className="mobile-top">
          <Link href="/" className="brand">
            <Mascot size={28} />
            <span>크럼비</span>
          </Link>
          <span className="mockup-badge">UI 목업</span>
        </header>
        <main className="content">{children}</main>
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
