"use client";

import { useState } from "react";
import { api } from "../../../_lib/api";
import styles from "../feed.module.css";

/**
 * 로그인한 본인만 볼 수 있는 사진. 쿠키를 보내야 해서 next/image 대신 img를 쓴다.
 * 로그인이 만료돼 실패했을 수 있어, 한 번은 로그인을 연장(api가 처리)하고 다시 불러온다.
 */
export function FeedPhoto({ src, alt }: { src: string; alt: string }) {
  const [tries, setTries] = useState(0);

  const retry = () => {
    if (tries > 0) return setTries(2);
    api("/me").then(
      () => setTries(1),
      () => setTries(2),
    );
  };

  if (tries === 2) return <span className={`${styles.photoFailed} muted small`}>사진을 불러오지 못했어요</span>;
  return <img key={tries} className={styles.photo} src={src} alt={alt} loading="lazy" onError={retry} />;
}
