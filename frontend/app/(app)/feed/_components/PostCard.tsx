"use client";

import { useState } from "react";
import { CatChip, Tag } from "../../../_components/ui";
import { fmtDate, type Activity, type Post } from "../../../_mock/data";
import styles from "../feed.module.css";
import { PhotoCarousel } from "./PhotoCarousel";

/** 피드 카드: 사진 넘겨 보기 + 기록 (FR-031, FR-037). 사진 없이 글만 있는 게시물도 같은 목록에 보여준다 */
export function PostCard({ post, activity, order, onOpen }: { post: Post; activity: Activity | undefined; order: number; onOpen: () => void }) {
  const [index, setIndex] = useState(0);
  return (
    <article className={`card ${styles.post}${post.photos.length === 0 ? ` ${styles.textOnly}` : ""}`} aria-label={`${fmtDate(post.date)} 게시물`}>
      {post.photos.length > 0 && (
        <PhotoCarousel photos={post.photos} index={Math.min(index, post.photos.length - 1)} onIndex={setIndex} tapeIndex={order} />
      )}
      <div className={styles.body}>
        <div className="row between">
          <strong className="num">{fmtDate(post.date, true)}</strong>
          {activity && <CatChip cat={activity.category} label={activity.title} />}
        </div>
        {post.text ? <p className={styles.text}>{post.text}</p> : <p className="muted small">설명 없이 올린 사진이에요. 적어두면 나중에 찾기 쉬워요.</p>}
        {post.tags.length > 0 && (
          <div className="row">
            {post.tags.map((t) => (
              <Tag key={t}>{t}</Tag>
            ))}
          </div>
        )}
        <div>
          <button className="btn btn-outline btn-sm" type="button" aria-label={`${fmtDate(post.date)} 게시물 상세·수정`} onClick={onOpen}>
            상세·수정
          </button>
        </div>
      </div>
    </article>
  );
}
