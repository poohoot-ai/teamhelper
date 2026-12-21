import { AppShell } from "../_components/AppShell";

// 로그인 확인 전에는 화면을 그리지 않아 정적 페이지로 빌드되면 ?post=, ?date= 같은 주소 값이 사라진다
export const dynamic = "force-dynamic";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}
