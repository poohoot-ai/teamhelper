"use client";

import { useEffect, useRef, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { ApiError } from "../../../_lib/api";
import { errorText, isNotFound } from "../../feed/_lib/feed";
import { openImage, renderMasked, resendDocument, uploadDocument } from "../_lib/documents";
import { addPhotos, PHOTO_TYPES } from "../_lib/photos";
import styles from "./document.module.css";
import { DocumentSession } from "./DocumentSession";
import { MaskEditor, type Edits } from "./MaskEditor";
import { AiMessage } from "./parts";

const noEdits: Edits = { masks: [], crop: null };

/**
 * 진료 문서 첨부: 고르기 → 가리기·자르기 → 동의 → 올리기 → 검사·검토 (FR-021, FR-048, NFR-007, NFR-008).
 * 가리기 전 이미지는 브라우저 메모리에만 있고 서버로 보내지 않는다.
 */
export function DocumentFlow({
  petId,
  initialDocumentId,
  getConversation,
  onConversationGone,
  onUploaded,
  onActive,
  onSettled,
  onClose,
}: {
  petId: string;
  /** 다른 화면에 다녀왔을 때 이어서 볼 문서 */
  initialDocumentId: string | null;
  getConversation: () => Promise<string>;
  /** 대화가 지워졌다. 다시 시도하면 새 대화에서 보낸다 */
  onConversationGone: () => void;
  onUploaded: (documentId: string) => void;
  /** 끝나지 않은 문서가 있는지. 끝나면 새 문서를 첨부할 수 있다 */
  onActive: (active: boolean) => void;
  /** 저장했으면 진료 기록 ID를, 취소했으면 아무것도 주지 않는다 */
  onSettled: (visitId?: string) => void;
  onClose: () => void;
}) {
  const [documentId, setDocumentId] = useState(initialDocumentId);
  const [step, setStep] = useState<"prepare" | "session">(initialDocumentId ? "session" : "prepare");
  const [round, setRound] = useState(0); // 다시 가려 보내면 검사 카드를 새로 띄운다
  const [image, setImage] = useState<HTMLCanvasElement | null>(null);
  const [edits, setEdits] = useState(noEdits);
  const [agreed, setAgreed] = useState<string | null>(null); // 동의한 문장. 문장이 바뀌면 다시 동의받는다
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const topRef = useRef<HTMLDivElement>(null);
  const sent = useRef<{ image: HTMLCanvasElement; edits: Edits; conversationId: string; key: string } | null>(null);

  useEffect(() => {
    topRef.current?.scrollIntoView({ block: "start" });
  }, [step, image]);

  const edited = edits.masks.length > 0 || edits.crop !== null;
  const consentText = edited
    ? "가린 이미지를 외부 AI로 보내 진료일·병원·검사·처방·소견을 읽는 데 동의해요."
    : "가릴 개인정보가 없는 것을 확인했어요. 이 이미지를 외부 AI로 보내 진료일·병원·검사·처방·소견을 읽는 데 동의해요.";
  const consent = agreed === consentText;

  const pick = async (file: File | undefined) => {
    if (!file) return;
    const { error: reason } = addPhotos([], [file]);
    if (reason) return setError(reason);
    setBusy(true);
    try {
      setImage(await openImage(file));
      setEdits(noEdits);
      setAgreed(null);
      setError("");
    } catch {
      setError("이미지를 열지 못했어요. 다른 사진을 골라 주세요.");
    } finally {
      setBusy(false);
    }
  };

  const showSession = () => {
    setRound((n) => n + 1);
    setStep("session");
  };

  const submit = async () => {
    if (!image || !consent) return;
    setBusy(true);
    setError("");
    try {
      const masked = await renderMasked(image, edits.masks, edits.crop);
      if (documentId) {
        try {
          await resendDocument(petId, documentId, masked);
        } catch (e) {
          // 앞서 보낸 이미지가 이미 접수됐거나 보관 시간이 지났다. 지금 상태를 보여준다
          if (!(e instanceof ApiError && ["invalid_status", "not_found"].includes(e.code))) throw e;
        }
      } else {
        const conversationId = await getConversation();
        const last = sent.current;
        // 같은 이미지를 다시 보낼 때는 같은 key를 써서 문서가 두 번 올라가지 않게 한다 (NFR-013)
        const same = last?.image === image && last.edits === edits && last.conversationId === conversationId;
        sent.current = same ? last : { image, edits, conversationId, key: crypto.randomUUID() };
        const { id } = await uploadDocument(petId, conversationId, masked, sent.current!.key);
        setDocumentId(id);
        onUploaded(id);
      }
      showSession();
    } catch (e) {
      if (!documentId && isNotFound(e)) {
        onConversationGone();
        setError("보내던 대화를 찾을 수 없어요. 다시 누르면 새 대화에서 보내요.");
      } else setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  if (step === "session")
    return (
      <div ref={topRef}>
        <DocumentSession
          key={round}
          petId={petId}
          documentId={documentId}
          onRemask={() => {
            setAgreed(null);
            setError("");
            setStep("prepare");
          }}
          onActive={onActive}
          onSettled={onSettled}
        />
      </div>
    );

  return (
    <div className="chat-inner" ref={topRef}>
      <AiMessage>
        {documentId
          ? "남은 개인정보를 더 가리거나 다시 찍어 주세요."
          : "진단서·검사결과지·처방전 사진을 올려 주세요. 문서마다 읽을 수 있는 항목이 달라요. 보내기 전에 보호자 이름, 연락처, 주소를 가려 주세요."}
      </AiMessage>
      <div className={`proposal ${styles.card}`}>
        <strong>개인정보 가리기</strong>
        <input
          ref={fileRef}
          type="file"
          accept={PHOTO_TYPES.join(",")}
          hidden
          aria-label="진료 문서 사진"
          onChange={(e) => {
            pick(e.target.files?.[0]);
            e.target.value = ""; // 같은 사진을 다시 골라도 알 수 있게 비운다
          }}
        />
        {image ? (
          <>
            <MaskEditor image={image} edits={edits} onChange={setEdits} disabled={busy} />
            <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
              <input type="checkbox" checked={consent} disabled={busy} onChange={(e) => setAgreed(e.target.checked ? consentText : null)} />
              <span>{consentText}</span>
            </label>
          </>
        ) : (
          <p className="small">사진은 한 장씩 보낼 수 있어요. 가리고 동의하기 전에는 이미지를 보내지 않아요.</p>
        )}
        {error && (
          <p className="help is-error" role="alert">
            {error}
          </p>
        )}
        <div className="row">
          {image && (
            <button className="btn btn-primary btn-sm" type="button" disabled={!consent || busy} onClick={submit}>
              {busy ? "보내는 중" : "검사하고 읽기"}
            </button>
          )}
          <button className={`btn btn-sm ${image ? "btn-outline" : "btn-primary"}`} type="button" disabled={busy} onClick={() => fileRef.current?.click()}>
            <Icon name="camera" size={16} /> {image ? "다시 찍기" : "문서 사진 고르기"}
          </button>
          {documentId ? (
            <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={showSession}>
              돌아가기
            </button>
          ) : (
            <>
              <button className="btn btn-secondary btn-sm" type="button" disabled={busy} onClick={showSession}>
                이미지 없이 직접 입력
              </button>
              <button className="btn btn-ghost btn-sm" type="button" disabled={busy} onClick={onClose}>
                취소
              </button>
            </>
          )}
        </div>
        <p className="help">개인정보가 남아 있으면 동의했더라도 외부 AI로 보내지 않아요. 문서 이미지는 처리한 뒤 폐기하고 대화에 남기지 않아요.</p>
      </div>
    </div>
  );
}
