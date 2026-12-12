import { describe, expect, it } from "vitest";
import { normalizeReviewTasks, validateReviewTasks } from "./aiReview";
import type { AIGeneratedTask } from "../types/aiPlanner";

const task: AIGeneratedTask = {
  title: "Create login page",
  description: "Implement the user authentication interface.",
  phase: "Development",
  suggested_order: 1,
  priority: "high",
  priority_reason: "Authentication is required before other features.",
};

describe("AI review validation", () => {
  it("accepts a valid task", () => {
    expect(validateReviewTasks([task])).toBeNull();
  });

  it("rejects an empty proposal", () => {
    expect(validateReviewTasks([])).not.toBeNull();
  });

  it("rejects more than 15 tasks", () => {
    expect(validateReviewTasks(Array(16).fill(task))).not.toBeNull();
  });

  it("rejects an invalid title", () => {
    expect(validateReviewTasks([{ ...task, title: " " }])).not.toBeNull();
  });

  it("rejects a short description", () => {
    expect(validateReviewTasks([{ ...task, description: "Short" }])).not.toBeNull();
  });

  it("rejects an invalid phase", () => {
    expect(validateReviewTasks([{ ...task, phase: "" }])).not.toBeNull();
  });

  it("rejects an invalid priority reason", () => {
    expect(validateReviewTasks([{ ...task, priority_reason: "" }])).not.toBeNull();
  });

  it("rejects duplicate titles regardless of case", () => {
    expect(validateReviewTasks([
      task, { ...task, title: " CREATE LOGIN PAGE " },
    ])).not.toBeNull();
  });

  it("trims unnecessary whitespace", () => {
    const result = normalizeReviewTasks([{ ...task, title: " Login page " }]);
    expect(result[0].title).toBe("Login page");
  });

  it("reorders tasks after removal", () => {
    const result = normalizeReviewTasks([
      { ...task, suggested_order: 3 },
      { ...task, suggested_order: 5 },
    ]);
    expect(result.map((item) => item.suggested_order)).toEqual([1, 2]);
  });

  it("does not modify original tasks", () => {
    const original = { ...task, suggested_order: 5 };
    normalizeReviewTasks([original]);
    expect(original.suggested_order).toBe(5);
  });
});