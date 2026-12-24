import { describe, it, expect } from "vitest";
import { pointInPolygon } from "../../lib/engine/types";

describe("smoke via push_files", () => {
  it("works", () => {
    expect(1).toBe(1);
  });
  it("polygon util importable", () => {
    expect(typeof pointInPolygon).toBe("function");
  });
});
