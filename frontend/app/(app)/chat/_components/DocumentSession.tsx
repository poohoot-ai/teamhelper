"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Icon } from "../../../_components/Icon";
import { ApiError } from "../../../_lib/api";
import { fmtDate } from "../../../_mock/data";
import { errorText, isNotFound } from "../../feed/_lib/feed";
import { blankValues, MedicalFields, toRequest, toValues, type MedicalValues } from "../../health/_components/MedicalFields";
import {
  approveDocument,
  cancelDocument,
  createVisit,
  describeActivities,
  entryMethodLabel,
  fetchDocument,
  type DocumentType,
  type MedicalDocument,
  type MedicalVisit,
} from "../../health/_lib/health";

const POLL_MS = 2000;
const solid = { borderStyle: "solid", borderColor: "var(--color-border)" };

const isWorking = (d: MedicalDocument) => d.status === "uploaded" || d.status === "processing";
const isOpen = (d: MedicalDocument) => isWorking(d) || d.status === "needs_confirmation" || d.status === "review";

const endText: Partial<Record<MedicalDocument["status"], string>> = {
  failed: "문서를 읽지 못했어요. 진료 기록은 만들지 않았고 올린 이미지는 폐기해요.",
  expired: "저장하지 않은 채 보관 시간이 지나 올린 이미지와 읽은 내용을 지웠어요.",
};

/**
 * 올린 진료 문서의 처리 상태를 보여주고, 읽은 내용을 보호자가 검토·승인하게 한다.
 * 승인하기 전에는 진료 기록을 만들지 않는다 (FR-048, FR-052, FR-054, NFR-007).
 *
 * documentId가 null이면 문서 없이 직접 입력한다. 가리기·동의·올리기는 이 카드를 띄우기 전에 끝낸다 (#59).
 * onRemask는 전송이 보류됐을 때 다시 가리는 화면을 연다. 가린 이미지를 다시 보낸 뒤에는 key를 바꿔 이 카드를 새로 띄운다.
 * onActive는 아직 처리하거나 입력하는 중인지 알린다.
 * onSettled는 저장·취소가 끝나 대화를 다시 불러와야 할 때 부른다. 저장했으면 진료 기록 ID를 준다.
 */
export function DocumentSession({
  petId,
  documentId,
  onRemask,
  onActive,
  onSettled,
}: {
  petId: string;
  documentId: string | null;
  onRemask?: () => void;
  onActive: (active: boolean) => void;
  onSettled: (visitId?: string) => void;
}) {
  const [doc, setDoc] = useState<MedicalDocument | null>(null);
  const [gone, setGone] = useState(false);
  const [offline, setOffline] = useState(false);
  const [manual, setManual] = useState(documentId === null);
  const [closed, setClosed] = useState(false); // 문서 없이 직접 입력하다가 그만뒀다
  const [saved, setSaved] = useState<MedicalVisit | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    if (!documentId) return null;
    try {
      const next = await fetchDocument(petId, documentId);
      setOffline(false);
      setDoc(next);
      return next;
    } catch (e) {
      if (isNotFound(e)) setGone(true);
      else setOffline(true);
      return null;
    }
  }, [petId, documentId]);

  const polling = documentId !== null && !gone && !manual && (!doc || isWorking(doc));
  useEffect(() => {
    if (!polling) return;
    let timer: ReturnType<typeof setTimeout>;
    let stopped = false;
    const tick = async () => {
      await refresh();
      if (!stopped) timer = setTimeout(tick, POLL_MS);
    };
    tick();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [polling, refresh]);

  const active = !saved && !closed && (manual || (!gone && (!doc || isOpen(doc))));
  useEffect(() => onActive(active), [active, onActive]);

  const cancel = async () => {
    if (!documentId || !doc || !isOpen(doc)) return setClosed(true);
    setCancelling(true);
    setError("");
    try {
      await cancelDocument(petId, documentId);
      setClosed(true);
      onSettled();
    } catch (e) {
      // 다른 탭에서 저장했거나 보관 시간이 지났을 수 있어 최신 상태를 먼저 확인한다
      const latest = await refresh();
      if (!latest || isOpen(latest)) setError(errorText(e));
      else setManual(false);
    } finally {
      setCancelling(false);
    }
  };

  const enterByHand = () => {
    setError("");
    setManual(true);
  };

  const manualButton = (
    <button className="btn btn-secondary btn-sm" type="button" disabled={cancelling} onClick={enterByHand}>
      이미지 없이 직접 입력
    </button>
  );
  const cancelButton = (
    <button className="btn btn-ghost btn-sm" type="button" disabled={cancelling} onClick={cancel}>
      {cancelling ? "취소하는 중" : "저장 안 함"}
    </button>
  );
  const errorNotice = error && (
    <p className="help is-error" role="alert">
      {error}
    </p>
  );

  if (saved) return <SavedVisit visit={saved} />;
  if (closed || (doc?.status === "cancelled" && !manual))
    return <StatusCard badge="저장 안 함">진료 기록을 저장하지 않았어요. 올린 이미지와 읽은 내용도 남기지 않아요.</StatusCard>;
  if (doc?.status === "completed")
    return (
      <StatusCard badge="저장됨">
        이미 저장한 진료 문서예요.{" "}
        <Link href="/health" className="link">
          건강관리 보기
        </Link>
      </StatusCard>
    );

  if (manual || (doc?.status === "review" && doc.draft))
    return (
      <ReviewForm
        key={manual ? "manual" : "review"}
        petId={petId}
        doc={doc}
        manual={manual}
        refresh={refresh}
        cancelButton={cancelButton}
        cancelError={errorNotice}
        onSaved={(visit) => {
          setSaved(visit);
          onSettled(visit.id);
        }}
      />
    );

  if (gone || (doc && endText[doc.status]))
    return (
      <StatusCard badge="저장 안 함" actions={manualButton}>
        {gone ? "진료 문서를 찾을 수 없어요. 진료 기록은 만들지 않았어요." : doc && endText[doc.status]}
      </StatusCard>
    );

  if (doc?.status === "needs_confirmation")
    return (
      <div className="proposal">
        <strong>개인정보 확인</strong>
        <div className="notice is-warm" role="alert">
          <Icon name="shield" />
          <span>
            <b>외부 AI로 보내지 않았어요.</b> 개인정보처럼 보이는 내용이 남아 있어요
            {doc.unresolved_labels.length > 0 && ` (${doc.unresolved_labels.join(", ")})`}. 동의했더라도 개인정보가 남아 있으면 보내지 않아요.
          </span>
        </div>
        {errorNotice}
        <div className="row">
          {onRemask && (
            <button className="btn btn-primary btn-sm" type="button" disabled={cancelling} onClick={onRemask}>
              더 가리거나 다시 찍기
            </button>
          )}
          {manualButton}
          {cancelButton}
        </div>
      </div>
    );

  return (
    <div className="proposal" style={solid}>
      <strong>진료 문서 읽기</strong>
      <p className="small" role="status">
        개인정보가 남아 있는지 먼저 검사하고, 통과한 이미지에서만 진료 내용을 읽어요. 읽은 내용은 확인한 뒤에 저장해요.
      </p>
      {offline && <p className="help is-error">상태를 확인하지 못했어요. 연결되면 이어서 보여드려요.</p>}
      {errorNotice}
      {doc && <div className="row">{cancelButton}</div>}
    </div>
  );
}

function StatusCard({ badge, actions, children }: { badge: string; actions?: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="proposal" style={solid}>
      <div className="row between">
        <strong>진료 문서</strong>
        <span className="badge">{badge}</span>
      </div>
      <p className="small">{children}</p>
      {actions && <div className="row">{actions}</div>}
    </div>
  );
}

function SavedVisit({ visit }: { visit: MedicalVisit }) {
  return (
    <div className="proposal is-saved" role="status">
      <div className="row between">
        <strong>진료 기록을 저장했어요</strong>
        <span className="badge badge-saved">
          <Icon name="check" size={12} /> 저장됨
        </span>
      </div>
      <p className="small">
        {fmtDate(visit.visited_on, true)} · {visit.hospital_name ?? "병원 미기록"} · {visit.summary}
      </p>
      <p className="help">{entryMethodLabel[visit.entry_method]} · 진료 문서 이미지는 보관하지 않아요.</p>
      <div>
        <Link href="/health" className="btn btn-outline btn-sm">
          건강관리에서 보기
        </Link>
      </div>
    </div>
  );
}

const hospitalKey = (v: MedicalValues) => `${v.visited_on}|${v.hospital_name.trim()}`;

/** 읽은 내용 검토 또는 직접 입력. 같은 방문과 중복 기록은 자동으로 정하지 않고 보호자가 고른다 (FR-054) */
function ReviewForm({
  petId,
  doc,
  manual,
  refresh,
  cancelButton,
  cancelError,
  onSaved,
}: {
  petId: string;
  doc: MedicalDocument | null;
  manual: boolean;
  refresh: () => Promise<MedicalDocument | null>;
  cancelButton: React.ReactNode;
  cancelError: React.ReactNode;
  onSaved: (visit: MedicalVisit) => void;
}) {
  const [draft] = useState(manual ? undefined : (doc?.draft ?? undefined));
  const [values, setValues] = useState(draft ? toValues(draft) : blankValues);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  // 서버가 알려준 후보. 날짜나 병원을 바꾸면 그 값에 맞는 후보만 묻는다
  const [sameDay, setSameDay] = useState<Record<string, string[]>>(() =>
    draft?.visited_on && doc ? { [draft.visited_on]: doc.same_visit_activities.map((a) => a.id) } : {},
  );
  const [duplicates, setDuplicates] = useState<string[]>(() => (draft && doc?.duplicate_visits.length ? [hospitalKey(toValues(draft))] : []));
  const [visitChoice, setVisitChoice] = useState<string | null>(null); // 활동 ID 또는 "new"
  const [acknowledged, setAcknowledged] = useState(false);
  const [names, setNames] = useState<Record<string, string>>({});
  const sent = useRef({ body: "", key: "" });

  const candidates = sameDay[values.visited_on] ?? [];
  const isDuplicate = duplicates.includes(hospitalKey(values));
  const blocked = (candidates.length > 0 && !visitChoice) || (isDuplicate && !acknowledged);

  const askDate = candidates.length > 0 ? values.visited_on : null;
  useEffect(() => {
    if (!askDate) return;
    // 이름을 찾지 못해도 날짜로 고를 수 있다
    describeActivities(petId, askDate).then((found) => setNames((prev) => ({ ...prev, ...found })), () => {});
  }, [petId, askDate]);

  const change = (next: MedicalValues) => {
    if (next.visited_on !== values.visited_on) setVisitChoice(null);
    if (hospitalKey(next) !== hospitalKey(values)) setAcknowledged(false);
    setValues(next);
  };

  const save = async () => {
    setSaving(true);
    setError("");
    const same = candidates.length > 0 && visitChoice !== "new";
    const body = {
      ...toRequest(values),
      document_type: values.document_type as DocumentType,
      weight_kg: values.weight_kg === "" ? null : Number(values.weight_kg),
      acknowledge_duplicate: isDuplicate && acknowledged,
      visit_choice: candidates.length === 0 ? null : same ? ("same_visit" as const) : ("new_visit" as const),
      activity_id: same ? visitChoice : null,
    };
    // 이미 끝난 문서는 연결하지 않는다. 처리 중이던 문서는 함께 보내 이미지를 지우게 한다
    const documentId = doc && isOpen(doc) ? doc.id : null;
    const content = JSON.stringify([manual, documentId, body]);
    if (sent.current.body !== content) sent.current = { body: content, key: crypto.randomUUID() };
    try {
      onSaved(
        await (manual || !doc
          ? createVisit(petId, { ...body, document_id: documentId }, sent.current.key)
          : approveDocument(petId, doc.id, body, sent.current.key)),
      );
    } catch (e) {
      const code = e instanceof ApiError ? e.code : "";
      if (code === "same_visit_choice_required") {
        const ids = (e as ApiError).details.map((d) => d.reason);
        setSameDay((prev) => ({ ...prev, [values.visited_on]: ids }));
      } else if (code === "duplicate_visit") {
        setDuplicates((prev) => [...prev, hospitalKey(values)]);
      } else if (code === "invalid_status") {
        // 보관 시간이 지났거나 다른 탭에서 끝냈다. 직접 입력한 내용은 문서 없이 저장할 수 있다
        const latest = await refresh();
        setError(manual && latest && !isOpen(latest) ? "문서 처리는 이미 끝났어요. 적은 내용은 그대로 있으니 다시 저장해 주세요." : errorText(e));
      } else setError(errorText(e));
      setSaving(false);
    }
  };

  return (
    <form
      className="proposal"
      onSubmit={(e) => {
        e.preventDefault();
        if (!blocked) save();
      }}
    >
      <div className="row between">
        <strong>{manual ? "진료 내용 직접 입력" : "읽은 내용 검토"}</strong>
        <span className="row">
          <span className="badge">{entryMethodLabel[manual ? "manual" : "extracted"]}</span>
          <span className="badge badge-proposal">초안</span>
        </span>
      </div>
      <p className="help">
        {manual
          ? "직접 적은 내용은 외부 AI로 보내지 않아요."
          : "문서와 비교해 보고 틀린 내용은 고쳐 주세요. 문서 이미지는 이미 폐기했어요."}{" "}
        비워둔 값은 미기록으로 남겨요.
      </p>

      <MedicalFields values={values} onChange={change} draft={draft} />

      {candidates.length > 0 && (
        <fieldset className="stack" style={{ gap: "var(--space-2)", border: 0, padding: 0, margin: 0, minWidth: 0 }}>
          <legend className="notice is-warm" style={{ marginBottom: "var(--space-2)" }}>
            <Icon name="info" />
            <span>{fmtDate(values.visited_on)}에 기록한 병원 방문이 있어요. 같은 방문인가요?</span>
          </legend>
          {candidates.map((id, i) => (
            <Choice key={id} checked={visitChoice === id} onChange={() => setVisitChoice(id)}>
              같은 방문이에요: {names[id] ? `“${names[id]}”` : `병원 방문${candidates.length > 1 ? ` ${i + 1}` : ""}`} (방문 횟수 그대로)
            </Choice>
          ))}
          <Choice checked={visitChoice === "new"} onChange={() => setVisitChoice("new")}>
            다른 방문이에요. 병원 방문을 1회 새로 기록해요
          </Choice>
        </fieldset>
      )}

      {isDuplicate && (
        <div className="stack" style={{ gap: "var(--space-2)" }}>
          <div className="notice is-warm" role="alert">
            <Icon name="info" />
            <span>
              같은 날, 같은 병원의 진료 기록이 이미 있어요. 같은 문서를 다시 올린 것이라면 저장하지 않아도 돼요.{" "}
              <Link href="/health" target="_blank" className="link">
                건강관리에서 확인
              </Link>
            </span>
          </div>
          <label className="row small" style={{ flexWrap: "nowrap" }}>
            <input type="checkbox" checked={acknowledged} onChange={(e) => setAcknowledged(e.target.checked)} />
            <span>확인했어요. 진료 기록을 따로 추가해요</span>
          </label>
        </div>
      )}

      {error && (
        <p className="help is-error" role="alert">
          {error}
        </p>
      )}
      {cancelError}
      <div className="row">
        <button className="btn btn-primary btn-sm" type="submit" disabled={saving || blocked}>
          {saving ? "저장하는 중" : "확인하고 저장하기"}
        </button>
        {!saving && cancelButton}
      </div>
      <p className="help">저장하기 전에는 진료 이력과 병원 방문 횟수에 들어가지 않아요.</p>
    </form>
  );
}

function Choice({ checked, onChange, children }: { checked: boolean; onChange: () => void; children: React.ReactNode }) {
  return (
    <label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
      <input type="radio" name="visit-choice" checked={checked} onChange={onChange} />
      <span style={{ overflowWrap: "anywhere" }}>{children}</span>
    </label>
  );
}
