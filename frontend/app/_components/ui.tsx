import { categories, petById, type Category, type Photo, type Pet } from "../_mock/data";
import { Icon } from "./Icon";

export function PetAvatar({ pet, size = 40, ring = true }: { pet: Pet; size?: number; ring?: boolean }) {
  return (
    <span
      className={`pet-avatar${pet.status !== "living" ? " is-memorial" : ""}`}
      style={{ width: size, height: size, fontSize: size * 0.5, ["--ring" as string]: ring ? pet.colorVar : "transparent" }}
      aria-label={pet.name}
      role="img"
    >
      {pet.emoji}
    </span>
  );
}

export function PetName({ pet }: { pet: Pet }) {
  return (
    <span className="pet-name">
      <span className="pet-dot" style={{ background: pet.colorVar }} aria-hidden="true" />
      {pet.name}
      {pet.status !== "living" && (
        <span className="memorial-star" title="곁에 없음">
          ✦
        </span>
      )}
    </span>
  );
}

export function PhotoThumb({ photo, showPets = true, ratio = "1 / 1" }: { photo: Photo; showPets?: boolean; ratio?: string }) {
  const memorial = photo.petIds.some((id) => petById(id).status !== "living");
  return (
    <div
      className={`photo-thumb${memorial ? " is-memorial" : ""}`}
      style={{
        aspectRatio: ratio,
        background: `linear-gradient(135deg, hsl(${photo.hue} 70% 82%), hsl(${(photo.hue + 40) % 360} 60% 66%))`,
      }}
      role="img"
      aria-label={`${photo.date} ${photo.petIds.map((id) => petById(id).name).join(", ")} - ${photo.comment}`}
    >
      <span className="photo-scene" aria-hidden="true">
        {photo.scene}
      </span>
      <span className="photo-pet-emoji" aria-hidden="true">
        {photo.petIds.map((id) => petById(id).emoji).join("")}
      </span>
      {showPets && photo.petIds.length > 1 && (
        <span className="photo-pets">
          {photo.petIds.slice(0, 3).map((id) => (
            <PetAvatar key={id} pet={petById(id)} size={22} />
          ))}
        </span>
      )}
    </div>
  );
}

export function CatChip({ cat, label, dashed }: { cat: Category; label?: string; dashed?: boolean }) {
  const c = categories[cat];
  return (
    <span className={`cat-chip${dashed ? " is-planned" : ""}`} style={{ ["--c" as string]: c.color }}>
      <Icon name={c.icon} size={14} />
      {label ?? c.label}
    </span>
  );
}

export function Tag({ children }: { children: React.ReactNode }) {
  return <span className="tag">#{children}</span>;
}

export function PageHeader({ title, desc, actions }: { title: string; desc?: string; actions?: React.ReactNode }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {desc && <p className="muted">{desc}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}

export function EmptyState({ title, desc, action }: { title: string; desc: string; action?: React.ReactNode }) {
  return (
    <div className="empty">
      <div className="polaroid-empty has-tape">
        <Tape />
        <Mascot size={56} />
      </div>
      <strong>{title}</strong>
      <p className="muted">{desc}</p>
      {action}
    </div>
  );
}

/** 크럼비 마스코트: 노란 쿠키 조각 스티커, 네이비 외곽선 */
export function Mascot({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true" className="mascot">
      <path
        d="M24 4.5c3.5 0 5 2.5 8 3s6.5.5 7.5 3.5-.5 5 .5 8 4 5 2.5 8.5-4.5 3-5.5 6.5-1.5 6-5 7-5-1.5-8-1.5-5 2.5-8.5 1.5-3-4.5-6-6-6-2-6.5-5.5 2.5-5 2.5-8.5-2.5-5.5-.5-8.5 5-1.5 7.5-4S20.5 4.5 24 4.5z"
        fill="#ffe07a"
        stroke="#22305a"
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <circle cx="14" cy="16" r="1.6" fill="#22305a" opacity=".35" />
      <circle cx="34" cy="34" r="1.6" fill="#22305a" opacity=".35" />
      <circle cx="33" cy="13" r="1.2" fill="#22305a" opacity=".35" />
      <circle cx="18.5" cy="23" r="2.2" fill="#22305a" />
      <circle cx="29.5" cy="23" r="2.2" fill="#22305a" />
      <path d="M21 28.5c1.8 1.8 4.2 1.8 6 0" stroke="#22305a" strokeWidth="2" fill="none" strokeLinecap="round" />
      <ellipse cx="14.5" cy="28" rx="2.5" ry="1.5" fill="#ff9ebb" />
      <ellipse cx="33.5" cy="28" rx="2.5" ry="1.5" fill="#ff9ebb" />
    </svg>
  );
}

const tapeColors = ["", " is-sky", " is-yellow"];

export function Tape({ pos = "top", index = 0, memorial = false }: { pos?: "top" | "corner-tl" | "corner-tr"; index?: number; memorial?: boolean }) {
  return <span className={`tape ${pos}${memorial ? " is-memorial" : tapeColors[index % 3]}`} aria-hidden="true" />;
}

/** 폴라로이드: 흰 프레임 + 손글씨 캡션 (+선택: 테이프) */
export function Polaroid({
  photo,
  caption,
  tape,
  tapeIndex = 0,
  ratio = "1 / 1",
  showPets = true,
}: {
  photo: Photo;
  caption?: string | null;
  tape?: boolean;
  tapeIndex?: number;
  ratio?: string;
  showPets?: boolean;
}) {
  const memorial = photo.petIds.some((id) => petById(id).status !== "living");
  const cap = caption === undefined ? `${Number(photo.date.slice(5, 7))}.${Number(photo.date.slice(8))} ${photo.comment}` : caption;
  return (
    <figure className={`polaroid${cap ? "" : " no-cap"}`} style={{ margin: 0 }}>
      {tape && <Tape index={tapeIndex} memorial={memorial} />}
      <PhotoThumb photo={photo} ratio={ratio} showPets={showPets} />
      {cap && <figcaption className="polaroid-cap">{cap}</figcaption>}
    </figure>
  );
}
