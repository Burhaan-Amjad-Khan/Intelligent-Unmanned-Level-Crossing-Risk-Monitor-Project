/** Robust webcam + video-file source handling. Handles any FPS / resolution,
 * never blocks the UI thread, and reports errors instead of black screens. */

export type SourceKind = "webcam" | "file" | "none";

export interface SourceState {
  kind: SourceKind;
  width: number;
  height: number;
  fps: number | null;
  error: string | null;
}

export async function openWebcam(video: HTMLVideoElement): Promise<SourceState> {
  if (!navigator.mediaDevices?.getUserMedia) {
    return { kind: "none", width: 0, height: 0, fps: null, error: "Camera API unavailable in this browser (requires HTTPS or localhost)." };
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } },
      audio: false,
    });
    video.srcObject = stream;
    await video.play();
    const track = stream.getVideoTracks()[0];
    const settings = track?.getSettings?.() ?? {};
    return {
      kind: "webcam",
      width: settings.width ?? video.videoWidth ?? 0,
      height: settings.height ?? video.videoHeight ?? 0,
      fps: settings.frameRate ? Math.round(settings.frameRate) : null,
      error: null,
    };
  } catch (err) {
    const name = err instanceof DOMException ? err.name : "Error";
    const msg =
      name === "NotAllowedError" ? "Camera permission denied. Allow access in the browser address bar and retry."
      : name === "NotFoundError" ? "No camera device found on this system."
      : name === "NotReadableError" ? "Camera is in use by another application."
      : `Camera error: ${name}`;
    return { kind: "none", width: 0, height: 0, fps: null, error: msg };
  }
}

export function openVideoFile(video: HTMLVideoElement, file: File): SourceState {
  const url = URL.createObjectURL(file);
  video.srcObject = null;
  video.src = url;
  video.loop = true;
  video.muted = true;
  video.play().catch(() => undefined);
  return {
    kind: "file",
    width: video.videoWidth || 1280,
    height: video.videoHeight || 720,
    fps: null,
    error: null,
  };
}

export function closeSource(video: HTMLVideoElement): void {
  if (video.srcObject) {
    (video.srcObject as MediaStream).getTracks().forEach((t) => t.stop());
    video.srcObject = null;
  }
  video.removeAttribute("src");
  video.load();
}

/** Frames-per-second meter using a rolling window (never accumulates). */
export class FpsMeter {
  private stamps: number[] = [];
  tick(now: number): number {
    this.stamps.push(now);
    if (this.stamps.length > 60) this.stamps.shift();
    if (this.stamps.length < 2) return 0;
    const span = (now - this.stamps[0]) / 1000;
    return Math.round((this.stamps.length - 1) / span);
  }
  reset(): void { this.stamps = []; }
}
