"use client";

import { fmtDate } from "../../../_mock/data";
import styles from "../feed.module.css";
import type { FeedPost } from "../_lib/feed";
import { FeedPhoto } from "./FeedPhoto";

/** 상세를 닫을 때 초점을 돌려줄 타일의 id */
export const tileId = (postId: string) => `post-${postId}`;

/**
 * 피드 그리드의 한 칸 (FR-031). 게시물의 첫 사진을 보여주고, 누르면 상세가 열린다.
 * 사진 없이 글만 있는 게시물은 글을 적은 종이로 같은 그리드에 보여준다.
 */
export function PostTile({ post, onOpen }: { post: FeedPost; onOpen: () => void }) {
  const cover = post.photos.at(0);
  const many = post.photos.length > 1;
  const kind = cover ? `사진 ${post.photos.length}장` : "글 기록";
  return (
    <button
      id={tileId(post.id)}
      type="button"
      className={styles.tile}
      aria-label={`${fmtDate(post.activity_date)} 게시물, ${kind}${post.content ? `, ${post.content}` : ""}`}
      onClick={onOpen}
    >
      {cover ? <FeedPhoto key={cover.id} src={cover.thumbnail_url} alt="" /> : <span className={styles.note}>{post.content}</span>}
      {many && (
        <span className={styles.many} aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" strokeLinecap="round">
            <rect x="3" y="3" width="14" height="14" rx="2.5" fill="currentColor" />
            <path d="M21 8v10a3 3 0 0 1-3 3H8" />
          </svg>
        </span>
      )}
      <span className={styles.caption} aria-hidden="true">
        <strong className="small num">{fmtDate(post.activity_date)}</strong>
        {cover && post.content && <span className="small ellipsis">{post.content}</span>}
      </span>
    </button>
  );
}
