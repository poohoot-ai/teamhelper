import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "TeamHelper",
  description: "TeamHelper 최종 프로젝트",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
