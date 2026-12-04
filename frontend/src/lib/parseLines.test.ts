import { describe, expect, it } from "vitest";

import { parseLines } from "./parseLines";

describe("parseLines", () => {
  it("splits on newlines and commas, trims, and drops blanks", () => {
    expect(parseLines("Python, PostgreSQL\n\n REST APIs ")).toEqual([
      "Python",
      "PostgreSQL",
      "REST APIs",
    ]);
  });

  it("returns an empty array for blank input", () => {
    expect(parseLines("   \n ")).toEqual([]);
  });
});