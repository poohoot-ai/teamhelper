import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Docker 이미지 경량화를 위한 standalone 빌드
  output: "standalone",
};

export default nextConfig;
