"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "../../_components/Icon";
import { CatChip, Mascot, PetAvatar, Polaroid, Tag } from "../../_components/ui";
import { chatSessions, petById, pets, photos, type Photo } from "../../_mock/data";

/** 챗봇 시작 안내·기록 입력 예시 (FR-012) */
const examples = [
  { icon: "📷", title: "사진 등록", text: "(사진 첨부) 오늘 공원에서 초코랑 산책하다가 친구를 만났어" },
  { icon: "🐾", title: "활동 기록", text: "오늘 저녁에 초코랑 나비랑 같이 40분 산책했어" },
  { icon: "⚖️", title: "건강 기록", text: "초코 오늘 체중 4.2kg 쟀어" },
  { icon: "🗓️", title: "일정 등록", text: "다음 주 화요일 오후 3시에 나비 발톱 정리 예약" },
  { icon: "📖", title: "다이어리 만들기", text: "지난주 여행 다녀온 거 일지 만들어놔" },
];

type ProposalState = "pending" | "saved" | "cancelled";
type DiaryStep = "ask-pet" | "preview" | "saved" | "cancelled";

/** 다이어리 초안용 플레이스홀더 사진 (지난주 속초 여행) */
const tripPhotos: Photo[] = [
  { ...photos[0], id: "t1", date: "2026-12-05", comment: "속초 바다 첫 입수", tags: ["바다"], hue: 195, scene: "🌊" },
  { ...photos[0], id: "t2", date: "2026-12-06", comment: "숙소 앞 모래사장", tags: ["모래"], hue: 40, scene: "🏖️" },
];

const photoJson = `{
  "pet_ids": ["choco"],
  "record_type": "activity",
  "activity_type": "walk",
  "date": "2026-12-09",
  "date_source": "user",
  "taken_at": "2026-12-09T17:20:00",
  "description": "첫눈 오는 날 산책, 코에 눈 묻힘",
  "duration_min": 50,
  "tags": ["첫눈", "코에눈"],
  "photo_ids": ["ph_381", "ph_382"]
}`;

function Status({ state, draft }: { state: ProposalState | DiaryStep; draft: string }) {
  if (state === "saved")
    return (
      <span className="badge badge-saved">
        <Icon name="check" size={12} /> 저장됨
      </span>
    );
  if (state === "cancelled") return <span className="badge">저장 안 함</span>;
  return (
    <span className="badge badge-proposal">
      <Icon name="pencil" size={12} /> {draft}
    </span>
  );
}

export default function ChatPage() {
  const [active, setActive] = useState<string>("c1");
  const [input, setInput] = useState("");
  const [photoProposal, setPhotoProposal] = useState<ProposalState>("pending");
  const [healthProposal, setHealthProposal] = useState<ProposalState>("pending");
  const [schedule, setSchedule] = useState<ProposalState>("pending");
  const [diaryStep, setDiaryStep] = useState<DiaryStep>("ask-pet");
  const [diaryPet, setDiaryPet] = useState<string | null>(null);
  const [showJson, setShowJson] = useState(false);
  const [showSessions, setShowSessions] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcribed, setTranscribed] = useState(false);
  const [petCtx, setPetCtx] = useState("choco");

  const groups = Array.from(new Set(chatSessions.map((s) => s.group)));
  const isNew = active === "new";
  const livingPets = pets.filter((p) => p.status === "living" && p.listed);

  const stopRecording = () => {
    setRecording(false);
    setTranscribed(true);
    setInput("오늘 저녁 8시쯤 초코랑 동네 한 바퀴 30분 산책했어");
  };

  return (
    <div className="chat-layout">
      {/* 과거 대화 목록 (FR-019, FR-020) */}
      <aside className={`card chat-sessions${showSessions ? " is-open" : ""}`}>
        <button
          className="btn btn-primary btn-block"
          type="button"
          onClick={() => {
            setActive("new");
            setShowSessions(false);
          }}
        >
          <Icon name="plus" /> 새 대화
        </button>
        <div className="list">
          {groups.map((g) => (
            <div key={g}>
              <div className="session-group">{g}</div>
              {chatSessions
                .filter((s) => s.group === g)
                .map((s) => (
                  <div key={s.id} className="row" style={{ flexWrap: "nowrap", gap: 0 }}>
                    <button
                      type="button"
                      className={`session-item${active === s.id ? " is-active" : ""}`}
                      onClick={() => {
                        setActive(s.id);
                        setShowSessions(false);
                      }}
                    >
                      <span className="grow ellipsis">{s.title}</span>
                    </button>
                    <button type="button" className="icon-btn" aria-label={`${s.title} 대화 삭제`} title="대화 삭제">
                      <Icon name="trash" size={16} />
                    </button>
                  </div>
                ))}
            </div>
          ))}
        </div>
        <p className="help">대화를 지워도 이미 저장한 사진·활동·다이어리·건강 기록은 남아요. 진단서 원본은 대화에도 남지 않아요.</p>
      </aside>

      <section className="card chat-main">
        {/* 상단: 기록 대상 반려동물 (FR-008) */}
        <div className="row between" style={{ padding: "var(--space-3) var(--space-4)", borderBottom: "1px solid var(--color-border)", flexWrap: "nowrap" }}>
          <div className="row" style={{ flexWrap: "nowrap", minWidth: 0 }}>
            <button className="icon-btn chat-mobile-bar" type="button" aria-label="과거 대화 목록" onClick={() => setShowSessions((v) => !v)}>
              <Icon name="menu" />
            </button>
            <strong className="ellipsis">{isNew ? "새 대화" : chatSessions.find((s) => s.id === active)?.title}</strong>
          </div>
          <div className="pet-context" role="group" aria-label="기록 대상 반려동물">
            {livingPets.map((p) => (
              <button
                key={p.id}
                type="button"
                className={`chip${petCtx === p.id ? " is-on" : ""}`}
                style={{ height: 32, paddingLeft: 4 }}
                onClick={() => setPetCtx(p.id)}
                aria-pressed={petCtx === p.id}
              >
                <PetAvatar pet={p} size={24} ring={false} />
                {p.name}
              </button>
            ))}
          </div>
        </div>

        <div className="chat-scroll">
          <div className="chat-inner">
            {isNew ? (
              <div className="chat-welcome">
                <Mascot size={64} />
                <h2>무엇을 기록해 볼까요?</h2>
                <p className="muted small">
                  사진과 한 줄 코멘트, 활동, 체중·진료, 일정을 글이나 음성으로 알려주세요.
                  <br />
                  크럼비가 정리한 내용을 확인하고 <b>저장하기</b>를 눌러야 기록돼요.
                  <br />
                  다이어리는 <b>“지난주 여행 다녀온 거 일지 만들어놔”</b>처럼 편하게 말하면 초안을 만들어 드려요.
                </p>
                <div className="suggest-grid">
                  {examples.map((s) => (
                    <button key={s.title} type="button" className="suggest-card" onClick={() => setInput(s.text)}>
                      <b>
                        <span aria-hidden="true">{s.icon}</span>
                        {s.title}
                      </b>
                      <span className="muted">{s.text}</span>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                {/* 1. 사진+글 → 구조화 초안 → 승인 (FR-013, FR-014, FR-022, FR-024, FR-026) */}
                <div className="msg msg-user">
                  <span className="msg-time">오후 6:12</span>
                  <div className="stack" style={{ gap: 6, justifyItems: "end" }}>
                    <div className="msg-photos">
                      <div style={{ transform: "rotate(-3deg)" }}>
                        <Polaroid photo={photos[0]} caption={null} showPets={false} />
                      </div>
                      <div style={{ transform: "rotate(2deg)" }}>
                        <Polaroid photo={{ ...photos[0], id: "x", hue: 215, scene: "⛄" }} caption={null} showPets={false} />
                      </div>
                    </div>
                    <div className="bubble">첫눈 오는 날 산책! 코에 눈 묻힘 ㅋㅋ 50분 정도 걸었어</div>
                  </div>
                </div>

                <div className="msg msg-ai">
                  <Mascot size={36} />
                  <div className="bubble">사진 2장과 코멘트를 산책 1건으로 정리했어요. 맞는지 확인하고 저장해 주세요.</div>
                </div>

                <div className={`proposal${photoProposal === "saved" ? " is-saved" : ""}`}>
                  <div className="row between">
                    <Status state={photoProposal} draft="기록 초안" />
                    <span className="muted tiny">사진 2장 · 활동 1건</span>
                  </div>
                  <dl>
                    <dt>반려동물</dt>
                    <dd>
                      <PetAvatar pet={petById("choco")} size={20} ring={false} /> 초코
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="반려동물 수정">
                      <Icon name="pencil" size={16} />
                    </button>

                    <dt>활동</dt>
                    <dd>
                      <CatChip cat="walk" /> 50분
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="활동 수정">
                      <Icon name="pencil" size={16} />
                    </button>

                    <dt>활동일</dt>
                    <dd>
                      2026년 12월 9일 (수) <span className="badge badge-info">사진 촬영일 적용</span>
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="활동일 수정">
                      <Icon name="pencil" size={16} />
                    </button>

                    <dt>촬영일</dt>
                    <dd>
                      12월 9일 오후 5:20 <span className="badge">사진 정보(EXIF) · 참고값</span>
                    </dd>
                    <span />

                    <dt>코멘트</dt>
                    <dd>첫눈 오는 날 산책, 코에 눈 묻힘</dd>
                    <button className="icon-btn edit" type="button" aria-label="코멘트 수정">
                      <Icon name="pencil" size={16} />
                    </button>

                    <dt>주제 태그</dt>
                    <dd>
                      <Tag>첫눈</Tag> <Tag>코에눈</Tag>
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="태그 수정">
                      <Icon name="pencil" size={16} />
                    </button>
                  </dl>
                  <button type="button" className="btn btn-ghost btn-sm" style={{ justifySelf: "start" }} onClick={() => setShowJson((v) => !v)} aria-expanded={showJson}>
                    <Icon name={showJson ? "down" : "right"} size={16} /> 저장될 구조화 정보(JSON) {showJson ? "접기" : "보기"}
                  </button>
                  {showJson && (
                    <pre
                      className="small"
                      style={{
                        margin: 0,
                        padding: "var(--space-3)",
                        borderRadius: "var(--radius-md)",
                        background: "var(--color-surface-muted)",
                        overflowX: "auto",
                        fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                      }}
                    >
                      {photoJson}
                    </pre>
                  )}
                  {photoProposal === "pending" && (
                    <div className="row">
                      <button className="btn btn-primary btn-sm" type="button" onClick={() => setPhotoProposal("saved")}>
                        저장하기
                      </button>
                      <button className="btn btn-secondary btn-sm" type="button">
                        수정
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setPhotoProposal("cancelled")}>
                        저장 안 함
                      </button>
                    </div>
                  )}
                  {photoProposal === "pending" && <p className="help">태그는 활동 횟수로 세지 않아요. 날짜를 말하지 않으면 올린 날(게시일)이 활동일이 돼요.</p>}
                  {photoProposal === "cancelled" && <p className="help">저장하지 않았어요. 사진은 사진첩에 추가되지 않아요.</p>}
                  {photoProposal === "saved" && <p className="help">사진첩·캘린더·통계에 반영했어요.</p>}
                </div>

                {/* 2. 음성 입력(STT) + 건강 기록 (FR-037, FR-058) */}
                <div className="msg msg-user">
                  <span className="msg-time">오후 6:15</span>
                  <div className="stack" style={{ gap: 4, justifyItems: "end" }}>
                    <span className="badge">
                      <Icon name="mic" size={12} /> 음성 입력 · 전사문 확인함
                    </span>
                    <div className="bubble">초코 아까 병원 가기 전에 체중 재니까 4.2킬로였어</div>
                  </div>
                </div>
                <div className={`proposal${healthProposal === "saved" ? " is-saved" : ""}`}>
                  <div className="row between">
                    <Status state={healthProposal} draft="건강 기록 초안" />
                  </div>
                  <dl>
                    <dt>반려동물</dt>
                    <dd>
                      <PetAvatar pet={petById("choco")} size={20} ring={false} /> 초코
                    </dd>
                    <span />
                    <dt>항목</dt>
                    <dd>
                      <CatChip cat="health" label="체중" /> <b className="num">4.2 kg</b>
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="측정값 수정">
                      <Icon name="pencil" size={16} />
                    </button>
                    <dt>측정일</dt>
                    <dd>
                      2026년 12월 10일 (목) <span className="badge">게시일 기본값</span>
                    </dd>
                    <button className="icon-btn edit" type="button" aria-label="측정일 수정">
                      <Icon name="pencil" size={16} />
                    </button>
                  </dl>
                  {healthProposal === "pending" && (
                    <div className="row">
                      <button className="btn btn-primary btn-sm" type="button" onClick={() => setHealthProposal("saved")}>
                        저장하기
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setHealthProposal("cancelled")}>
                        저장 안 함
                      </button>
                    </div>
                  )}
                  {healthProposal === "saved" && <p className="help">건강관리 체중 그래프에 반영했어요.</p>}
                  {healthProposal === "cancelled" && <p className="help">저장하지 않았어요.</p>}
                </div>

                {/* 3. 일정 등록 (FR-047, FR-055) */}
                <div className="msg msg-user">
                  <span className="msg-time">오후 6:18</span>
                  <div className="bubble">다음 주 화요일 11시에 초코 종합백신 3차 맞으러 가</div>
                </div>
                <div className={`proposal${schedule === "saved" ? " is-saved" : ""}`}>
                  <div className="row between">
                    <Status state={schedule} draft="일정 초안" />
                  </div>
                  <dl>
                    <dt>일정</dt>
                    <dd>
                      <CatChip cat="vet" dashed /> 종합백신 3차
                    </dd>
                    <span />
                    <dt>날짜</dt>
                    <dd>2026년 12월 15일 (화) 오전 11:00</dd>
                    <span />
                    <dt>알림</dt>
                    <dd>하루 전 오후 8시 · 인앱 + 외부 알림</dd>
                    <span />
                  </dl>
                  {schedule === "pending" && (
                    <div className="row">
                      <button className="btn btn-primary btn-sm" type="button" onClick={() => setSchedule("saved")}>
                        캘린더에 추가하기
                      </button>
                      <button className="btn btn-ghost btn-sm" type="button" onClick={() => setSchedule("cancelled")}>
                        저장 안 함
                      </button>
                    </div>
                  )}
                  {schedule === "pending" && (
                    <p className="help">
                      알림 방식은 <Link href="/settings/notifications" style={{ color: "var(--color-primary)", fontWeight: 600 }}>알림 설정</Link>에서 바꿀 수 있어요.
                    </p>
                  )}
                  {schedule === "saved" && <p className="help">예정 일정으로 추가했어요. 완료 확인 전까지는 통계에 들어가지 않아요.</p>}
                </div>

                {/* 4. 자연어 다이어리 요청 → 대상 확인 → 초안 미리보기 → 승인 저장 (FR-031~FR-033) */}
                <div className="msg msg-user">
                  <span className="msg-time">오후 6:20</span>
                  <div className="bubble">지난주 여행 다녀온 거 일지 만들어놔</div>
                </div>
                <div className="msg msg-ai">
                  <Mascot size={36} />
                  <div className="bubble">
                    지난주(<b>11월 30일 ~ 12월 6일</b>)의 <b>여행</b> 기록으로 다이어리를 만들게요. 누구의 다이어리를 만들까요?
                    <div className="row" style={{ marginTop: "var(--space-2)" }}>
                      {livingPets.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          className={`chip${diaryPet === p.id ? " is-on" : ""}`}
                          style={{ paddingLeft: 4 }}
                          disabled={diaryStep !== "ask-pet"}
                          onClick={() => {
                            setDiaryPet(p.id);
                            setDiaryStep("preview");
                          }}
                        >
                          <PetAvatar pet={p} size={24} ring={false} /> {p.name}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {diaryStep !== "ask-pet" && diaryPet && (
                  <>
                    <div className="msg msg-ai">
                      <Mascot size={36} />
                      <div className="bubble">
                        {petById(diaryPet).name}의 지난주 확정 기록 9건을 살펴보고, 여행과 관련된 4건으로 초안을 만들었어요.
                        <span className="muted small" style={{ display: "block" }}>
                          #여행 태그가 없는 “속초 바다에 다녀왔다” 기록도 포함했어요.
                        </span>
                      </div>
                    </div>
                    <div className={`proposal${diaryStep === "saved" ? " is-saved" : ""}`}>
                      <div className="row between">
                        <Status state={diaryStep} draft="다이어리 미리보기" />
                        <span className="muted tiny">근거 기록 4건 · 사진 2장</span>
                      </div>
                      <strong className="section-hand" style={{ fontSize: "1.25rem" }}>
                        {petById(diaryPet).name}의 첫 바다, 속초 여행
                      </strong>
                      <span className="muted small num">2026.11.30 ~ 2026.12.06 · 주제: 여행 · 보호자 시점</span>
                      <div className="msg-photos" style={{ justifyContent: "flex-start" }}>
                        {tripPhotos.map((p, i) => (
                          <div key={p.id} style={{ transform: `rotate(${i ? 2 : -3}deg)` }}>
                            <Polaroid photo={p} caption={p.comment} showPets={false} />
                          </div>
                        ))}
                      </div>
                      <p style={{ font: "var(--text-body)" }}>
                        토요일 아침, 차를 타고 속초에 갔다. 바다를 처음 본 {petById(diaryPet).name}는 파도가 밀려올 때마다 뒷걸음질 치다가도 금세 다시 물가로
                        달려갔다. 일요일에는 숙소 앞 모래사장을 한참 뛰어다니고 돌아오는 차에서 내내 잤다.
                      </p>
                      {diaryStep === "preview" && (
                        <div className="row">
                          <button className="btn btn-primary btn-sm" type="button" onClick={() => setDiaryStep("saved")}>
                            다이어리 저장하기
                          </button>
                          <button className="btn btn-secondary btn-sm" type="button">
                            <Icon name="pencil" size={16} /> 본문 수정
                          </button>
                          <button className="btn btn-ghost btn-sm" type="button">
                            다시 만들기
                          </button>
                          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setDiaryStep("cancelled")}>
                            저장 안 함
                          </button>
                        </div>
                      )}
                      {diaryStep === "preview" && <p className="help">아직 저장 전이라 다이어리 목록에는 나타나지 않아요. 확정된 기록에 없는 내용은 사실로 쓰지 않아요.</p>}
                      {diaryStep === "saved" && (
                        <p className="help">
                          다이어리에 저장했어요. 사진은 다이어리 전용 사본으로 따로 보관돼요.{" "}
                          <Link href="/diary" style={{ color: "var(--color-primary)", fontWeight: 600 }}>
                            다이어리 보기
                          </Link>
                        </p>
                      )}
                      {diaryStep === "cancelled" && <p className="help">초안을 저장하지 않았어요.</p>}
                    </div>
                  </>
                )}
              </>
            )}
          </div>
        </div>

        {/* 입력창: 사진+글 / 글 / 음성(STT) (FR-013, FR-058) */}
        <div className="composer">
          <div className="composer-inner">
            {!isNew && !recording && (
              <div className="chip-row">
                {examples.map((s) => (
                  <button key={s.title} className="chip" type="button" onClick={() => setInput(s.text)}>
                    {s.icon} {s.title}
                  </button>
                ))}
              </div>
            )}
            {recording ? (
              <div className="composer-box" style={{ alignItems: "center", paddingLeft: "var(--space-4)" }} role="status">
                <span className="typing" aria-hidden="true">
                  <i />
                  <i />
                  <i />
                </span>
                <span className="grow">듣고 있어요… 말을 마치면 멈춤을 눌러주세요.</span>
                <button className="btn btn-ghost btn-sm" type="button" onClick={() => setRecording(false)}>
                  취소
                </button>
                <button className="btn btn-primary btn-sm" type="button" onClick={stopRecording}>
                  멈춤
                </button>
              </div>
            ) : (
              <div className="composer-box">
                <button className="icon-btn" type="button" aria-label="사진 첨부" title="사진 첨부">
                  <Icon name="camera" />
                </button>
                <button className="icon-btn" type="button" aria-label="진료 문서 첨부" title="진단서·진료기록부·처방전 첨부">
                  <Icon name="file" />
                </button>
                <label className="sr-only" htmlFor="chat-input">
                  메시지 입력
                </label>
                <textarea
                  id="chat-input"
                  rows={1}
                  placeholder={`${petById(petCtx).name}의 오늘을 알려주세요`}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                />
                <button
                  className="icon-btn"
                  type="button"
                  aria-label="음성으로 입력"
                  title="음성으로 입력"
                  onClick={() => {
                    setTranscribed(false);
                    setRecording(true);
                  }}
                >
                  <Icon name="mic" />
                </button>
                <button className="send-btn" type="button" aria-label="보내기">
                  <Icon name="send" />
                </button>
              </div>
            )}
            {transcribed && !recording ? (
              <p className="help" style={{ textAlign: "center" }}>
                <Icon name="mic" size={12} /> 음성을 글로 바꿨어요. 내용을 확인·수정한 뒤 보내주세요. 음성 원본은 바로 폐기했어요.
              </p>
            ) : (
              <p className="help" style={{ textAlign: "center" }}>
                <Icon name="shield" size={12} /> 진단서 원본과 음성 원본은 처리 후 바로 폐기되며 대화에도 남지 않아요. 마이크를 쓸 수 없으면 글로 입력해 주세요.
              </p>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
