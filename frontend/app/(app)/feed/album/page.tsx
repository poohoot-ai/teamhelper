"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { useMockState, usePet } from "../../../_components/MockState";
import { EmptyState, P1Badge, PageHeader, PhotoThumb } from "../../../_components/ui";
import { TODAY, albumPages, shortDate, type Album } from "../../../_mock/data";
import { AlbumPreview } from "./_components/AlbumPreview";
import styles from "./album.module.css";

/** 앨범은 P1이고 아직 예시 데이터라 숨긴다. 앨범 API를 연결할 때 켠다 (#74) */
const ALBUM_ENABLED = false;

/** 목업 기준값. 실제 사진 수 한도는 프로토타입 실측으로 정한다 (기획서 6.2) */
const LARGE_ALBUM = 20;

/** 앨범 만들기 (P1 잠정, FR-058~FR-063). 고르기부터 PDF까지 이 화면에서 끝나고, 벗어나면 남지 않는다 */
export default function AlbumPage() {
  if (ALBUM_ENABLED) return <AlbumMaker />;
  return (
    <EmptyState
      title="앨범 만들기는 준비 중이에요"
      desc="저장한 사진과 기록은 통합 피드에서 볼 수 있어요."
      action={
        <Link href="/feed" className="btn btn-primary">
          통합 피드 보기
        </Link>
      }
    />
  );
}

function AlbumMaker() {
  const [album, setAlbum] = useState<Album | null>(null);
  return (
    <div className="stack-lg">
      <div>
        <Link href="/feed" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 통합 피드
        </Link>
      </div>
      {/* 돌아왔을 때 고른 기간과 사진이 남아 있도록 숨기기만 한다 */}
      <div hidden={album !== null}>
        <AlbumRequest onPropose={setAlbum} />
      </div>
      {album && <AlbumPreview album={album} onChange={setAlbum} onRestart={() => setAlbum(null)} />}
    </div>
  );
}

/** 기간·주제·사진을 고르면 배열과 문구를 제안한다 (FR-058, FR-059) */
function AlbumRequest({ onPropose }: { onPropose: (album: Album) => void }) {
  const pet = usePet();
  const { posts } = useMockState();
  const [from, setFrom] = useState("2026-12-01");
  const [to, setTo] = useState(TODAY);
  const [topic, setTopic] = useState("");
  const [excluded, setExcluded] = useState<string[]>([]);
  const [confirmed, setConfirmed] = useState(false);

  const candidates = posts
    .filter((p) => p.date >= from && p.date <= to)
    .sort((a, b) => a.date.localeCompare(b.date))
    .flatMap((p) => p.photos.map((photo) => ({ photo, date: p.date })));
  const picked = candidates.filter((c) => !excluded.includes(c.photo.id)).map((c) => c.photo.id);
  const large = picked.length > LARGE_ALBUM;
  const error = from > to ? "종료일이 시작일보다 빨라요. 기간을 확인해 주세요." : candidates.length === 0 ? "이 기간에는 피드에 저장한 사진이 없어요. 기간을 바꿔주세요." : null;

  return (
    <>
      <PageHeader title="앨범 만들기" desc="피드에 저장한 사진과 기록으로 앨범 PDF를 만들어 바로 내려받아요." actions={<P1Badge />} />

      <form
        className="stack-lg"
        onSubmit={(e) => {
          e.preventDefault();
          if (error || picked.length === 0 || (large && !confirmed)) return;
          const name = topic.trim();
          onPropose({ title: name ? `${pet.name}의 ${name}` : `${pet.name}의 기록`, from, to, pages: albumPages(posts, picked) });
          window.scrollTo(0, 0);
        }}
      >
        <section className="card card-lg stack">
          <h2>기간과 주제</h2>
          <div className="grid-3">
            <div className="field">
              <label htmlFor="album-from">시작일</label>
              <input id="album-from" className="input" type="date" required max={TODAY} value={from} onChange={(e) => setFrom(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="album-to">종료일</label>
              <input id="album-to" className="input" type="date" required max={TODAY} value={to} onChange={(e) => setTo(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="album-topic">주제 (선택)</label>
              <input id="album-topic" className="input" value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="겨울 여행" />
            </div>
          </div>
        </section>

        <section className="card card-lg stack">
          <div className="row between">
            <h2>사진 고르기</h2>
            <span className="row">
              <span className="muted small num" role="status">
                {candidates.length}장 중 {picked.length}장
              </span>
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => setExcluded([])}>
                모두 고르기
              </button>
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => setExcluded(candidates.map((c) => c.photo.id))}>
                모두 빼기
              </button>
            </span>
          </div>
          {error ? (
            <span className="help is-error" role="alert">
              {error}
            </span>
          ) : (
            <div className={styles.picker}>
              {candidates.map(({ photo, date }) => (
                <label key={photo.id} className={styles.pick}>
                  <PhotoThumb photo={photo} />
                  <span className="row small" style={{ gap: 6 }}>
                    <input
                      type="checkbox"
                      aria-label={`${shortDate(date)} ${photo.label}`}
                      checked={!excluded.includes(photo.id)}
                      onChange={() => setExcluded((xs) => (xs.includes(photo.id) ? xs.filter((x) => x !== photo.id) : [...xs, photo.id]))}
                    />
                    <span className="num">{shortDate(date)}</span>
                  </span>
                </label>
              ))}
            </div>
          )}
        </section>

        {large && (
          <div className="notice is-warm">
            <Icon name="info" />
            <label className="row" style={{ flexWrap: "nowrap" }}>
              <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
              <span>사진 {picked.length}장은 만드는 데 오래 걸릴 수 있어요. 이 범위로 만들어요.</span>
            </label>
          </div>
        )}

        <div className="stack" style={{ gap: "var(--space-2)", justifyItems: "end" }}>
          <button className="btn btn-primary" type="submit" disabled={error !== null || picked.length === 0 || (large && !confirmed)}>
            앨범 구성 제안받기
          </button>
          <p className="help">저장한 기록만 써요. 기록에 없는 일이나 건강 정보는 지어내지 않아요. 다음 화면에서 고친 뒤 만들 수 있어요.</p>
        </div>
      </form>
    </>
  );
}
