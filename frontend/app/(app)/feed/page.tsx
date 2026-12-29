"use client";

import Link from "next/link";
import { use, useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "../../_components/Icon";
import { EmptyState, PageHeader } from "../../_components/ui";
import { useSession } from "../../_lib/session";
import { firstParam, type SearchParams } from "../../_mock/data";
import { fetchPet } from "../account/pets/_lib/pets";
import { PostTile, tileId } from "./_components/PostTile";
import { PostViewer } from "./_components/PostViewer";
import styles from "./feed.module.css";
import { errorText, fetchFeed, fetchMonths, fetchPost, isNotFound, kstDate, mergePosts, type FeedMonth, type FeedPost } from "./_lib/feed";

const monthLabel = (month: string) => `${month.slice(0, 4)}년 ${Number(month.slice(5))}월`;

/** 통합 피드: 사진과 기록을 최신순 그리드로 보고, 누르면 상세 창이 열린다 (FR-028~FR-038) */
export default function FeedPage({ searchParams }: { searchParams: SearchParams }) {
  const linkedId = firstParam(use(searchParams).post);
  const petId = useSession().me.pet_id!; // 미등록 계정은 AppShell이 먼저 걸러 준다
  const [petName, setPetName] = useState<string | null>(null);
  const [month, setMonth] = useState(""); // 빈 값 = 전체 기간
  const [months, setMonths] = useState<FeedMonth[] | null>(null); // null = 개수를 모른다. 달을 직접 고르게 한다
  const [posts, setPosts] = useState<FeedPost[] | null>(null); // null = 불러오는 중
  const [cursor, setCursor] = useState<string | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<FeedPost | null>(null);
  const [linkError, setLinkError] = useState("");
  const request = useRef(0); // 기간을 바꾼 뒤 늦게 온 이전 응답을 버린다

  const load = useCallback(() => {
    const id = ++request.current;
    setPosts(null);
    setCursor(null);
    setLoadingMore(false);
    setError("");
    fetchFeed(petId, month, null).then(
      (page) => {
        if (id !== request.current) return;
        setPosts(page.items);
        setCursor(page.next_cursor);
      },
      (e) => id === request.current && setError(errorText(e)),
    );
  }, [petId, month]);

  useEffect(load, [load]);

  const loadMonths = useCallback(() => {
    fetchMonths(petId).then(
      (page) => setMonths(page.items),
      () => setMonths(null), // 개수가 없어도 피드는 볼 수 있다
    );
  }, [petId]);

  useEffect(loadMonths, [loadMonths]);

  useEffect(() => {
    fetchPet().then(
      (pet) => setPetName(pet?.name ?? null),
      () => {}, // 이름이 없어도 피드는 볼 수 있다
    );
  }, []);

  // 챗봇 저장 카드 등에서 ?post=로 들어오면 목록에 없는 게시물도 바로 연다 (FR-045)
  useEffect(() => {
    setLinkError("");
    if (!linkedId) return;
    let stale = false;
    fetchPost(petId, linkedId).then(
      (post) => !stale && setOpen(post),
      (e) => !stale && setLinkError(isNotFound(e) ? "이미 삭제했거나 찾을 수 없는 게시물이에요." : errorText(e)),
    );
    return () => {
      stale = true;
    };
  }, [petId, linkedId]);

  const loadMore = useCallback(() => {
    const id = request.current;
    setLoadingMore(true);
    setError("");
    fetchFeed(petId, month, cursor)
      .then(
        (page) => {
          if (id !== request.current) return;
          setPosts((prev) => mergePosts(prev ?? [], page.items));
          setCursor(page.next_cursor);
        },
        (e) => id === request.current && setError(errorText(e)),
      )
      .finally(() => id === request.current && setLoadingMore(false));
  }, [petId, month, cursor]);

  // 상세 창에서 불러온 마지막 게시물에 닿으면 다음 묶음을 미리 불러와 계속 넘길 수 있게 한다
  const lastId = posts?.at(-1)?.id;
  const atEnd = open !== null && open.id === lastId;
  useEffect(() => {
    if (atEnd && cursor) loadMore();
  }, [atEnd, cursor, loadMore]);

  const close = () => {
    if (open) document.getElementById(tileId(open.id))?.focus();
    setOpen(null);
  };

  const changed = (post: FeedPost) => {
    setOpen((prev) => (prev?.id === post.id ? post : prev));
    // 활동일이 고른 달을 벗어나면 목록에서 뺀다
    setPosts((prev) => prev && mergePosts(prev, [post]).filter((p) => p.activity_date.startsWith(month)));
    loadMonths();
  };

  const deleted = (id: string) => {
    setOpen((prev) => (prev?.id === id ? null : prev));
    setPosts((prev) => prev && prev.filter((p) => p.id !== id));
    loadMonths();
  };

  const total = months?.filter((m) => m.month.startsWith(month)).reduce((sum, m) => sum + m.post_count, 0);
  const countText = (shown: number) => {
    if (!cursor) return `게시물 ${shown}개`;
    return total === undefined ? `게시물 ${shown}개까지 보는 중` : `게시물 ${total}개 중 ${shown}개`;
  };

  return (
    <>
      <PageHeader
        title="통합 피드"
        desc="챗봇에 남긴 사진과 기록이 한곳에 모여요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="camera" /> 챗봇으로 기록하기
          </Link>
        }
      />

      {linkError && (
        <div className="notice" role="alert" style={{ marginBottom: "var(--space-3)" }}>
          <Icon name="info" />
          <span>{linkError}</span>
        </div>
      )}

      <div className="row between" style={{ marginBottom: "var(--space-3)" }}>
        <span className="muted small num" role="status">
          {posts ? `최신순 · ${countText(posts.length)}` : error ? "" : "불러오는 중이에요"}
        </span>
        <div className="row">
          <label htmlFor="feed-month" className="small">
            기간
          </label>
          {months ? (
            <select id="feed-month" className="input" style={{ width: "auto" }} value={month} onChange={(e) => setMonth(e.target.value)}>
              <option value="">전체 기간</option>
              {/* 보던 달의 마지막 게시물을 지우거나 옮겨도 고른 달은 남겨 둔다 */}
              {month && !months.some((m) => m.month === month) && <option value={month}>{monthLabel(month)} (0개)</option>}
              {months.map((m) => (
                <option key={m.month} value={m.month}>
                  {monthLabel(m.month)} ({m.post_count}개)
                </option>
              ))}
            </select>
          ) : (
            <input
              id="feed-month"
              className="input"
              style={{ width: "auto" }}
              type="month"
              max={kstDate().slice(0, 7)}
              value={month}
              onChange={(e) => setMonth(e.target.value)}
            />
          )}
          {month && (
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setMonth("")}>
              전체 기간
            </button>
          )}
        </div>
      </div>

      {posts === null ? (
        error && (
          <EmptyState
            title="기록을 불러오지 못했어요"
            desc={error}
            action={
              <button className="btn btn-primary" type="button" onClick={load}>
                다시 시도
              </button>
            }
          />
        )
      ) : posts.length === 0 && !cursor ? (
        month ? (
          <EmptyState title="이 달에는 기록이 없어요" desc="다른 달을 고르거나 전체 기간으로 보세요." />
        ) : (
          <EmptyState title="아직 기록이 없어요" desc="챗봇에 사진이나 오늘 있었던 일을 알려주세요." />
        )
      ) : (
        <div className="stack">
          <div className={styles.grid}>
            {posts.map((p) => (
              <PostTile key={p.id} post={p} onOpen={() => setOpen(p)} />
            ))}
          </div>
          {error && (
            <div className="notice is-danger" role="alert">
              <Icon name="alert" />
              <span>{error}</span>
            </div>
          )}
          {cursor && (
            <button className="btn btn-outline" type="button" style={{ justifySelf: "center" }} disabled={loadingMore} onClick={loadMore}>
              {loadingMore ? "불러오는 중" : "이전 기록 더 보기"}
            </button>
          )}
        </div>
      )}

      {open && (
        <PostViewer post={open} petName={petName} list={posts ?? []} onMove={setOpen} onChanged={changed} onDeleted={deleted} onClose={close} />
      )}
    </>
  );
}
