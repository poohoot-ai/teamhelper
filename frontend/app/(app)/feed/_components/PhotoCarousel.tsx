"use client";

import { Icon } from "../../../_components/Icon";
import { Polaroid, Tape } from "../../../_components/ui";
import type { Photo } from "../../../_mock/data";
import styles from "../feed.module.css";

/**
 * 한 게시물의 사진을 좌우로 넘겨 본다 (FR-037). 사진이 한 장이면 이동 버튼을 보여주지 않는다.
 * 지금 몇 번째인지는 부모가 정해, 상세 화면이 보고 있는 사진을 다룰 수 있게 한다.
 */
export function PhotoCarousel({
  photos,
  index,
  onIndex,
  ratio = "4 / 3",
  tapeIndex,
}: {
  photos: Photo[];
  index: number;
  onIndex: (next: number) => void;
  ratio?: string;
  tapeIndex?: number;
}) {
  const many = photos.length > 1;
  const move = (by: number) => {
    const next = index + by;
    if (next >= 0 && next < photos.length) onIndex(next);
  };
  return (
    <div
      className={styles.carousel}
      role="group"
      aria-roledescription="사진 넘겨 보기"
      aria-label={`사진 ${photos.length}장`}
      tabIndex={many ? 0 : undefined}
      onKeyDown={(e) => {
        if (!many || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
        e.preventDefault();
        move(e.key === "ArrowLeft" ? -1 : 1);
      }}
    >
      <div className="has-tape">
        {tapeIndex !== undefined && <Tape index={tapeIndex} />}
        <Polaroid photo={photos[index]} ratio={ratio} />
      </div>
      {many && (
        <div className={styles.controls}>
          <button className="icon-btn" type="button" aria-label="이전 사진" disabled={index === 0} onClick={() => move(-1)}>
            <Icon name="left" />
          </button>
          <span className="small num" aria-live="polite">
            {index + 1} / {photos.length}
          </span>
          <button className="icon-btn" type="button" aria-label="다음 사진" disabled={index === photos.length - 1} onClick={() => move(1)}>
            <Icon name="right" />
          </button>
        </div>
      )}
    </div>
  );
}
