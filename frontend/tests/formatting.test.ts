import { describe, expect, it } from "vitest";
import { eventLabel, eventSummary, formatCosts, formatDuration, formatTimestamp, formatTokens, fullTimestamp, truncateIdentifier } from "@/lib/formatting";
import { event } from "./fixtures";

describe("formatting utilities", () => {
  it.each([[null, "—"], [999, "999 ms"], [1234, "1.23 s"], [61000, "1m 1s"]] as const)("formats duration %s", (input, expected) => expect(formatDuration(input)).toBe(expected));
  it("formats UTC timestamps deterministically", () => { expect(formatTimestamp("2026-07-18T10:30:00Z")).toContain("18 Jul 2026"); expect(formatTimestamp(null)).toBe("—"); expect(fullTimestamp("2026-07-18T10:30:00Z")).toBe("2026-07-18T10:30:00.000Z"); });
  it("formats tokens and preserves each currency and decimal string", () => { expect(formatTokens(1234567)).toBe("1,234,567"); expect(formatCosts({ XYZ: "2.00000000", USD: "0.00150000" })).toEqual(["USD 0.00150000", "XYZ 2.00000000"]); expect(formatCosts({})).toEqual(["—"]); });
  it("truncates identifiers while retaining both ends", () => expect(truncateIdentifier("1234567890abcdefghij", 4)).toBe("1234…ghij"));
  it("labels and summarizes stored event evidence", () => { expect(eventLabel("test.run.completed")).toBe("Test Run Completed"); expect(eventSummary(event(1, "2026-07-18T10:00:00Z"))).toBe("command: pytest -q"); });
});
