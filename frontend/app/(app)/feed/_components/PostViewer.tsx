"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { Modal } from "../../../_components/ui";
import styles from "../feed.module.css";
import type { FeedPost } from "../_lib/feed";
import { PostDetail, type View } from "./PostDetail";

type Props = {
  post: FeedPost;
  petName: string | null;
  list: FeedPost[];
  onMove: (post: FeedPost) => void;
  onChanged: (post: FeedPost) => void;
  onDeleted: (id: string) => void;
  onClose: () => void;
};

/** 그리드 위에 뜨는 상세 창. 양옆 버튼으로 지금 목록의 이전·다음 게시물로 옮겨 간다 (FR-031) */
export function PostViewer({ post, petName, list, onMove, onChanged, onDeleted, onClose }: Props) {
  const [view, setView] = useState<View>("detail");
  const at = list.findIndex((p) => p.id === post.id);
  const newer = at > 0 ? list[at - 1] : undefined;
  const older = at >= 0 ? list[at + 1] : undefined;

  // 끝에 닿아도 초점을 잃지 않도록 disabled 대신 aria-disabled를 쓴다
  const step = (to: FeedPost | undefined, label: string, side: string, icon: string) => (
    <button className={`${styles.round} ${styles.step} ${side}`} type="button" aria-label={label} aria-disabled={!to} onClick={() => to && onMove(to)}>
      <Icon name={icon} />
    </button>
  );

  return (
    <Modal label="게시물 상세" wide onClose={onClose}>
      <div className={styles.viewer}>
        <PostDetail key={post.id} post={post} petName={petName} view={view} setView={setView} onChanged={onChanged} onDeleted={onDeleted} onClose={onClose} />
      </div>
      {/* 수정·삭제 중에는 입력을 잃지 않도록 게시물 이동을 숨긴다 */}
      {view === "detail" && (newer || older) && (
        <>
          {step(newer, "이전 게시물 (더 최근)", styles.stepLeft, "left")}
          {step(older, "다음 게시물 (더 예전)", styles.stepRight, "right")}
        </>
      )}
    </Modal>
  );
}
