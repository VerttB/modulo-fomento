import { useState } from "react";


export default function ResearcherAvatar({ src, name, className = "person-avatar", fallbackClassName = className, fallback }) {
  const [failedSrc, setFailedSrc] = useState(null);
  if (!src || failedSrc === src) {
    const initials = name?.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
    return <span className={fallbackClassName} aria-hidden="true">{fallback ?? (initials || "?")}</span>;
  }
  return <img className={`${className} object-cover shrink-0`} src={src} alt="" loading="lazy"
    decoding="async" onError={() => setFailedSrc(src)} />;
}
