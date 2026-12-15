"use client";

import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { usePet } from "../../../_components/MockState";
import { Modal } from "../../../_components/ui";
import { TODAY, ageText, speciesLabel, type HealthNote, type MedicalVisit, type Weight } from "../../../_mock/data";

type Props = { weights: Weight[]; notes: HealthNote[]; visits: MedicalVisit[]; onClose: () => void };

/** 건강기록 PDF 내보내기 (FR-037). 고른 기간의 저장된 기록만 담는다. */
export function ExportPdf({ weights, notes, visits, onClose }: Props) {
  const pet = usePet();
  const [from, setFrom] = useState("2026-09-01");
  const [to, setTo] = useState(TODAY);
  const [done, setDone] = useState(false);

  const inRange = (x: { date: string }) => x.date >= from && x.date <= to;
  const reversed = from > to;
  const w = weights.filter(inRange).length;
  const n = notes.filter(inRange).length;
  const v = visits.filter(inRange).length;
  const empty = w + n + v === 0;
  const error = reversed ? "종료일이 시작일보다 빨라요. 기간을 확인해 주세요." : empty ? "이 기간에는 건강기록이 없어요. 기간을 바꿔주세요." : null;
  const rows = [
    ["반려동물 기본 정보", `${pet.name} · ${speciesLabel[pet.species]} · ${ageText(pet)}`],
    ["진료 이력", `${v}건`],
    ["몸무게", w > 1 ? `${w}건 + 변화 그래프` : `${w}건`],
    ["건강 메모", `${n}건`],
  ];

  if (done)
    return (
      <Modal label="건강기록 PDF 완료" onClose={onClose}>
        <h2>PDF를 만들었어요</h2>
        <div className="notice" role="status">
          <Icon name="check" />
          <span>
            {from.replaceAll("-", ".")} ~ {to.replaceAll("-", ".")} 건강기록이에요. 건강 정보가 담겨 있으니 보낼 곳을 확인해 주세요.
          </span>
        </div>
        <p className="help">목업에서는 실제 파일을 만들지 않아요.</p>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn btn-primary" type="button" onClick={onClose}>
            확인
          </button>
        </div>
      </Modal>
    );

  return (
    <Modal label="건강기록 PDF 내보내기" onClose={onClose}>
      <h2>건강기록 PDF 내보내기</h2>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          if (!error) setDone(true);
        }}
      >
        <div className="grid-2">
          <div className="field">
            <label htmlFor="pdf-from">시작일</label>
            <input id="pdf-from" className="input" type="date" required max={TODAY} value={from} onChange={(e) => setFrom(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="pdf-to">종료일</label>
            <input id="pdf-to" className="input" type="date" required max={TODAY} value={to} onChange={(e) => setTo(e.target.value)} />
          </div>
        </div>
        {error ? (
          <span className="help is-error" role="alert">
            {error}
          </span>
        ) : (
          <ul className="card" style={{ background: "var(--color-surface-muted)" }} aria-label="PDF에 담기는 내용">
            {rows.map(([k, val]) => (
              <li key={k} className="row between small" style={{ padding: "4px 0" }}>
                <span className="muted">{k}</span>
                <b className="num">{val}</b>
              </li>
            ))}
          </ul>
        )}
        <p className="help">저장된 기록만 담아요. 진단서 원본은 보관하지 않아 들어가지 않고, 진단이나 처방을 추측해 적지 않아요.</p>
        <div className="row" style={{ justifyContent: "flex-end" }}>
          <button className="btn btn-ghost" type="button" onClick={onClose}>
            취소
          </button>
          <button className="btn btn-primary" type="submit" disabled={error !== null}>
            <Icon name="download" size={18} /> PDF 만들기
          </button>
        </div>
      </form>
    </Modal>
  );
}
