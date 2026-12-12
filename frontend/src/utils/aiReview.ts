import type { AIGeneratedTask } from "../types/aiPlanner";

export function normalizeReviewTasks(
  tasks: AIGeneratedTask[],
): AIGeneratedTask[] {
  return tasks.map((task, index) => ({
    ...task,
    title: task.title.trim(),
    description: task.description.trim(),
    phase: task.phase.trim(),
    priority_reason: task.priority_reason.trim(),
    suggested_order: index + 1,
  }));
}

export function validateReviewTasks(
  tasks: AIGeneratedTask[],
): string | null {
  if (tasks.length < 1 || tasks.length > 15) {
    return "A proposal must contain between 1 and 15 tasks.";
  }

  const titles = new Set<string>();

  for (const task of normalizeReviewTasks(tasks)) {
    const prefix = `Task ${task.suggested_order}`;

    if (task.title.length < 2 || task.title.length > 200) {
      return `${prefix}: Title must contain 2–200 characters.`;
    }

    if (
      task.description.length < 10 ||
      task.description.length > 2000
    ) {
      return `${prefix}: Description must contain 10–2000 characters.`;
    }

    if (task.phase.length < 2 || task.phase.length > 100) {
      return `${prefix}: Phase must contain 2–100 characters.`;
    }

    if (
      task.priority_reason.length < 5 ||
      task.priority_reason.length > 500
    ) {
      return `${prefix}: Priority reason must contain 5–500 characters.`;
    }

    const title = task.title.toLowerCase();

    if (titles.has(title)) {
      return "Task titles must be unique.";
    }

    titles.add(title);
  }

  return null;
}