import { AiMessage } from "./parts";

/**
 * 시작 안내의 입력 예시 (FR-018). P1인 사진 찾기·앨범 만들기는 P1을 시작할 때 넣는다.
 * 입력창에는 fill이 있으면 fill을 넣는다. soon은 아직 처리하지 못하는 입력이다. 기능이 연결되면 지운다.
 */
const examples: { icon: string; title: string; text: string; fill?: string; soon?: boolean }[] = [
  { icon: "🐾", title: "활동 기록", text: "오늘 저녁에 40분 산책했어" },
  { icon: "⚖️", title: "건강 기록", text: "오늘 몸무게 4.2kg이고 기침을 두 번 했어" },
  { icon: "🍇", title: "위험 음식 질문", text: "강아지가 포도 먹어도 돼?" },
  { icon: "🩺", title: "질병 정보 질문", text: "슬개골 탈구가 뭐야?", soon: true }, // #115
  { icon: "📷", title: "사진 등록", text: "사진과 함께 “공원에서 산책하다가 친구를 만났어”", fill: "공원에서 산책하다가 친구를 만났어" },
  { icon: "🗂️", title: "여러 상황 사진", text: "사진 10장과 함께 “공원에서 산책하고 병원도 다녀왔어”", fill: "공원에서 산책하고 병원도 다녀왔어" },
  { icon: "🗓️", title: "일정 등록", text: "다음 주 화요일 오후 3시에 발톱 정리 예약", soon: true }, // #77
];

/** 새 대화의 첫 화면. children은 서버가 만든 첫인사이고, 받지 못했으면 기본 인사를 보여준다 (FR-018) */
export function Welcome({ onPick, children }: { onPick: (text: string) => void; children?: React.ReactNode }) {
  return (
    <div className="chat-inner">
      {children || <AiMessage>안녕하세요! 오늘 있었던 일을 들려주시면 기록해 드릴게요.</AiMessage>}
      <p className="muted small">글이나 사진으로 알려주시면 기록해요. 여러 상황이 섞인 사진은 확인받고 저장해요.</p>
      <div className="suggest-grid">
        {examples.map((x) => (
          <button
            key={x.title}
            type="button"
            className="suggest-card"
            disabled={x.soon}
            style={x.soon ? { color: "var(--color-text-muted)", cursor: "default" } : undefined}
            onClick={() => onPick(x.fill ?? x.text)}
          >
            <b>
              <span aria-hidden="true">{x.icon}</span>
              {x.title}
              {x.soon && <span className="badge">준비 중</span>}
            </b>
            <span className="muted">{x.text}</span>
          </button>
        ))}
      </div>
      <p className="help">위험 음식과 질병의 일반 정보는 답해 드리지만, 진단·처방·투약량은 안내하지 않아요.</p>
    </div>
  );
}
