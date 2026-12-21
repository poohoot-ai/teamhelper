"use client";

import { useState } from "react";
import { useMockState } from "../../../_components/MockState";
import { CatChip, PhotoThumb } from "../../../_components/ui";
import { CHECK_UNIT, TODAY, activityTypes, categories, mixedPhotos, postHref, type Activity, type ActivityType, type Photo, type Post } from "../../../_mock/data";
import { AiMessage, CardStatus, SavedCard, UserMessage } from "./parts";
import styles from "./photo-group.module.css";

type Group = { id: string; text: string; activity: ActivityType | null; photoIds: string[] };

/** AI 제안: 공원 6장, 병원 4장. 7번 사진은 어느 쪽인지 확실하지 않다 */
const proposal: Group[] = [
  { id: "park", text: "공원에서 산책", activity: "walk", photoIds: mixedPhotos.slice(0, 6).map((p) => p.id) },
  { id: "vet", text: "병원 다녀옴", activity: "vet", photoIds: mixedPhotos.slice(6).map((p) => p.id) },
];
const UNSURE = "mix-7";
const FAILED_BATCH = 3; // 목업: 네 번째 묶음이 한 번 실패한다

const batches = Array.from({ length: Math.ceil(mixedPhotos.length / CHECK_UNIT) }, (_, i) => mixedPhotos.slice(i * CHECK_UNIT, (i + 1) * CHECK_UNIT));

const photosOf = (g: Group): Photo[] => mixedPhotos.filter((p) => g.photoIds.includes(p.id));
const numberOf = (p: Photo) => mixedPhotos.indexOf(p) + 1;

/** 사진 10장 → 2장씩 확인 → 상황 그룹 확인·수정 → 저장 (FR-024, FR-030, FR-035, FR-036, FR-043, NFR-026) */
export function PhotoGroupSession() {
  const { setPosts, setActivities } = useMockState();
  const [retried, setRetried] = useState(false);
  const [state, setState] = useState<"ask" | "saved" | "cancelled">("ask");
  const [groups, setGroups] = useState(proposal);
  const [picked, setPicked] = useState<string[]>([]);

  /** 고른 사진을 target으로 옮긴다. target이 새 그룹이면 추가하고, 사진이 남지 않은 그룹은 없앤다 */
  const move = (target: Group) => {
    setGroups((xs) => {
      const all = xs.some((g) => g.id === target.id) ? xs : [...xs, target];
      return all
        .map((g) => ({
          ...g,
          photoIds: mixedPhotos.map((p) => p.id).filter((id) => (picked.includes(id) ? g.id === target.id : g.photoIds.includes(id))),
        }))
        .filter((g) => g.photoIds.length > 0);
    });
    setPicked([]);
  };

  const merge = () => {
    setGroups((xs) => [{ ...xs[0], text: xs.map((g) => g.text).filter(Boolean).join(", "), photoIds: mixedPhotos.map((p) => p.id) }]);
    setPicked([]);
  };

  const patch = (id: string, next: Partial<Group>) => setGroups((xs) => xs.map((g) => (g.id === id ? { ...g, ...next } : g)));

  const save = () => {
    const newActivities: Activity[] = groups.flatMap((g) =>
      g.activity ? [{ id: `mix-a-${g.id}`, date: TODAY, category: g.activity, title: g.text.trim() || categories[g.activity].label, slot: null, source: "text" as const }] : [],
    );
    const newPosts: Post[] = groups.map((g) => ({
      id: `mix-${g.id}`,
      date: TODAY,
      postedAt: TODAY,
      dateSource: "posting_default",
      activityId: g.activity ? `mix-a-${g.id}` : null,
      text: g.text.trim(),
      tags: [],
      photos: photosOf(g),
    }));
    // 같은 요청을 다시 보내도 게시물과 활동이 늘지 않게 바꿔 넣는다 (FR-043)
    setPosts((xs) => [...newPosts, ...xs.filter((x) => !x.id.startsWith("mix-"))]);
    setActivities((xs) => [...newActivities, ...xs.filter((x) => !x.id.startsWith("mix-a-"))]);
    setState("saved");
  };

  const removeSaved = (id: string) => {
    setPosts((xs) => xs.filter((x) => x.id !== `mix-${id}`));
    setActivities((xs) => xs.filter((x) => x.id !== `mix-a-${id}`));
  };

  return (
    <>
      <UserMessage time="오후 2:20" photos={mixedPhotos}>
        오늘 공원에서 산책하고 병원도 다녀왔어
      </UserMessage>
      <AiMessage>
        사진 {mixedPhotos.length}장을 {CHECK_UNIT}장씩 나눠 확인했어요.
      </AiMessage>
      <div className="proposal" style={{ borderStyle: "solid", borderColor: "var(--color-border)" }}>
        <strong>사진 확인</strong>
        <ul className="list">
          {batches.map((batch, i) => {
            const first = i * CHECK_UNIT + 1;
            return (
              <li key={first} className="row between small" style={{ minHeight: 36 }}>
                <span className="num">
                  {first}~{first + batch.length - 1}번 사진
                </span>
                {i === FAILED_BATCH && !retried ? (
                  <span className="row">
                    <span className="badge">확인 실패</span>
                    <button className="btn btn-outline btn-sm" type="button" onClick={() => setRetried(true)}>
                      이 사진만 다시 확인
                    </button>
                  </span>
                ) : (
                  <span className="badge badge-info">확인 완료</span>
                )}
              </li>
            );
          })}
        </ul>
        {!retried && <p className="help">확인하지 못한 사진이 2장 있어 아직 나누지 않았어요. 다시 확인해도 사진이 두 번 저장되지 않아요.</p>}
      </div>

      {retried && (
        <AiMessage>
          서로 다른 상황 같아서 {proposal.length}개로 나눠봤어요. 맞는지 확인해 주세요. 7번 사진은 어느 쪽인지 확실하지 않아요.
        </AiMessage>
      )}

      {retried && state === "ask" && (
        <div className={`proposal ${styles.board}`}>
          <div className="row between">
            <strong>상황 {groups.length}개</strong>
            <CardStatus state="draft" />
          </div>
          <p className="help">사진을 눌러 고른 뒤 다른 상황으로 옮기거나 따로 나눌 수 있어요.</p>
          {groups.map((g, i) => (
            <section key={g.id} className={styles.group} aria-label={`상황 ${i + 1}`}>
              <div className="row between">
                <strong className="num">
                  상황 {i + 1} · {g.photoIds.length}장
                </strong>
                {picked.some((id) => !g.photoIds.includes(id)) && (
                  <button className="btn btn-outline btn-sm" type="button" onClick={() => move(g)}>
                    고른 사진을 여기로
                  </button>
                )}
              </div>
              <div className={styles.photos}>
                {photosOf(g).map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    className={styles.photo}
                    aria-pressed={picked.includes(p.id)}
                    aria-label={`${numberOf(p)}번 사진 ${p.label}${p.id === UNSURE ? ", 확인 필요" : ""}`}
                    onClick={() => setPicked((xs) => (xs.includes(p.id) ? xs.filter((x) => x !== p.id) : [...xs, p.id]))}
                  >
                    <PhotoThumb photo={p} />
                    <span className="tiny num">
                      {numberOf(p)}번{p.id === UNSURE && " 확인 필요"}
                    </span>
                  </button>
                ))}
              </div>
              <div className="field">
                <label htmlFor={`group-text-${g.id}`}>설명 (선택)</label>
                <input id={`group-text-${g.id}`} className="input" value={g.text} onChange={(e) => patch(g.id, { text: e.target.value })} />
              </div>
              <div className="chip-row" role="group" aria-label={`상황 ${i + 1} 활동`}>
                {[...activityTypes, null].map((t) => (
                  <button key={t ?? "none"} type="button" className={`chip${g.activity === t ? " is-on" : ""}`} aria-pressed={g.activity === t} onClick={() => patch(g.id, { activity: t })}>
                    {t ? categories[t].label : "활동 없음"}
                  </button>
                ))}
              </div>
            </section>
          ))}
          <div className="row">
            <button
              className="btn btn-secondary btn-sm"
              type="button"
              disabled={picked.length === 0 || picked.length === mixedPhotos.length}
              onClick={() => move({ id: `new-${picked[0]}`, text: "", activity: null, photoIds: [] })}
            >
              고른 사진 {picked.length}장 따로 나누기
            </button>
            <button className="btn btn-secondary btn-sm" type="button" disabled={groups.length < 2} onClick={merge}>
              모두 하나로 합치기
            </button>
          </div>
          <div className="row">
            <button className="btn btn-primary btn-sm" type="button" onClick={save}>
              이대로 저장하기
            </button>
            <button className="btn btn-ghost btn-sm" type="button" onClick={() => setState("cancelled")}>
              저장 안 함
            </button>
          </div>
          <p className="help">확인하기 전에는 게시물도 활동도 저장하지 않아요. 사진이 여러 장이어도 활동은 상황마다 1회로 세요.</p>
        </div>
      )}

      {state === "saved" && (
        <>
          <AiMessage>게시물 {groups.length}개로 저장했어요.</AiMessage>
          {groups.map((g) => (
            <SavedCard
              key={g.id}
              title={`게시물 1개 (사진 ${g.photoIds.length}장)${g.activity ? ` · ${categories[g.activity].label} 1건` : ""}`}
              rows={[
                ["설명", g.text.trim() || <span className="muted">없음</span>],
                ["활동", g.activity ? <CatChip cat={g.activity} /> : <span className="muted">만들지 않음</span>],
                [
                  "활동일",
                  <span key="d" className="row" style={{ gap: 6 }}>
                    12월 10일 (목) <span className="badge">게시일 기본값</span>
                  </span>,
                ],
              ]}
              href={postHref(`mix-${g.id}`)}
              hrefLabel="피드에서 보기·수정"
              deletedNote="게시물과 활동을 삭제했어요."
              onDelete={() => removeSaved(g.id)}
            />
          ))}
        </>
      )}
      {state === "cancelled" && <AiMessage>저장하지 않았어요. 올린 사진도 남기지 않아요.</AiMessage>}
    </>
  );
}
