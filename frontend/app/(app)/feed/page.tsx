"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { EmptyState, P1Badge, PageHeader } from "../../_components/ui";
import { firstParam, type SearchParams } from "../../_mock/data";
import { matchPost, parseQuery, type Condition } from "../../_mock/feedSearch";
import { PostTile, tileId } from "./_components/PostTile";
import { PostViewer } from "./_components/PostViewer";
import styles from "./feed.module.css";

const PAGE_SIZE = 12; // 4열·3열 그리드에서 모두 줄이 맞는 수
const monthLabel = (ym: string) => `${ym.slice(0, 4)}년 ${Number(ym.slice(5, 7))}월`;

/** 통합 피드: 사진과 기록을 최신순 그리드로 보고, 누르면 상세 창이 열린다 (FR-028~FR-038, FR-041) */
export default function FeedPage({ searchParams }: { searchParams: SearchParams }) {
  const initialId = firstParam(use(searchParams).post);
  const { posts, activities } = useMockState();
  const [openId, setOpenId] = useState<string | null>(initialId ?? null);
  const [q, setQ] = useState("");
  const [conditions, setConditions] = useState<Condition[]>([]);
  const [month, setMonth] = useState(""); // 빈 값 = 전체 기간
  const [shown, setShown] = useState(PAGE_SIZE);

  const open = posts.find((p) => p.id === openId);
  const months = Array.from(new Set(posts.map((p) => p.date.slice(0, 7)))).sort((a, b) => b.localeCompare(a));
  const list = posts
    .filter((p) => p.date.startsWith(month) && matchPost(p, activities, conditions))
    .sort((a, b) => b.date.localeCompare(a.date) || b.postedAt.localeCompare(a.postedAt));
  const visible = list.slice(0, shown);

  const search = (next: Condition[]) => {
    setConditions(next);
    setShown(PAGE_SIZE);
  };

  const close = () => {
    if (openId) document.getElementById(tileId(openId))?.focus();
    setOpenId(null);
  };

  return (
    <>
      <PageHeader
        title="통합 피드"
        desc="챗봇에 남긴 사진과 기록이 한곳에 모여요."
        actions={
          <>
            <Link href="/feed/album" className="btn btn-outline">
              <Icon name="book" /> 앨범 만들기 <P1Badge />
            </Link>
            <Link href="/chat" className="btn btn-primary">
              <Icon name="camera" /> 챗봇으로 기록하기
            </Link>
          </>
        }
      />

      {/* 자연어 복합 검색 (P1, FR-041) */}
      <div className="stack" style={{ marginBottom: "var(--space-4)", gap: "var(--space-2)" }}>
        <form
          className="composer-box"
          style={{ alignItems: "center", paddingLeft: "var(--space-3)" }}
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            search(parseQuery(q));
          }}
        >
          <Icon name="search" className="muted" />
          <label htmlFor="feed-q" className="sr-only">
            피드 검색
          </label>
          <input
            id="feed-q"
            className="input"
            style={{ border: 0, background: "transparent", minHeight: 42, padding: "0 var(--space-2)" }}
            placeholder="작년 여름 바다 사진"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <button type="submit" className="btn btn-secondary btn-sm">
            찾기
          </button>
          <P1Badge />
        </form>
        {conditions.length > 0 && (
          <div className="row">
            {conditions.map((c) => (
              <button key={c.kind + c.value} type="button" className="chip is-on" aria-label={`${c.label} 조건 빼기`} onClick={() => search(conditions.filter((x) => x !== c))}>
                {c.label} <Icon name="x" size={14} />
              </button>
            ))}
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                search([]);
                setQ("");
              }}
            >
              조건 지우기
            </button>
          </div>
        )}
        <p className="help">
          날짜, 기록, 태그, 연결한 활동으로 찾아요. 기록에 없는 사진 속 장면은 추측하지 않아요. 조건을 바꿔가며 찾으려면{" "}
          <Link href="/chat?session=c2" className="link">
            챗봇에서 이어서 검색
          </Link>
          해 보세요.
        </p>
      </div>

      <div className="row between" style={{ marginBottom: "var(--space-3)" }}>
        <span className="muted small num" role="status">
          최신순 · 게시물 {list.length}개
        </span>
        <div className="row">
          <label htmlFor="feed-month" className="small">
            기간
          </label>
          <select
            id="feed-month"
            className="input"
            style={{ width: "auto" }}
            value={month}
            onChange={(e) => {
              setMonth(e.target.value);
              setShown(PAGE_SIZE);
            }}
          >
            <option value="">전체 기간</option>
            {months.map((m) => (
              <option key={m} value={m}>
                {monthLabel(m)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {posts.length === 0 ? (
        <EmptyState title="아직 기록이 없어요" desc="챗봇에 사진이나 오늘 있었던 일을 알려주세요." />
      ) : list.length === 0 ? (
        <EmptyState title="조건에 맞는 기록이 없어요" desc="기간이나 조건을 줄여보세요. 사진에 설명이나 태그를 적어두면 다음에 더 쉽게 찾을 수 있어요." />
      ) : (
        <div className="stack">
          <div className={styles.grid}>
            {visible.map((p) => (
              <PostTile key={p.id} post={p} onOpen={() => setOpenId(p.id)} />
            ))}
          </div>
          {list.length > shown && (
            <button className="btn btn-outline" type="button" style={{ justifySelf: "center" }} onClick={() => setShown((n) => n + PAGE_SIZE)}>
              이전 기록 더 보기 ({visible.length} / {list.length})
            </button>
          )}
        </div>
      )}

      {open && <PostViewer post={open} list={list} onMove={setOpenId} onClose={close} />}
    </>
  );
}
