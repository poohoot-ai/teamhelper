"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../../_components/Icon";
import { AiMessage, CardStatus, Rows } from "./parts";
import styles from "./document.module.css";

/** 예시 문서에서 가려야 하는 정보. 자동 검사가 이름을 놓친 상황이다 */
const secrets = [
  { id: "name", label: "보호자 이름", value: "김○○", auto: false },
  { id: "phone", label: "연락처", value: "010-0000-0000", auto: true },
  { id: "address", label: "주소", value: "서울시 ○○구 ○○로 00", auto: true },
];
const autoMasked = secrets.filter((s) => s.auto).map((s) => s.id);

type Step = "prepare" | "held" | "review" | "saved" | "cancelled";
type Values = { date: string; hospital: string; summary: string; weight: string; medicine: string };

const extracted: Values = { date: "2026-11-15", hospital: "튼튼동물병원", summary: "종합백신(DHPPL) 2차 접종", weight: "4.1", medicine: "" };
const blank: Values = { date: "", hospital: "", summary: "", weight: "", medicine: "" };

const fields: { name: keyof Values; label: string; type: "date" | "text" | "number"; required?: boolean }[] = [
  { name: "date", label: "진료일", type: "date", required: true },
  { name: "hospital", label: "병원", type: "text", required: true },
  { name: "summary", label: "진료 내용", type: "text", required: true },
  { name: "weight", label: "몸무게 (kg)", type: "number" },
  { name: "medicine", label: "처방", type: "text" },
];

/**
 * 진료 문서: 직접 가리기·자르기·동의 → 전송 전 검사 → 추출값 검토(또는 직접 입력) → 같은 방문 확인 → 승인
 * (FR-021, FR-023, FR-048, FR-052, FR-054, FR-055, FR-057, NFR-007, NFR-008)
 */
export function DocumentSession() {
  const [step, setStep] = useState<Step>("prepare");
  const [masked, setMasked] = useState(autoMasked);
  const [cropped, setCropped] = useState(false); // 보호자 정보가 있는 부분을 잘라냈는지
  const [consent, setConsent] = useState(false);
  const [manual, setManual] = useState(false);
  const [values, setValues] = useState(extracted);
  const [visit, setVisit] = useState<"same" | "other" | null>(null); // 같은 날 병원 방문 기록과 같은 방문인지 (FR-054)

  const safe = cropped || secrets.every((s) => masked.includes(s.id));
  // 진료일과 병원이 기존 방문 활동과 같을 때만 같은 방문인지 묻는다
  const hasCandidate = values.date === "2026-11-15" && values.hospital.trim() === "튼튼동물병원";

  const openReview = (byHand: boolean) => {
    setManual(byHand);
    setValues(byHand ? blank : extracted);
    setVisit(null);
    setStep("review");
  };

  const retake = () => {
    setMasked(autoMasked);
    setCropped(false);
    setConsent(false);
  };

  const fallback = (
    <>
      <button className="btn btn-secondary btn-sm" type="button" onClick={() => openReview(true)}>
        이미지 없이 직접 입력
      </button>
      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setStep("cancelled")}>
        취소
      </button>
    </>
  );

  return (
    <>
      <div className="msg msg-user">
        <span className="msg-time">오후 3:02</span>
        <div className="bubble row">
          <Icon name="file" /> 진료 문서 1장
          <span className="muted small">원본은 대화에 남지 않아요</span>
        </div>
      </div>
      <AiMessage>보내기 전에 개인정보를 가려 주세요. 연락처와 주소는 먼저 가려뒀어요. 진단서·검사결과지·처방전마다 읽을 수 있는 항목이 달라요.</AiMessage>

      <div className="proposal" style={step === "prepare" || step === "held" ? undefined : { borderStyle: "solid", borderColor: "var(--color-border)" }}>
        <strong>1. 개인정보 가리기</strong>
        {step === "prepare" && (
          <>
            <div className={styles.paper} role="group" aria-label="문서 미리보기">
              <span>진료일 2026-11-15 · 튼튼동물병원</span>
              <span>종합백신(DHPPL) 2차 접종 · 체중 4.1kg</span>
              {cropped ? (
                <span className={styles.cropped}>보호자 정보 부분을 잘라냈어요</span>
              ) : (
                secrets.map((s) => {
                  const on = masked.includes(s.id);
                  return (
                    <span key={s.id} className={styles.line}>
                      <span>
                        {s.label} <span className={on ? styles.masked : undefined}>{on ? "가려진 내용" : s.value}</span>
                      </span>
                      <button
                        className="btn btn-ghost btn-sm"
                        type="button"
                        aria-label={`${s.label} ${on ? "가림 풀기" : "가리기"}`}
                        onClick={() => setMasked((xs) => (on ? xs.filter((x) => x !== s.id) : [...xs, s.id]))}
                      >
                        {on ? "가림 풀기" : "가리기"}
                      </button>
                    </span>
                  );
                })
              )}
            </div>
            <div className="row">
              <button className="btn btn-outline btn-sm" type="button" onClick={() => setCropped((v) => !v)}>
                <Icon name="scissors" size={16} /> {cropped ? "자르기 취소" : "보호자 정보 잘라내기"}
              </button>
              <button className="btn btn-outline btn-sm" type="button" onClick={retake}>
                <Icon name="camera" size={16} /> 다시 찍기
              </button>
            </div>
            <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>가린 이미지를 외부 AI로 보내 진료일·병원·검사·처방·소견을 읽는 데 동의해요.</span>
            </label>
            <div className="row">
              <button className="btn btn-primary btn-sm" type="button" disabled={!consent} onClick={() => (safe ? openReview(false) : setStep("held"))}>
                검사하고 읽기
              </button>
              {fallback}
            </div>
          </>
        )}
        {step === "held" && (
          <>
            <div className="notice is-warm" role="alert">
              <Icon name="shield" />
              <span>
                <b>외부 AI로 보내지 않았어요.</b> 이름처럼 보이는 글자가 남아 있어요. 동의했더라도 개인정보가 남아 있으면 보내지 않아요.
              </span>
            </div>
            <div className="row">
              <button className="btn btn-primary btn-sm" type="button" onClick={() => setStep("prepare")}>
                더 가리기
              </button>
              {fallback}
            </div>
          </>
        )}
        {step === "cancelled" && <p className="help">취소했어요.</p>}
        {(step === "review" || step === "saved") && (
          <p className="help">{manual ? "이미지는 외부 AI로 보내지 않고 폐기했어요." : "검사를 통과한 이미지에서 필요한 항목만 읽었어요."}</p>
        )}
      </div>

      {(step === "review" || step === "saved") && (
        <form
          className={`proposal${step === "saved" ? " is-saved" : ""}`}
          onSubmit={(e) => {
            e.preventDefault();
            if (!hasCandidate || visit) setStep("saved");
          }}
        >
          <div className="row between">
            <strong>{manual ? "2. 진료 내용 직접 입력" : "2. 읽은 내용 검토"}</strong>
            <span className="row">
              <span className="badge">{manual ? "직접 입력" : "문서에서 읽음"}</span>
              <CardStatus state={step === "saved" ? "saved" : "draft"} />
            </span>
          </div>
          {step === "saved" ? (
            <Rows rows={fields.map((f) => [f.label, values[f.name].trim() || <span className="muted">미기록</span>])} />
          ) : (
            fields.map((f) => (
              <div className="field" key={f.name}>
                <label htmlFor={`doc-${f.name}`}>
                  {f.label} {f.required ? "(필수)" : "(선택)"}
                </label>
                <input
                  id={`doc-${f.name}`}
                  className="input"
                  type={f.type}
                  required={f.required}
                  {...(f.type === "number" ? { step: "0.1", min: "0.1" } : {})}
                  placeholder={f.required ? undefined : "비워두면 미기록"}
                  value={values[f.name]}
                  onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
                />
                {f.name === "medicine" && !manual && <span className="help">글자가 흐려 읽지 못했어요. 직접 입력하거나 비워두세요.</span>}
              </div>
            ))
          )}
          {step === "review" ? (
            <>
              {hasCandidate && (
                <fieldset className="stack" style={{ gap: "var(--space-2)", border: 0, padding: 0, margin: 0 }}>
                  <legend className="notice is-warm" style={{ marginBottom: "var(--space-2)" }}>
                    <Icon name="info" />
                    <span>같은 날 기록한 병원 방문이 있어요: “튼튼동물병원 다녀옴” (11월 15일 아침). 같은 방문인가요?</span>
                  </legend>
                  <label className="row small" style={{ flexWrap: "nowrap" }}>
                    <input type="radio" name="visit" checked={visit === "same"} onChange={() => setVisit("same")} />
                    <span>같은 방문이에요. 기존 활동에 연결해요 (병원 방문 횟수 그대로)</span>
                  </label>
                  <label className="row small" style={{ flexWrap: "nowrap" }}>
                    <input type="radio" name="visit" checked={visit === "other"} onChange={() => setVisit("other")} />
                    <span>다른 방문이에요. 병원 방문을 1회 새로 기록해요</span>
                  </label>
                </fieldset>
              )}
              <div className="row">
                <button className="btn btn-primary btn-sm" type="submit" disabled={hasCandidate && !visit}>
                  확인하고 저장하기
                </button>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => setStep("cancelled")}>
                  저장 안 함
                </button>
              </div>
              <p className="help">비워둔 값은 미기록으로 남겨요. 추측해서 채우지 않아요. 승인하기 전에는 병원 방문 횟수에 들어가지 않아요.</p>
            </>
          ) : (
            <p className="help">
              진료 이력에 저장하고 원본과 임시 파일을 폐기했어요.{" "}
              {hasCandidate && visit === "same" ? "기존 병원 방문 활동에 연결해 방문 횟수는 그대로예요." : "병원 방문 1회를 새로 기록했어요."}{" "}
              <Link href="/health" className="link">
                건강관리 보기
              </Link>
            </p>
          )}
        </form>
      )}
      {step === "cancelled" && <AiMessage>진료 기록을 저장하지 않았어요. 원본과 임시 파일은 폐기했어요.</AiMessage>}
    </>
  );
}
