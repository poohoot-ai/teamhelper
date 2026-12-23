"use client";

import { useEffect, useState } from "react";
import { Icon } from "../../../_components/Icon";
import styles from "./photos.module.css";

function LocalPhoto({ file, alt }: { file: File; alt: string }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    const next = URL.createObjectURL(file);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [file]);
  return url && <img className={styles.preview} src={url} alt={alt} />;
}

/** 아직 서버에 없는 사진. onRemove를 주면 한 장씩 뺄 수 있다 */
export function LocalPhotos({ files, onRemove }: { files: File[]; onRemove?: (index: number) => void }) {
  return (
    <div className={`${styles.strip}${onRemove ? "" : ` ${styles.sent}`}`} role="group" aria-label={`고른 사진 ${files.length}장`}>
      {files.map((file, i) => (
        <span key={`${i}-${file.name}-${file.lastModified}`}>
          <LocalPhoto file={file} alt={`고른 사진 ${i + 1}`} />
          {onRemove && (
            <button className={styles.remove} type="button" aria-label={`고른 사진 ${i + 1} 빼기`} onClick={() => onRemove(i)}>
              <Icon name="x" size={14} />
            </button>
          )}
        </span>
      ))}
    </div>
  );
}
