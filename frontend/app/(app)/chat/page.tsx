"use client";

import { use, useState } from "react";
import { Icon } from "../../_components/Icon";
import { Mascot, Modal, P1Badge } from "../../_components/ui";
import { MAX_PHOTOS, chatSessions, firstParam, type SearchParams } from "../../_mock/data";
import { sessionViews } from "./_components/sessions";

/** 챗봇 시작 안내·입력 예시 (FR-018). session은 같은 입력의 예시 대화 */
const examples = [
  { icon: "📷", title: "사진 등록", text: "(사진 첨부) 공원에서 산책하다가 친구를 만났어", session: "c1" },
  { icon: "🗂️", title: "여러 상황 사진", text: "(사진 10장 첨부) 오늘 공원에서 산책하고 병원도 다녀왔어", session: "c8" },
  { icon: "🐾", title: "활동 기록", text: "오늘 저녁에 40분 산책했어", session: "c1" },
  { icon: "⚖️", title: "건강 기록", text: "오늘 몸무게 4.2kg이고 기침을 두 번 했어", session: "c1" },
  { icon: "🗓️", title: "일정 등록", text: "다음 주 화요일 오후 3시에 발톱 정리 예약", session: "c5" },
  { icon: "🔎", title: "사진 찾기", text: "작년 여름 바다 사진 찾아줘", session: "c2", p1: true },
  { icon: "📖", title: "앨범 만들기", text: "지난 여행 사진으로 앨범 만들어줘", session: "c3", p1: true },
  { icon: "🍇", title: "위험 음식 질문", text: "강아지가 포도 먹어도 돼?", session: "c4" },
  { icon: "🩺", title: "질병 정보 질문", text: "슬개골 탈구가 뭐야?", session: "c7" },
];

/** 목업 전용: 말하는 동안 실시간으로 보여주는 전사문 예시 */
const LIVE_TRANSCRIPT = "오늘 저녁 8시쯤 동네 한 바퀴";

export default function ChatPage({ searchParams }: { searchParams: SearchParams }) {
  const requested = firstParam(use(searchParams).session);
  const [sessions, setSessions] = useState(chatSessions);
  const [active, setActive] = useState(requested && sessionViews[requested] ? requested : "new");
  const [input, setInput] = useState("");
  const [showSessions, setShowSessions] = useState(false);
  const [recording, setRecording] = useState(false);
  const [voice, setVoice] = useState<"done" | "failed" | "denied" | null>(null); // 음성 전사 결과 (FR-022)
  const [picking, setPicking] = useState<"open" | "over" | null>(null); // 사진 고르기. over = 10장을 넘김 (FR-035)
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const groups = Array.from(new Set(sessions.map((s) => s.group)));
  const isNew = active === "new";
  const SessionView = sessionViews[active];
  const deleting = sessions.find((s) => s.id === deletingId);

  const openSession = (id: string) => {
    setActive(id);
    setShowSessions(false);
    setInput("");
    setVoice(null);
    setPicking(null);
  };

  return (
    <div className="chat-layout">
      {/* 과거 대화 목록 (FR-025, FR-026) */}
      <aside className={`card chat-sessions${showSessions ? " is-open" : ""}`} aria-label="대화 목록">
        <strong className="row small">
          대화 목록 <P1Badge />
        </strong>
        <button className="btn btn-primary btn-block" type="button" onClick={() => openSession("new")}>
          <Icon name="plus" /> 새 대화
        </button>
        <div className="list">
          {groups.map((g) => (
            <div key={g}>
              <div className="session-group">{g}</div>
              {sessions
                .filter((s) => s.group === g)
                .map((s) => (
                  <div key={s.id} className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
                    <button type="button" className={`session-item${active === s.id ? " is-active" : ""}`} onClick={() => openSession(s.id)}>
                      <span className="grow ellipsis">{s.title}</span>
                      <span className="tiny num">
                        {Number(s.date.slice(5, 7))}.{Number(s.date.slice(8))}
                      </span>
                    </button>
                    <button type="button" className="icon-btn" aria-label={`${s.title} 대화 삭제`} onClick={() => setDeletingId(s.id)}>
                      <Icon name="trash" size={16} />
                    </button>
                  </div>
                ))}
            </div>
          ))}
        </div>
      </aside>

      <section className="card chat-main">
        <div className="row" style={{ padding: "var(--space-2) var(--space-4)", minHeight: 56, borderBottom: "1px solid var(--color-border)", flexWrap: "nowrap" }}>
          <button className="icon-btn chat-mobile-bar" type="button" aria-label="대화 목록" aria-expanded={showSessions} onClick={() => setShowSessions((v) => !v)}>
            <Icon name="chat" />
          </button>
          <h1 className="ellipsis" style={{ font: "var(--text-h3)" }}>
            {isNew ? "새 대화" : sessions.find((s) => s.id === active)?.title}
          </h1>
        </div>

        <div className="chat-scroll">
          <div className="chat-inner" key={active}>
            {SessionView ? (
              <SessionView />
            ) : (
              <div className="chat-welcome">
                <Mascot size={64} />
                <h2>무엇을 도와드릴까요?</h2>
                <p className="muted small">
                  사진과 활동, 건강, 일정은 알려주시면 바로 저장해요.
                  <br />
                  여러 상황이 섞인 사진과 진료 문서는 확인을 받은 뒤에 저장해요.
                </p>
                <div className="suggest-grid">
                  {examples.map((s) => (
                    <button key={s.title} type="button" className="suggest-card" onClick={() => setInput(s.text)}>
                      <b>
                        <span aria-hidden="true">{s.icon}</span>
                        {s.title}
                        {s.p1 && <P1Badge />}
                      </b>
                      <span className="muted">{s.text}</span>
                    </button>
                  ))}
                </div>
                <p className="help">위험 음식과 질병의 일반 정보는 답해 드리지만, 진단·처방·투약량은 안내하지 않아요.</p>
              </div>
            )}
          </div>
        </div>

        {/* 입력창: 사진+글 / 글 / 음성 (FR-022, FR-028) */}
        <div className="composer">
          <form
            className="composer-inner"
            onSubmit={(e) => {
              e.preventDefault();
              const match = examples.find((x) => x.text === input);
              if (match) openSession(match.session); // 목업: 예시 문장을 보내면 같은 예시 대화를 연다
            }}
          >
            {recording ? (
              <div className="composer-box" style={{ alignItems: "center", paddingLeft: "var(--space-4)" }} role="status">
                <span className="typing" aria-hidden="true">
                  <i />
                  <i />
                  <i />
                </span>
                <span className="stack" style={{ flex: 1, gap: 2 }}>
                  <span aria-live="polite">{LIVE_TRANSCRIPT}…</span>
                  <span className="muted tiny num">듣고 있어요 · 0:12 / 최대 0:30</span>
                </span>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => setRecording(false)}>
                  취소
                </button>
                <button
                  className="btn btn-ghost btn-sm"
                  type="button"
                  onClick={() => {
                    setRecording(false);
                    setVoice("failed");
                  }}
                >
                  인식 실패 <span className="badge">목업 확인용</span>
                </button>
                <button
                  className="btn btn-ghost btn-sm"
                  type="button"
                  onClick={() => {
                    setRecording(false);
                    setVoice("denied");
                  }}
                >
                  권한 거부 <span className="badge">목업 확인용</span>
                </button>
                <button
                  className="btn btn-primary btn-sm"
                  type="button"
                  onClick={() => {
                    setRecording(false);
                    setVoice("done");
                    setInput(`${LIVE_TRANSCRIPT} 30분 산책했어`);
                  }}
                >
                  멈춤
                </button>
              </div>
            ) : (
              <div className="composer-box">
                <button className="icon-btn" type="button" aria-label="사진 첨부" title={`사진 첨부 (한 번에 ${MAX_PHOTOS}장까지)`} onClick={() => setPicking("open")}>
                  <Icon name="camera" />
                </button>
                <button className="icon-btn" type="button" aria-label="진료 문서 첨부" title="진단서·검사결과지·처방전 첨부" onClick={() => openSession("c6")}>
                  <Icon name="file" />
                </button>
                <label className="sr-only" htmlFor="chat-input">
                  메시지 입력
                </label>
                <textarea
                  id="chat-input"
                  rows={1}
                  placeholder="메시지 입력"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                />
                <button
                  className="icon-btn"
                  type="button"
                  aria-label="음성으로 입력"
                  title="음성으로 입력"
                  onClick={() => {
                    setVoice(null);
                    setRecording(true);
                  }}
                >
                  <Icon name="mic" />
                </button>
                <button className="send-btn" type="submit" aria-label="보내기" disabled={!input.trim()}>
                  <Icon name="send" />
                </button>
              </div>
            )}
            {voice === "denied" ? (
              <p className="help is-error" role="alert">
                마이크를 쓸 수 없어요. 글로 입력하거나 브라우저 설정에서 마이크를 허용해 주세요.
              </p>
            ) : voice === "failed" ? (
              <p className="help is-error row" role="alert">
                음성을 알아듣지 못했어요. 다시 말하거나 글로 입력해 주세요. 음성 원본은 폐기했어요.
                <button className="btn btn-outline btn-sm" type="button" onClick={() => setRecording(true)}>
                  다시 말하기
                </button>
              </p>
            ) : (
              <p className="help" role={voice ? "status" : undefined}>
                {voice === "done"
                  ? "음성을 글로 바꿨어요. 확인하고 고친 뒤 보내주세요. 보내기 전에는 기록하지 않고, 음성 원본은 폐기했어요."
                  : "사진은 한 번에 10장, 음성은 30초까지 보낼 수 있어요. 진료 문서와 음성 원본은 처리한 뒤 바로 폐기해요."}
              </p>
            )}
          </form>
        </div>
      </section>

      {picking && (
        <Modal label="사진 고르기" onClose={() => setPicking(null)}>
          <span className="badge" style={{ justifySelf: "start" }}>
            목업 확인용
          </span>
          <h2>몇 장을 올릴까요?</h2>
          <p className="muted small">실제 서비스에서는 파일 선택 창이 열려요. 사진은 한 번에 {MAX_PHOTOS}장까지 올릴 수 있어요.</p>
          {picking === "over" && (
            <div className="notice is-warm" role="alert">
              <Icon name="info" />
              <span>11장을 골랐어요. 한 번에 {MAX_PHOTOS}장까지 올릴 수 있으니 나눠서 보내주세요. 아직 아무 사진도 올리지 않았어요.</span>
            </div>
          )}
          <div className="stack" style={{ gap: "var(--space-2)" }}>
            <button type="button" className="radio-card" onClick={() => openSession("c1")}>
              <strong>사진 2장 (한 상황)</strong>
            </button>
            <button type="button" className="radio-card" onClick={() => openSession("c8")}>
              <strong>사진 10장 (공원과 병원이 섞임)</strong>
            </button>
            <button type="button" className="radio-card" onClick={() => setPicking("over")}>
              <strong>사진 11장</strong>
            </button>
          </div>
        </Modal>
      )}

      {deleting && (
        <Modal label="대화 삭제" alert onClose={() => setDeletingId(null)}>
          <h2>대화를 삭제할까요?</h2>
          <p className="muted">“{deleting.title}” 대화만 삭제돼요. 저장한 피드 게시물·건강 기록·일정은 그대로 남아요.</p>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" type="button" onClick={() => setDeletingId(null)}>
              취소
            </button>
            <button
              className="btn btn-danger is-filled"
              type="button"
              onClick={() => {
                setSessions((xs) => xs.filter((x) => x.id !== deleting.id));
                if (active === deleting.id) setActive("new");
                setDeletingId(null);
              }}
            >
              삭제하기
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
