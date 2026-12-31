"use client";

import { useEffect, useRef, useState } from "react";
import { Icon } from "../../../_components/Icon";
import type { Box } from "../_lib/documents";
import styles from "./document.module.css";

export type Edits = { masks: Box[]; crop: Box | null };
type Tool = "mask" | "crop";
type Drag = { startX: number; startY: number; target: number | "crop"; origin: Box | null };

const MIN = 0.01; // 이보다 작으면 잘못 누른 것으로 본다
const STEP = 0.01;
const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));
const moved = (b: Box, dx: number, dy: number): Box => ({ ...b, x: clamp(b.x + dx, 0, 1 - b.w), y: clamp(b.y + dy, 0, 1 - b.h) });
const resized = (b: Box, dw: number, dh: number): Box => ({ ...b, w: clamp(b.w + dw, MIN, 1 - b.x), h: clamp(b.h + dh, MIN, 1 - b.y) });
const between = (x1: number, y1: number, x2: number, y2: number): Box => ({
  x: Math.min(x1, x2),
  y: Math.min(y1, y2),
  w: Math.abs(x1 - x2),
  h: Math.abs(y1 - y2),
});

/**
 * 문서 이미지에서 개인정보를 가리고 필요한 부분만 남긴다 (FR-048, NFR-008).
 * 마우스로 끌어 그리고, 키보드로는 상자를 더한 뒤 화살표로 옮긴다.
 */
export function MaskEditor({
  image,
  edits,
  onChange,
  disabled,
}: {
  image: HTMLCanvasElement;
  edits: Edits;
  onChange: (next: Edits) => void;
  disabled: boolean;
}) {
  const { masks, crop } = edits;
  const [tool, setTool] = useState<Tool>("mask");
  const [draft, setDraft] = useState<Box | null>(null); // 그리는 중인 상자
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const drag = useRef<Drag | null>(null);
  const focusNew = useRef(false);

  useEffect(() => {
    const canvas = canvasRef.current!;
    canvas.width = image.width;
    canvas.height = image.height;
    canvas.getContext("2d")!.drawImage(image, 0, 0);
  }, [image]);

  useEffect(() => {
    if (!focusNew.current) return;
    focusNew.current = false;
    const boxes = stageRef.current!.querySelectorAll<HTMLElement>(`[data-box="${tool}"]`);
    boxes[boxes.length - 1]?.focus();
  }, [edits, tool]);

  const setBox = (target: number | "crop", next: Box | null) =>
    onChange(
      target === "crop" ? { masks, crop: next } : { crop, masks: next ? masks.map((m, i) => (i === target ? next : m)) : masks.filter((_, i) => i !== target) },
    );

  const point = (e: React.PointerEvent) => {
    const rect = stageRef.current!.getBoundingClientRect();
    return { x: clamp((e.clientX - rect.left) / rect.width, 0, 1), y: clamp((e.clientY - rect.top) / rect.height, 0, 1) };
  };

  const start = (e: React.PointerEvent, target?: number | "crop") => {
    if (disabled || e.button !== 0 || drag.current) return;
    e.stopPropagation();
    const { x, y } = point(e);
    const origin = target === undefined ? null : target === "crop" ? crop : masks[target];
    drag.current = { startX: x, startY: y, target: target ?? (tool === "crop" ? "crop" : masks.length), origin };
    stageRef.current!.setPointerCapture(e.pointerId);
  };

  const move = (e: React.PointerEvent) => {
    const d = drag.current;
    if (!d) return;
    const { x, y } = point(e);
    if (d.origin) setBox(d.target, moved(d.origin, x - d.startX, y - d.startY));
    else setDraft(between(d.startX, d.startY, x, y));
  };

  const finish = (e: React.PointerEvent, cancelled = false) => {
    const d = drag.current;
    drag.current = null;
    setDraft(null);
    if (!d || d.origin || cancelled) return;
    const { x, y } = point(e);
    const box = between(d.startX, d.startY, x, y);
    if (box.w < MIN || box.h < MIN) return;
    onChange(d.target === "crop" ? { masks, crop: box } : { crop, masks: [...masks, box] });
  };

  const onKeyDown = (e: React.KeyboardEvent, target: number | "crop", box: Box) => {
    if (disabled) return;
    if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault();
      setBox(target, null);
      stageRef.current!.focus();
      return;
    }
    const arrows: Record<string, [number, number]> = { ArrowLeft: [-STEP, 0], ArrowRight: [STEP, 0], ArrowUp: [0, -STEP], ArrowDown: [0, STEP] };
    const by = arrows[e.key];
    if (!by) return;
    e.preventDefault();
    setBox(target, (e.shiftKey ? resized : moved)(box, ...by));
  };

  const addBox = () => {
    focusNew.current = true;
    onChange(tool === "crop" ? { masks, crop: crop ?? { x: 0.1, y: 0.1, w: 0.8, h: 0.8 } } : { crop, masks: [...masks, { x: 0.35, y: 0.47, w: 0.3, h: 0.06 }] });
  };

  const place = (b: Box) => ({ left: `${b.x * 100}%`, top: `${b.y * 100}%`, width: `${b.w * 100}%`, height: `${b.h * 100}%` });
  const shownCrop = draft && tool === "crop" ? draft : crop;

  return (
    <div className="stack" style={{ gap: "var(--space-3)" }}>
      <div className="row between">
        <div className="seg" role="group" aria-label="편집 도구">
          <button type="button" aria-pressed={tool === "mask"} onClick={() => setTool("mask")}>
            가리기
          </button>
          <button type="button" aria-pressed={tool === "crop"} onClick={() => setTool("crop")}>
            자르기
          </button>
        </div>
        <button className="btn btn-ghost btn-sm" type="button" disabled={disabled} onClick={addBox}>
          <Icon name="plus" size={16} /> {tool === "mask" ? "가림 상자 넣기" : "남길 부분 넣기"}
        </button>
      </div>
      <p className="help" id="mask-help">
        {tool === "mask" ? "가릴 곳을 끌어서 칠해 주세요." : "남길 부분을 끌어서 골라 주세요. 바깥쪽은 보내지 않아요."} 상자는 끌어서 옮길 수 있어요. 키보드로는 화살표로 옮기고, Shift+화살표로
        크기를 바꾸고, Delete로 지워요.
      </p>
      <div
        ref={stageRef}
        className={styles.stage}
        role="group"
        tabIndex={-1}
        aria-label="문서 미리보기"
        aria-describedby="mask-help"
        onPointerDown={(e) => start(e)}
        onPointerMove={move}
        onPointerUp={(e) => finish(e)}
        onPointerCancel={(e) => finish(e, true)}
      >
        <canvas ref={canvasRef} role="img" aria-label="고른 진료 문서" />
        {shownCrop && (
          <div
            className={styles.crop}
            style={{ ...place(shownCrop), pointerEvents: tool === "crop" && !draft ? "auto" : "none" }}
            data-box="crop"
            role="button"
            tabIndex={0}
            aria-label="남길 부분"
            onPointerDown={(e) => start(e, "crop")}
            onKeyDown={(e) => onKeyDown(e, "crop", shownCrop)}
          />
        )}
        {masks.map((m, i) => (
          <div
            key={i}
            className={styles.mask}
            style={{ ...place(m), pointerEvents: tool === "mask" ? "auto" : "none" }}
            data-box="mask"
            role="button"
            tabIndex={0}
            aria-label={`가린 곳 ${i + 1}`}
            onPointerDown={(e) => start(e, i)}
            onKeyDown={(e) => onKeyDown(e, i, m)}
          />
        ))}
        {draft && tool === "mask" && <div className={styles.mask} style={place(draft)} />}
      </div>
      <div className="row between">
        <span className="small muted" role="status">
          가린 곳 {masks.length}개{crop && " · 남길 부분만 보내요"}
        </span>
        <span className="row">
          <button className="btn btn-ghost btn-sm" type="button" disabled={disabled || masks.length === 0} onClick={() => setBox(masks.length - 1, null)}>
            마지막 가림 지우기
          </button>
          {crop && (
            <button className="btn btn-ghost btn-sm" type="button" disabled={disabled} onClick={() => setBox("crop", null)}>
              자르기 취소
            </button>
          )}
        </span>
      </div>
    </div>
  );
}
