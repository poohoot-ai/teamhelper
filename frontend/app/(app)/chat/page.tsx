"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "../../_components/Icon";
import { EmptyState } from "../../_components/ui";
import { ApiError } from "../../_lib/api";
import { useSession } from "../../_lib/session";
import { AiMessage, FailedCard, MessageView, UserMessage } from "./_components/parts";
import { Welcome } from "./_components/Welcome";
import { createConversation, fetchMessages, isRejected, MAX_LENGTH, sendText, type Message } from "./_lib/chat";

/** 보내는 중이거나 저장에 실패한 글. key는 다시 시도해도 그대로 쓴다 */
type Pending = { content: string; key: string; failed?: { reason: string; editable: boolean } };

const isGone = (error: unknown) => error instanceof ApiError && error.code === "not_found";

/** AI 챗봇: 글로 기록하고 저장 결과를 확인한다 (FR-018, FR-045) */
export default function ChatPage() {
  const { me } = useSession();
  // 피드나 건강관리에 다녀와도 같은 탭에서는 대화가 이어지게 한다
  const storageKey = `crumbie-chat-${me.id}`;
  const [messages, setMessages] = useState<Message[] | null>(null); // null = 불러오는 중
  const [loadFailed, setLoadFailed] = useState(false);
  const [pending, setPending] = useState<Pending | null>(null);
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const load = useCallback(() => {
    setLoadFailed(false);
    const id = sessionStorage.getItem(storageKey);
    if (!id) return setMessages([]);
    fetchMessages(id).then(setMessages, (error) => {
      if (!isGone(error)) return setLoadFailed(true);
      sessionStorage.removeItem(storageKey);
      setMessages([]);
    });
  }, [storageKey]);

  useEffect(load, [load]);

  useEffect(() => {
    if (messages?.length || pending) endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, pending]);

  const send = async (content: string, key: string) => {
    setPending({ content, key });
    try {
      let id = sessionStorage.getItem(storageKey);
      if (!id) {
        id = (await createConversation()).id;
        sessionStorage.setItem(storageKey, id);
      }
      const reply = await sendText(id, content, key);
      setMessages((prev) => [...(prev ?? []), reply.user_message, reply.assistant_message]);
      setPending(null);
    } catch (error) {
      if (isGone(error)) sessionStorage.removeItem(storageKey); // 다시 시도하면 새 대화에서 보낸다
      const reason = error instanceof ApiError ? error.message : "크럼비에 연결하지 못했어요.";
      setPending({ content, key, failed: { reason, editable: isRejected(error) } });
    }
  };

  const text = input.trim();
  const canSend = text !== "" && messages !== null && !pending;

  const submit = () => {
    if (!canSend) return;
    setInput("");
    send(text, crypto.randomUUID());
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
          ) : messages.length === 0 && !pending ? (
            <Welcome onPick={fillInput} />
          ) : (
            <div className="chat-inner" role="log" aria-label="대화">
              {messages.map((m) => (
                <MessageView key={m.id} message={m} />
              ))}
              {pending && (
                <>
                  <UserMessage>{pending.content}</UserMessage>
                  {pending.failed ? (
                    <FailedCard
                      reason={pending.failed.reason}
                      onRetry={() => send(pending.content, pending.key)}
                      onEdit={
                        pending.failed.editable
                          ? () => {
                              setPending(null);
                              fillInput(input ? `${pending.content}\n${input}` : pending.content);
                            }
                          : undefined
                      }
                    />
                  ) : (
                    <AiMessage>
                      <span className="typing" aria-hidden="true">
                        <i />
                        <i />
                        <i />
                      </span>
                      <span className="sr-only">기록하는 중이에요</span>
                    </AiMessage>
                  )}
                </>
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
            <div className="composer-box">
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
                style={{ paddingLeft: "var(--space-3)" }}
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
              Enter로 보내고 Shift+Enter로 줄을 바꿔요. 사진·진료 문서·음성 입력은 준비 중이에요.
            </p>
          </form>
        </div>
      </section>
    </div>
  );
}
