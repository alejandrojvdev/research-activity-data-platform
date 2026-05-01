import { describe, expect, it } from "vitest";

import {
  firstYear,
  formatDecimal,
  formatPercent,
  latestYear,
  percentValue,
  safeNumber,
  yearSpanLabel,
} from "./dashboardMetrics";

describe("dashboard metrics helpers", () => {
  it("normalizes finite numbers and Spanish numeric strings", () => {
    expect(safeNumber(12)).toBe(12);
    expect(safeNumber(Number.POSITIVE_INFINITY)).toBe(0);
    expect(safeNumber("1.234,50 EUR")).toBe(1234.5);
    expect(safeNumber("sin dato")).toBe(0);
    expect(safeNumber(null)).toBe(0);
  });

  it("keeps percentages safe when totals are empty", () => {
    expect(percentValue(3, 12)).toBe(25);
    expect(percentValue(3, 0)).toBe(0);
    expect(formatPercent(1, 4, 1)).toBe("25.0 %");
  });

  it("formats decimal values for Spanish presentation", () => {
    expect(formatDecimal(12.56, 1)).toBe("12,6");
    expect(formatDecimal(Number.NaN)).toBe("0");
  });

  it("builds year labels ignoring null values", () => {
    const entries = [{ year: 2020 }, { year: null }, { year: 2024 }];

    expect(firstYear(entries)).toBe(2020);
    expect(latestYear(entries)).toBe(2024);
    expect(yearSpanLabel(entries)).toBe("2020-2024");
    expect(yearSpanLabel([{ year: null }])).toBe("Sin serie temporal");
  });
});
