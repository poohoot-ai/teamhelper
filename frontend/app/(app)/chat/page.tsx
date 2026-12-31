"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "../../_components/Icon";
import { EmptyState } from "../../_components/ui";
import { ApiError } from "../../_lib/api";
import { useSession } from "../../_lib/session";
import { AiMessage, FailedCard, MessageView, UserMessage } from "./_components/parts";
import { Welcome } from "./_components/Welcome";
import { DocumentFlow } from "./_components/DocumentFlow";
import { LocalPhotos } from "./_components/LocalPhotos";
import { fetchMessages, isRejected, MAX_LENGTH, mergeMessages, openConversation, sendMessage, type Message } from "./_lib/chat";
import { addPhotos, cancelUpload, MAX_PHOTOS, PHOTO_TYPES, uploadPhotos } from "./_lib/photos";

/**
 * 보내는 중이거나 저장에 실패한 글과 사진. key는 다시 시도해도 그대로 쓴다.
 * uploadId가 있으면 사진은 이미 올렸으므로 다시 올리지 않는다.
 */
type Pending = {
  content: string;
  files: File[];
  key: string;
  uploadKey: string;
  uploadId: string | null;
  failed?: { reason: string; editable: boolean };
};

const isGone = (error: unknown) => error instanceof ApiError && error.code === "not_found";

/** 진료 문서 첨부는 아직 예시 값을 읽어 숨긴다. 문서 읽기와 개인정보 확인을 연결한 뒤 켠다 (#75, #76, FR-048) */
const DOCUMENT_ENABLED = false;

/** AI 챗봇: 글, 사진, 진료 문서로 기록하고 저장 결과를 확인한다 (FR-018, FR-028, FR-035, FR-045, FR-048) */
export default function ChatPage() {
  const { me } = useSession();
  const petId = me.pet_id ?? "";
  // 피드나 건강관리에 다녀와도 같은 탭에서는 대화가 이어지게 한다
  const storageKey = `crumbie-chat-${me.id}`;
  const documentKey = `crumbie-document-${me.id}`; // 처리 중인 진료 문서 ID. 이미지와 내용은 남기지 않는다
  const [messages, setMessages] = useState<Message[] | null>(null); // null = 불러오는 중
  const [loadFailed, setLoadFailed] = useState(false);
  const [pending, setPending] = useState<Pending | null>(null);
  const [input, setInput] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [fileError, setFileError] = useState<string | null>(null);
  // 진행 중인 진료 문서. active가 false면 결과만 보여주는 상태라 새 문서를 첨부할 수 있다
  const [flow, setFlow] = useState<{ key: number; documentId: string | null; active: boolean } | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    setLoadFailed(false);
    const show = (latest: Message[]) => setMessages((prev) => mergeMessages(prev ?? [], latest));
    const saved = sessionStorage.getItem(storageKey);
    if (saved) {
      try {
        return show(await fetchMessages(saved));
      } catch (error) {
        if (!isGone(error)) return setLoadFailed(true);
        if (sessionStorage.getItem(storageKey) === saved) sessionStorage.removeItem(storageKey);
      }
    }
    try {
      show(await fetchMessages(await openConversation(storageKey)));
    } catch {
      show([]); // 첫인사를 받지 못해도 기본 인사를 보여주고 바로 쓸 수 있게 한다
    }
  }, [storageKey]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const documentId = DOCUMENT_ENABLED && sessionStorage.getItem(documentKey);
    if (documentId) setFlow({ key: Date.now(), documentId, active: true });
  }, [documentKey]);

  const setFlowActive = useCallback(
    (active: boolean) => {
      if (!active) sessionStorage.removeItem(documentKey);
      setFlow((prev) => prev && { ...prev, active });
    },
    [documentKey],
  );

  /** 사진이나 진료 문서 저장이 끝나면 서버가 결과 메시지를 덧붙이므로 다시 불러와 합친다 */
  const reload = useCallback(
    (visitId?: string) => {
      const id = sessionStorage.getItem(storageKey);
      if (!id) return;
      fetchMessages(id).then(
        (latest) => {
          setMessages((prev) => mergeMessages(prev ?? [], latest));
          // 대화에 저장 카드가 남았으면 같은 결과를 두 번 보여주지 않는다
          if (visitId && latest.some((m) => m.cards.some((c) => c.target?.id === visitId))) setFlow(null);
        },
        () => setLoadFailed(true),
      );
    },
    [storageKey],
  );

  // 챗봇이 먼저 건넨 인사만 있으면 아직 새 대화다
  const isNew = !pending && !flow && messages !== null && messages.every((m) => m.role === "assistant");

  useEffect(() => {
    if (messages?.length || pending) endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, pending]);

  const send = async (draft: Pending) => {
    let current: Pending = { ...draft, failed: undefined };
    setPending(current);
    try {
      const id = await openConversation(storageKey);
      if (current.files.length > 0 && !current.uploadId) {
        current = { ...current, uploadId: (await uploadPhotos(petId, current.files, current.uploadKey)).id };
      }
      const reply = await sendMessage(id, current.content, current.uploadId, current.key);
      setMessages((prev) => mergeMessages(prev ?? [], [reply.user_message, reply.assistant_message]));
      setPending(null);
    } catch (error) {
      if (isGone(error)) sessionStorage.removeItem(storageKey); // 다시 시도하면 새 대화에서 보낸다
      const reason = error instanceof ApiError ? error.message : "크럼비에 연결하지 못했어요.";
      setPending({ ...current, failed: { reason, editable: isRejected(error) } });
    }
  };

  const text = input.trim();
  const canSend = (text !== "" || files.length > 0) && messages !== null && !pending;

  const submit = () => {
    if (!canSend) return;
    setInput("");
    setFiles([]);
    setFileError(null);
    send({ content: text, files, key: crypto.randomUUID(), uploadKey: crypto.randomUUID(), uploadId: null });
  };

  const pickFiles = (picked: File[]) => {
    const next = addPhotos(files, picked);
    setFiles(next.files);
    setFileError(next.error);
  };

  /** 저장되지 않은 글과 사진을 입력창으로 되돌린다. 이미 올린 사진은 새로 올릴 것이므로 지운다 */
  const editPending = (draft: Pending) => {
    // 지우지 못해도 확인하지 않은 사진은 서버가 7일 뒤 지운다
    if (draft.uploadId) cancelUpload(petId, draft.uploadId).catch(() => {});
    setPending(null);
    setFiles(draft.files);
    fillInput([draft.content, input].filter(Boolean).join("\n"));
  };

  const fillInput = (value: string) => {
    setInput(value);
    inputRef.current?.focus();
  };

  return (
    <div className="chat-layout" style={{ gridTemplateColumns: "minmax(0, 1fr)" }}>
      <section className="card chat-main">
        <h1 className="sr-only">AI 챗봇</h1>
        <div className="chat-scroll">
          {loadFailed ? (
            <EmptyState
              title="대화를 불러오지 못했어요"
              desc="잠시 뒤 다시 시도해 주세요."
              action={
                <button className="btn btn-primary" type="button" onClick={load}>
                  다시 시도
                </button>
              }
            />
          ) : messages === null ? (
            <p className="muted" role="status">
              불러오는 중이에요
            </p>
          ) : isNew ? (
            <Welcome onPick={fillInput}>
              {messages.length > 0 &&
                messages.map((m) => <MessageView key={m.id} message={m} petId={petId} isLast={false} onSettled={() => reload()} />)}
            </Welcome>
          ) : (
            <div className="chat-inner" role="log" aria-label="대화">
              {messages.map((m, i) => (
                <MessageView key={m.id} message={m} petId={petId} isLast={i === messages.length - 1} onSettled={() => reload()} />
              ))}
              {pending && (
                <>
                  <UserMessage photos={pending.files.length > 0 && <LocalPhotos files={pending.files} />}>{pending.content}</UserMessage>
                  {pending.failed ? (
                    <FailedCard
                      reason={pending.failed.reason}
                      onRetry={() => send(pending)}
                      onEdit={pending.failed.editable ? () => editPending(pending) : undefined}
                    />
                  ) : (
                    <AiMessage>
                      <span className="typing" aria-hidden="true">
                        <i />
                        <i />
                        <i />
                      </span>
                      {pending.files.length > 0 ? (
                        <span className="small muted">사진을 올리는 중이에요</span>
                      ) : (
                        <span className="sr-only">기록하는 중이에요</span>
                      )}
                    </AiMessage>
                  )}
                </>
              )}
              {flow && (
                <DocumentFlow
                  key={flow.key}
                  petId={petId}
                  initialDocumentId={flow.documentId}
                  getConversation={() => openConversation(storageKey)}
                  onConversationGone={() => sessionStorage.removeItem(storageKey)}
                  onUploaded={(id) => {
                    sessionStorage.setItem(documentKey, id);
                    reload();
                  }}
                  onActive={setFlowActive}
                  onSettled={reload}
                  onClose={() => setFlow(null)}
                />
              )}
              <div ref={endRef} />
            </div>
          )}
        </div>

        <div className="composer">
          <form
            className="composer-inner"
            onSubmit={(e) => {
              e.preventDefault();
              submit();
            }}
          >
            {files.length > 0 && <LocalPhotos files={files} onRemove={(index) => setFiles(files.filter((_, i) => i !== index))} />}
            {fileError && (
              <div className="notice is-warm" role="alert">
                <Icon name="info" />
                <span>{fileError}</span>
              </div>
            )}
            <div className="composer-box">
              <input
                ref={fileRef}
                type="file"
                accept={PHOTO_TYPES.join(",")}
                multiple
                hidden
                aria-label="올릴 사진"
                onChange={(e) => {
                  pickFiles([...(e.target.files ?? [])]);
                  e.target.value = ""; // 같은 사진을 다시 골라도 알 수 있게 비운다
                }}
              />
              <button
                className="icon-btn"
                type="button"
                aria-label="사진 첨부"
                title={`사진 첨부 (한 번에 ${MAX_PHOTOS}장까지)`}
                disabled={messages === null || pending !== null}
                onClick={() => fileRef.current?.click()}
              >
                <Icon name="camera" />
              </button>
              {DOCUMENT_ENABLED && (
                <button
                  className="icon-btn"
                  type="button"
                  aria-label="진료 문서 첨부"
                  title={flow?.active ? "진행 중인 진료 문서를 먼저 마쳐 주세요" : "진료 문서 첨부 (진단서·검사결과지·처방전)"}
                  disabled={messages === null || pending !== null || !!flow?.active}
                  onClick={() => setFlow({ key: Date.now(), documentId: null, active: true })}
                >
                  <Icon name="file" />
                </button>
              )}
              <label className="sr-only" htmlFor="chat-input">
                메시지 입력
              </label>
              <textarea
                id="chat-input"
                ref={inputRef}
                rows={1}
                maxLength={MAX_LENGTH}
                placeholder="메시지 입력"
                aria-describedby="chat-help"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  // 한글을 조합하는 중에 누른 Enter는 글자를 확정하는 키라서 보내지 않는다
                  if (e.key !== "Enter" || e.shiftKey || e.nativeEvent.isComposing) return;
                  e.preventDefault();
                  submit();
                }}
              />
              <button className="send-btn" type="submit" aria-label="보내기" disabled={!canSend}>
                <Icon name="send" />
              </button>
            </div>
            <p className="help" id="chat-help">
              Enter로 보내고 Shift+Enter로 줄을 바꿔요. 사진은 한 번에 {MAX_PHOTOS}장까지 보낼 수 있어요.{" "}
              {DOCUMENT_ENABLED && "진료 문서 이미지는 처리한 뒤 폐기해요. "}음성 입력은 준비 중이에요.
            </p>
          </form>
        </div>
      </section>
    </div>
  );
}
