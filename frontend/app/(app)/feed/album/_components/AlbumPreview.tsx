"use client";

import { useEffect, useState } from "react";
import { Icon } from "../../../../_components/Icon";
import { P1Badge, Polaroid, Tape } from "../../../../_components/ui";
import { fmtDate, shortDate, type Album, type AlbumPage } from "../../../../_mock/data";
import styles from "../album.module.css";

/** review = 확정 전, processing = PDF 만드는 중, ready = 내려받기 전, downloaded = 임시 파일 정리됨 (FR-063) */
type Status = "review" | "processing" | "failed" | "ready" | "downloaded";

/** 목록에서 i번째 항목을 by만큼 옮긴다 */
function moved<T>(xs: T[], i: number, by: number) {
  const next = [...xs];
  const [x] = next.splice(i, 1);
  next.splice(i + by, 0, x);
  return next;
}

/** 앨범 미리보기·PDF (P1 잠정, FR-059~FR-063). 최종 확정하면 PDF를 만들어 바로 내려받는다. 보관·완료 알림·재진입은 없다 */
export function AlbumPreview({ album, onChange, onRestart }: { album: Album; onChange: (next: Album) => void; onRestart: () => void }) {
  const [status, setStatus] = useState<Status>("review");
  const editable = status === "review" || status === "failed";
  const setPages = (pages: AlbumPage[]) => onChange({ ...album, pages });
  const patch = (i: number, next: Partial<AlbumPage>) => setPages(album.pages.map((p, j) => (j === i ? { ...p, ...next } : p)));

  // 목업: 3초 뒤에 준비된다. 화면을 벗어나거나 취소하면 만들기를 멈춘다
  useEffect(() => {
    if (status !== "processing") return;
    const timer = setTimeout(() => setStatus("ready"), 3000);
    return () => clearTimeout(timer);
  }, [status]);

  const cover = album.pages.at(0)?.photos.at(0);

  return (
    <>
      {status === "review" && (
        <div className="notice is-warm">
          <Icon name="pencil" />
          <div className="row between" style={{ flex: 1 }}>
            <span>
              이렇게 붙여봤어요. 순서와 글을 확인해 주세요. 확정하기 전에는 PDF를 만들지 않아요. <P1Badge />
            </span>
            <span className="row">
              <button className="btn btn-ghost btn-sm" type="button" onClick={() => setStatus("failed")}>
                만들기 실패 <span className="badge">목업 확인용</span>
              </button>
              <button className="btn btn-ghost btn-sm" type="button" onClick={onRestart}>
                사진 다시 고르기
              </button>
              <button className="btn btn-primary btn-sm" type="button" disabled={album.pages.length === 0} onClick={() => setStatus("processing")}>
                확정하고 PDF 만들기
              </button>
            </span>
          </div>
        </div>
      )}
      {status === "processing" && (
        <div className="notice" role="status">
          <span className="typing" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <div className="row between" style={{ flex: 1 }}>
            <span>크럼비가 PDF를 만들고 있어요. 이 화면을 벗어나면 만들기가 취소돼요.</span>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setStatus("review")}>
              취소하기
            </button>
          </div>
        </div>
      )}
      {status === "failed" && (
        <div className="notice is-warm" role="alert">
          <Icon name="alert" />
          <div className="row between" style={{ flex: 1 }}>
            <span>PDF를 만들지 못했어요. 고친 순서와 글은 그대로 있어요. 다시 시도해도 앨범이 두 개 생기지 않아요.</span>
            <button className="btn btn-primary btn-sm" type="button" disabled={album.pages.length === 0} onClick={() => setStatus("processing")}>
              다시 시도하기
            </button>
          </div>
        </div>
      )}
      {status === "ready" && (
        <div className="notice" role="status">
          <Icon name="check" />
          <div className="row between" style={{ flex: 1 }}>
            <span>앨범 PDF가 준비됐어요. 지금 내려받아 주세요. 이 화면을 벗어나면 다시 받을 수 없어요.</span>
            <button className="btn btn-primary btn-sm" type="button" onClick={() => setStatus("downloaded")}>
              <Icon name="download" size={16} /> PDF 내려받기
            </button>
          </div>
        </div>
      )}
      {status === "downloaded" && (
        <div className="notice" role="status">
          <Icon name="check" />
          <div className="row between" style={{ flex: 1 }}>
            <span>앨범 PDF를 내려받았어요. 크럼비에는 남겨두지 않아요. 목업에서는 실제 파일을 만들지 않아요.</span>
            <button className="btn btn-outline btn-sm" type="button" onClick={onRestart}>
              새 앨범 만들기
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
            <input id="album-title" className="input" value={album.title} onChange={(e) => onChange({ ...album, title: e.target.value })} />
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

      {album.pages.length === 0 && <p className="muted">남은 쪽이 없어요. 사진을 다시 골라주세요.</p>}
      <p className="help">앨범은 크럼비에 따로 모아두지 않아요. 이 화면을 벗어나면 고친 내용이 사라져요. 내려받은 파일은 나중에 기록을 고쳐도 바뀌지 않아요.</p>
    </>
  );
}
