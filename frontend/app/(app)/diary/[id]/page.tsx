"use client";

import Link from "next/link";
import { use, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { CatChip, PetName, Polaroid, Tape } from "../../../_components/ui";
import { diaries, fmtDate, petById, photos } from "../../../_mock/data";

export default function DiaryDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const d = diaries.find((x) => x.id === id) ?? diaries[0];
  const pet = petById(d.petId);
  const pics = d.photoIds.map((pid) => photos.find((p) => p.id === pid)!);
  const [evidence, setEvidence] = useState<null | { title: string; date: string }>(null);
  const memorial = pet.status !== "living";

  const Ev = ({ title, date }: { title: string; date: string }) => (
    <button type="button" className="evidence" onClick={() => setEvidence({ title, date })}>
      <Icon name="link" size={10} /> 근거
    </button>
  );

  return (
    <div className="stack-lg">
      <div className="row between">
        <Link href="/diary" className="btn btn-ghost btn-sm">
          <Icon name="left" size={18} /> 다이어리 목록
        </Link>
        <div className="row">
          <button className="btn btn-outline btn-sm" type="button" title="P1">
            <Icon name="download" size={16} /> PDF 저장
          </button>
          <button className="btn btn-outline btn-sm" type="button">
            <Icon name="pencil" size={16} /> 수정
          </button>
          <button className="btn btn-ghost btn-sm" type="button" aria-label="삭제">
            <Icon name="trash" size={16} />
          </button>
        </div>
      </div>

      <header className={`diary-cover${memorial ? " is-memorial-card" : ""}`}>
        <Tape pos="corner-tl" memorial={memorial} />
        <Tape pos="corner-tr" index={1} memorial={memorial} />
        <div className="cover-photo">
          <Polaroid photo={pics[0]} caption={pet.name} showPets={false} />
        </div>
        <div className="stack" style={{ gap: "var(--space-2)" }}>
          <span className="row">
            <PetName pet={pet} />
            {d.topic && <span className="badge badge-info">#{d.topic}</span>}
            <span className="badge">{d.pov}</span>
          </span>
          <h1>
            <span className="highlight">{d.title}</span>
          </h1>
          <p className="muted num">
            {fmtDate(d.from, true)} ~ {fmtDate(d.to)}
          </p>
          <p className="small muted">{fmtDate(d.created, true)}에 만들었어요 · 기록이 바뀌어도 이 다이어리는 자동으로 다시 쓰이지 않아요. 사진은 다이어리 전용 사본이라 사진첩에서 원본을 지워도 남아요.</p>
        </div>
      </header>

      <div className="diary-paper">
      <article className="diary-body">
        {memorial ? (
          <>
            <p>
              2019년 5월, 보리와 처음으로 바다에 갔다. 파도가 밀려올 때마다 뒷걸음질 치다가도 금세 다시 물가로 달려가던 모습이
              아직도 선명하다.
              <Ev title="보리랑 처음 간 바다" date="2019-05-04" />
            </p>
            <Polaroid photo={pics[0]} ratio="4 / 3" showPets={false} caption={pics[0].comment} />
            <p>
              돌아와서는 마당의 제일 좋아하던 자리에 누워 한참을 잤다. 그 자리에 비치던 햇살까지, 오래오래 기억하고 싶다.
              <Ev title="마당에서 제일 좋아하던 자리" date="2018-10-12" />
            </p>
          </>
        ) : (
          <>
            <h2>12월의 첫 번째 주</h2>
            <p>
              수요일, 초코는 유치원에서 친구들과 공놀이를 하며 하루를 보냈다. 집에 와서도 저녁 산책을 40분이나 하고 나서야 겨우
              잠들었다.
              <Ev title="유치원 공놀이 · 저녁 산책 40분" date="2026-12-03" />
            </p>
            {pics[1] && <Polaroid photo={pics[1]} ratio="4 / 3" showPets={false} caption={pics[1].comment} />}
            <p>
              금요일에는 전체 미용을 했다. 동그래진 얼굴을 보고 온 가족이 한참 웃었다. 초코는 그게 무슨 일인지도 모르고 꼬리만
              흔들었다.
              <Ev title="전체 미용" date="2026-12-05" />
            </p>
            <h2>첫눈 오는 날</h2>
            <Polaroid photo={pics[0]} ratio="4 / 3" showPets={false} caption={pics[0].comment} />
            <p>
              화요일 오후, 올해 첫눈이 내렸다. 초코는 50분 동안 눈밭을 누볐고, 집에 돌아왔을 때 코끝에는 아직 눈이 묻어
              있었다.
              <Ev title="첫눈 산책 50분" date="2026-12-09" />
            </p>
            <div className="card" style={{ font: "var(--text-body)" }}>
              <div className="card-head">
                <h3>이 기간의 기록</h3>
              </div>
              <div className="row">
                <CatChip cat="walk" label="산책 4회" />
                <CatChip cat="daycare" label="유치원 2회" />
                <CatChip cat="play" label="놀이 1회" />
                <CatChip cat="grooming" label="미용 1회" />
                <CatChip cat="health" label="체중 4.2kg" />
              </div>
            </div>
          </>
        )}
      </article>
      </div>

      {evidence && (
        <div className="modal-scrim" onClick={() => setEvidence(null)}>
          <div className="modal" role="dialog" aria-modal="true" aria-label="원본 기록" onClick={(e) => e.stopPropagation()}>
            <div className="row between">
              <h2>원본 기록</h2>
              <button className="icon-btn" type="button" aria-label="닫기" onClick={() => setEvidence(null)}>
                <Icon name="x" />
              </button>
            </div>
            <div className="list-row">
              <span className="date-box">
                <span className="tiny">{Number(evidence.date.slice(5, 7))}월</span>
                <b className="num">{Number(evidence.date.slice(8))}</b>
              </span>
              <div className="grow">
                <strong>{evidence.title}</strong>
                <div className="muted small">{fmtDate(evidence.date, true)} · 보호자 확인 완료</div>
              </div>
            </div>
            <p className="help">다이어리 문장은 확정된 기록을 바탕으로 만들었어요. 사실과 다르면 수정할 수 있어요.</p>
          </div>
        </div>
      )}
    </div>
  );
}
