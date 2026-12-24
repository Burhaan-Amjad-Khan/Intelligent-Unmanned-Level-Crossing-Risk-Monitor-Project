/** Detection pipeline adapter. Loads coco-ssd lazily and throttles inference
 * independently of source FPS so a 60fps webcam or a 15fps clip both stay smooth. */

export interface RawDetection {
  label: string;
  score: number;
  bbox: [number, number, number, number]; // [x, y, w, h] normalised
}

export interface FrameSource {
  readonly element: HTMLVideoElement;
  readonly width: number;
  readonly height: number;
}

type DetectorModel = {
  detect(input: HTMLVideoElement): Promise<Array<{ class: string; score: number; bbox: number[] }>>;
};

let modelPromise: Promise<DetectorModel> | null = null;

export function loadDetector(): Promise<DetectorModel> {
  if (!modelPromise) {
    modelPromise = Promise.all([
      import("@tensorflow/tfjs").then((tf) => tf.ready()),
      import("@tensorflow-models/coco-ssd").then((m) =>
        m.load({ base: "lite_mobilenet_v2" }),
      ),
    ]).then(([, model]) => model as unknown as DetectorModel);
  }
  return modelPromise;
}

/** Runs detection on a video element at a fixed cadence, decoupled from render loop. */
export class DetectionScheduler {
  private running = false;
  private lastRun = 0;
  private latest: RawDetection[] = [];

  constructor(private readonly minIntervalMs = 90) {}

  async maybeRun(source: FrameSource, onResult: (d: RawDetection[]) => void): Promise<void> {
    if (this.running) return;
    const now = performance.now();
    if (now - this.lastRun < this.minIntervalMs) return;
    if (source.element.readyState < 2) return;
    this.running = true;
    this.lastRun = now;
    try {
      const model = await loadDetector();
      const preds = await model.detect(source.element);
      this.latest = preds
        .filter((p) => p.score >= 0.4)
        .map((p) => ({
          label: p.class,
          score: p.score,
          bbox: [p.bbox[0] / source.width, p.bbox[1] / source.height, p.bbox[2] / source.width, p.bbox[3] / source.height] as [number, number, number, number],
        }));
      onResult(this.latest);
    } catch (err) {
      console.error("detection failed", err);
    } finally {
      this.running = false;
    }
  }

  get current(): RawDetection[] { return this.latest; }
}
