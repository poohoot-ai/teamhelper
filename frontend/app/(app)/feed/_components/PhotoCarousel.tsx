"use client";

import { useEffect } from "react";
import { Icon } from "../../../_components/Icon";
import styles from "../feed.module.css";
import type { Photo } from "../_lib/feed";
import { FeedPhoto } from "./FeedPhoto";

/**
 * 상세 창 왼쪽의 사진 영역. 한 게시물의 사진을 버튼과 좌우 방향키로 넘겨 본다 (FR-037).
 * 지금 몇 번째인지는 부모가 정해, 상세 화면이 보고 있는 사진을 다룰 수 있게 한다.
 * locked: 수정·삭제 중에는 대상 사진이 바뀌지 않도록 넘기기를 막는다.
 */
export function PhotoCarousel({ photos, index, onIndex, locked }: { photos: Photo[]; index: number; onIndex: (next: number) => void; locked: boolean }) {
  const last = photos.length - 1;
  const canMove = last > 0 && !locked;

  useEffect(() => {
    if (!canMove) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "ArrowLeft" && index > 0) onIndex(index - 1);
      else if (e.key === "ArrowRight" && index < last) onIndex(index + 1);
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [canMove, index, last, onIndex]);

  return (
    <div className={styles.stage} role="group" aria-roledescription="사진 넘겨 보기" aria-label={`사진 ${photos.length}장`}>
      <FeedPhoto key={photos[index].id} src={photos[index].image_url} alt={photos[index].comment ?? `${index + 1}번째 사진`} />
      {last > 0 && (
        <span className={`${styles.count} small num`} aria-live="polite">
          {index + 1} / {photos.length}
        </span>
      )}
      {canMove && (
        <>
          <button className={`${styles.round} ${styles.prev}`} type="button" aria-label="이전 사진" aria-disabled={index === 0} onClick={() => index > 0 && onIndex(index - 1)}>
            <Icon name="left" />
          </button>
          <button className={`${styles.round} ${styles.next}`} type="button" aria-label="다음 사진" aria-disabled={index === last} onClick={() => index < last && onIndex(index + 1)}>
            <Icon name="right" />
          </button>
        </>
      )}
      {last > 0 && (
        <span className={styles.dots} aria-hidden="true">
          {photos.map((p, i) => (
            <span key={p.id} className={i === index ? styles.dotOn : styles.dot} />
          ))}
        </span>
      )}
    </div>
  );
}
