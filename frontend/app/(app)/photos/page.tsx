"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../_components/Icon";
import { useMockState } from "../../_components/MockState";
import { EmptyState, P1Badge, PageHeader, Polaroid } from "../../_components/ui";
import { firstParam, fmtDate, photoShareKey, photos, shortDate, type Photo, type SearchParams } from "../../_mock/data";
import { matchPhoto, parseQuery, type Condition } from "../../_mock/photoSearch";
import { PhotoDetail } from "./_components/PhotoDetail";

export default function PhotosPage({ searchParams }: { searchParams: SearchParams }) {
  const initialId = firstParam(use(searchParams).photo);
  const { unshare } = useMockState();
  const [items, setItems] = useState(photos);
  const [openId, setOpenId] = useState<string | null>(initialId ?? null);
  const [q, setQ] = useState("");
  const [conditions, setConditions] = useState<Condition[]>([]);

  const open = items.find((p) => p.id === openId);
  const list = items.filter((p) => matchPhoto(p, conditions)).sort((a, b) => b.date.localeCompare(a.date));
  const byMonth = list.reduce<Record<string, Photo[]>>((acc, p) => {
    const k = `${p.date.slice(0, 4)}년 ${Number(p.date.slice(5, 7))}월`;
    (acc[k] ??= []).push(p);
    return acc;
  }, {});

  return (
    <>
      <PageHeader
        title="사진첩"
        desc="챗봇에 보낸 사진이 자동으로 모여요."
        actions={
          <Link href="/chat" className="btn btn-primary">
            <Icon name="camera" /> 챗봇으로 사진 올리기
          </Link>
        }
      />

      {/* 자연어 복합 검색 (FR-066) */}
      <div className="stack" style={{ marginBottom: "var(--space-5)", gap: "var(--space-2)" }}>
        <form
          className="composer-box"
          style={{ alignItems: "center", paddingLeft: "var(--space-3)" }}
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            setConditions(parseQuery(q));
          }}
        >
          <Icon name="search" className="muted" />
          <label htmlFor="photo-q" className="sr-only">
            사진 검색
          </label>
          <input
            id="photo-q"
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
              <button
                key={c.kind + c.value}
                type="button"
                className="chip is-on"
                aria-label={`${c.label} 조건 빼기`}
                onClick={() => setConditions((xs) => xs.filter((x) => x !== c))}
              >
                {c.label} <Icon name="x" size={14} />
              </button>
            ))}
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setConditions([]);
                setQ("");
              }}
            >
              조건 지우기
            </button>
            <span className="muted small num" role="status">
              {list.length}장
            </span>
          </div>
        )}
        <p className="help">
          날짜, 한 줄 설명, 태그, 연결한 활동으로 찾아요. 사진 속 장면은 분석하지 않아요. 조건을 바꿔가며 찾으려면{" "}
          <Link href="/chat?session=c2" className="link">
            챗봇에서 이어서 검색
          </Link>
          해 보세요.
        </p>
      </div>

      {list.length === 0 ? (
        <EmptyState
          title="조건에 맞는 사진이 없어요"
          desc="조건을 줄여보세요. 사진에 설명이나 태그를 적어두면 다음에 더 쉽게 찾을 수 있어요."
        />
      ) : (
        <div className="stack-lg">
          {Object.entries(byMonth).map(([month, group]) => (
            <section key={month} className="stack" style={{ gap: "var(--space-2)" }}>
              <h2 className="row section-hand">
                {month} <span className="sticker">{group.length}장</span>
              </h2>
              <div className="photo-grid tilt">
                {group.map((p, i) => (
                  <button key={p.id} type="button" onClick={() => setOpenId(p.id)} aria-label={`${fmtDate(p.date)} 사진 상세`}>
                    <Polaroid photo={p} tape={i % 3 === 0} tapeIndex={i} caption={shortDate(p.date)} />
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {open && (
        <PhotoDetail
          key={open.id}
          photo={open}
          onClose={() => setOpenId(null)}
          onSave={(next) => setItems((xs) => xs.map((x) => (x.id === next.id ? next : x)))}
          onDelete={() => {
            setItems((xs) => xs.filter((x) => x.id !== open.id));
            unshare(photoShareKey(open.id)); // 원본을 지우면 공유 링크도 바로 막는다
            setOpenId(null);
          }}
        />
      )}
    </>
  );
}
