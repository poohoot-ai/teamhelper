"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../../../_components/Icon";
import { useMockState } from "../../../../_components/MockState";
import { EmptyState, P1Badge, Polaroid, Tape } from "../../../../_components/ui";
import { fmtDate, shortDate, type Album, type AlbumPage } from "../../../../_mock/data";
import styles from "../album.module.css";

const again = (
  <Link href="/feed/album" className="btn btn-primary">
    새 앨범 만들기
  </Link>
);

/** 앨범 미리보기·출력 (P1 잠정, FR-060~FR-063). 완료 후 24시간 동안만 열 수 있고 목록은 없다 */
export default function AlbumPreviewPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { albums } = useMockState();
  const album = albums.find((a) => a.id === id);
  return (
    <div className="stack-lg">
      <div>
        <Link href="/feed" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 통합 피드
        </Link>
      </div>
      {!album ? (
        <EmptyState title="앨범을 찾을 수 없어요" desc="주소가 바뀌었거나 보관 기간이 지났을 수 있어요." action={again} />
      ) : album.status === "expired" ? (
        <EmptyState
          title="보관 기간이 지난 앨범이에요"
          desc={`“${album.title}”은 완료하고 24시간이 지나 삭제했어요. 되살릴 수는 없지만 저장한 기록으로 새로 만들 수 있어요.`}
          action={again}
        />
      ) : (
        <AlbumPreview album={album} />
      )}
    </div>
  );
}

/** 목록에서 i번째 항목을 by만큼 옮긴다 */
function moved<T>(xs: T[], i: number, by: number) {
  const next = [...xs];
  const [x] = next.splice(i, 1);
  next.splice(i + by, 0, x);
  return next;
}

function AlbumPreview({ album }: { album: Album }) {
  const { updateAlbum, buildAlbum } = useMockState();
  const [exported, setExported] = useState(false);
  const editable = album.status === "review";
  const setPages = (pages: AlbumPage[]) => updateAlbum(album.id, { pages });
  const patch = (i: number, next: Partial<AlbumPage>) => setPages(album.pages.map((p, j) => (j === i ? { ...p, ...next } : p)));
  const cover = album.pages.at(0)?.photos.at(0);

  return (
    <>
      {album.status === "review" && (
        <div className="notice is-warm">
          <Icon name="pencil" />
          <div className="row between" style={{ flex: 1 }}>
            <span>
              이렇게 붙여봤어요. 순서와 글을 확인해 주세요. 만들기 전에는 저장하지 않아요. <P1Badge />
            </span>
            <span className="row">
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => updateAlbum(album.id, { status: "failed" })}>
                만들기 실패 <span className="badge">목업 확인용</span>
              </button>
              <button className="btn btn-primary btn-sm" type="button" disabled={album.pages.length === 0} onClick={() => buildAlbum(album.id)}>
                이대로 앨범 만들기
              </button>
            </span>
          </div>
        </div>
      )}
      {album.status === "processing" && (
        <div className="notice" role="status">
          <span className="typing" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>크럼비가 사진을 붙이고 있어요. 다른 화면으로 가도 계속 만들고, 다 되면 받은 알림으로 알려드려요.</span>
        </div>
      )}
      {album.status === "failed" && (
        <div className="notice is-warm" role="alert">
          <Icon name="alert" />
          <div className="row between" style={{ flex: 1 }}>
            <span>앨범을 만들지 못했어요. 고친 순서와 글은 그대로 있어요. 다시 시도해도 앨범이 두 개 생기지 않아요.</span>
            <button className="btn btn-primary btn-sm" type="button" onClick={() => buildAlbum(album.id)}>
              다시 시도하기
            </button>
          </div>
        </div>
      )}
      {album.status === "done" && (
        <div className="notice" role="status">
          <Icon name="check" />
          <div className="row between" style={{ flex: 1 }}>
            <span className="num">
              {exported
                ? "앨범 PDF를 준비했어요. 목업에서는 실제 파일을 만들지 않아요."
                : `앨범이 완성됐어요. ${album.expiresAt}까지 열고 내려받을 수 있고, 그 뒤에는 삭제돼요.`}
            </span>
            <button className="btn btn-primary btn-sm" type="button" onClick={() => setExported(true)}>
              <Icon name="download" size={16} /> PDF 내려받기
            </button>
          </div>
        </div>
      )}

      <section className={styles.cover}>
        <Tape pos="corner-tl" />
        <Tape pos="corner-tr" index={1} />
        {cover && (
          <div className={styles.coverPhoto}>
            <Polaroid photo={cover} />
          </div>
        )}
        {editable ? (
          <div className="field" style={{ width: "min(360px, 100%)" }}>
            <label htmlFor="album-title">앨범 제목</label>
            <input id="album-title" className="input" value={album.title} onChange={(e) => updateAlbum(album.id, { title: e.target.value })} />
          </div>
        ) : (
          <h1>
            <span className="highlight">{album.title}</span>
          </h1>
        )}
        <p className="muted num">
          {fmtDate(album.from, true)} ~ {fmtDate(album.to, true)}
        </p>
      </section>

      {album.pages.map((page, i) => (
        <section key={page.id} className={styles.page} aria-label={`${i + 1}쪽`}>
          <div className="row between">
            <span className="muted small num">
              {i + 1}쪽 · {shortDate(page.date)}
            </span>
            {editable && (
              <span className="row" style={{ gap: 0 }}>
                <button className="btn btn-ghost btn-sm" type="button" disabled={i === 0} onClick={() => setPages(moved(album.pages, i, -1))}>
                  앞으로
                </button>
                <button className="btn btn-ghost btn-sm" type="button" disabled={i === album.pages.length - 1} onClick={() => setPages(moved(album.pages, i, 1))}>
                  뒤로
                </button>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => setPages(album.pages.filter((_, j) => j !== i))}>
                  이 쪽 빼기
                </button>
              </span>
            )}
          </div>
          <div className={styles.photos}>
            {page.photos.map((photo, k) => (
              <div key={photo.id} className="stack" style={{ gap: "var(--space-1)" }}>
                <Polaroid photo={photo} ratio="4 / 3" />
                {editable && page.photos.length > 1 && (
                  <span className="row" style={{ justifyContent: "center", gap: 0 }}>
                    <button className="icon-btn" type="button" aria-label={`${photo.label} 사진 앞으로`} disabled={k === 0} onClick={() => patch(i, { photos: moved(page.photos, k, -1) })}>
                      <Icon name="left" size={16} />
                    </button>
                    <button
                      className="icon-btn"
                      type="button"
                      aria-label={`${photo.label} 사진 뒤로`}
                      disabled={k === page.photos.length - 1}
                      onClick={() => patch(i, { photos: moved(page.photos, k, 1) })}
                    >
                      <Icon name="right" size={16} />
                    </button>
                  </span>
                )}
              </div>
            ))}
          </div>
          {editable ? (
            <div className="field">
              <label htmlFor={`album-text-${page.id}`}>{i + 1}쪽 글</label>
              <textarea
                id={`album-text-${page.id}`}
                className="input"
                rows={2}
                style={{ padding: "var(--space-3) var(--space-4)", resize: "vertical" }}
                placeholder="비워두면 사진만 넣어요"
                value={page.text}
                onChange={(e) => patch(i, { text: e.target.value })}
              />
            </div>
          ) : (
            page.text && <p className={styles.text}>{page.text}</p>
          )}
        </section>
      ))}

      {album.pages.length === 0 && <p className="muted">남은 쪽이 없어요. 앨범 만들기에서 사진을 다시 골라주세요.</p>}
      <p className="help">앨범은 따로 모아두지 않아요. 내려받은 파일은 나중에 기록을 고쳐도 바뀌지 않아요.</p>
    </>
  );
}
