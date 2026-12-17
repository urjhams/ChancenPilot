import type { ReactNode } from "react";

function icon(paths: ReactNode) {
  return function Icon({ className = "size-5" }: { className?: string }) {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
        className={`shrink-0 ${className}`}
      >
        {paths}
      </svg>
    );
  };
}

export const CompassIcon = icon(
  <>
    <circle cx="12" cy="12" r="9" />
    <path d="m15.5 8.5-2 5-5 2 2-5z" />
  </>,
);
export const CheckIcon = icon(<path d="m5 12.5 4.5 4.5L19 7.5" />);
export const AlertIcon = icon(
  <>
    <circle cx="12" cy="12" r="9" />
    <path d="M12 7.5v5M12 16.5h.01" />
  </>,
);
export const ChevronIcon = icon(<path d="m6 9 6 6 6-6" />);
export const CrossIcon = icon(<path d="m7 7 10 10M17 7 7 17" />);
export const WaitingIcon = icon(<circle cx="12" cy="12" r="8" strokeDasharray="2 4" />);
export const SpinnerIcon = icon(<path d="M12 4a8 8 0 1 1-8 8" />);
export const SendIcon = icon(<path d="M12 19V5M6 11l6-6 6 6" />);
export const SchoolIcon = icon(<path d="m3 9 9-4 9 4-9 4zM7 11v5c3 2 7 2 10 0v-5M21 9v5" />);
export const PointsIcon = icon(<path d="M5 20v-6M12 20V4M19 20v-9" />);
export const ListIcon = icon(<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01" />);
export const LawIcon = icon(<path d="M12 4v16M8 20h8M5 7h14M5 7l-3 7h6zM19 7l-3 7h6z" />);
export const GuidanceIcon = icon(<path d="M12 7c-2-2-5-2-9-2v13c4 0 7 0 9 2 2-2 5-2 9-2V5c-4 0-7 0-9 2zM12 7v13" />);
