import type { NextConfig } from "next";

/**
 * FastAPI 주소. 빌드할 때 정해지므로 배포 주소가 다르면 빌드 전에 BACKEND_URL을 지정한다.
 * 기본값은 개발 서버에서 내 PC의 8000번 포트, 운영 빌드에서 docker compose의 backend 서비스다.
 */
const backendUrl =
  process.env.BACKEND_URL ?? (process.env.NODE_ENV === "production" ? "http://backend:8000" : "http://localhost:8000");

const nextConfig: NextConfig = {
  // Docker 이미지 경량화를 위한 standalone 빌드
  output: "standalone",
  // 사진 10장(장당 최대 10MB)을 한 번에 올릴 수 있게 한다. 기본값 10MB를 넘으면 요청이 잘린다 (FR-035)
  experimental: { proxyClientMaxBodySize: "110mb" },
  // 로그인 쿠키를 같은 주소에서 주고받도록 화면 서버를 거쳐 백엔드를 부른다 (API 설계서 5.2)
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${backendUrl}/api/v1/:path*` }];
  },
};

export default nextConfig;
