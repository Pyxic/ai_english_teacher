export function formatActiveElapsedTime(totalSeconds: number) {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remainingSeconds = seconds % 60;
  const paddedMinutes = String(minutes).padStart(2, '0');
  const paddedSeconds = String(remainingSeconds).padStart(2, '0');

  if (hours > 0) {
    return `${hours}:${paddedMinutes}:${paddedSeconds}`;
  }
  return `${paddedMinutes}:${paddedSeconds}`;
}

export function computeActiveElapsedSeconds({
  baseElapsedSeconds,
  baseTimestampMs,
  nowMs,
  isTicking,
}: {
  baseElapsedSeconds: number;
  baseTimestampMs: number;
  nowMs: number;
  isTicking: boolean;
}) {
  if (!isTicking) {
    return Math.max(0, Math.floor(baseElapsedSeconds));
  }
  return Math.max(0, Math.floor(baseElapsedSeconds + (nowMs - baseTimestampMs) / 1000));
}

export function formatPlannedDuration(seconds: number) {
  return `${Math.round(seconds / 60)} min`;
}
