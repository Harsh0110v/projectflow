import { useState } from "react";

import AIEditableTask from "./AIEditableTask";

import type {
  AIGeneratedTask,
  AIProposal,
  AIProposalApproval,
} from "../types/aiPlanner";

import {
  normalizeReviewTasks,
  validateReviewTasks,
} from "../utils/aiReview";

interface Props {
  proposal: AIProposal;
  isBusy: boolean;
  onApprove: (approval: AIProposalApproval) => Promise<void>;
  onReject: () => Promise<void>;
}

export default function AIProposalReview({
  proposal,
  isBusy,
  onApprove,
  onReject,
}: Props) {
  const [tasks, setTasks] = useState(() =>
    [...proposal.generated_plan.tasks].sort(
      (a, b) => a.suggested_order - b.suggested_order,
    ),
  );

  const [error, setError] = useState("");

  function updateTask(index: number, task: AIGeneratedTask) {
    setTasks((current) =>
      current.map((item, position) =>
        position === index ? task : item,
      ),
    );

    setError("");
  }

  function removeTask(index: number) {
    if (tasks.length <= 1 || isBusy) return;

    setTasks((current) =>
      normalizeReviewTasks(
        current.filter((_, position) => position !== index),
      ),
    );

    setError("");
  }

  function resetTasks() {
    setTasks(
      [...proposal.generated_plan.tasks].sort(
        (a, b) => a.suggested_order - b.suggested_order,
      ),
    );

    setError("");
  }

  async function handleApprove() {
    if (isBusy || proposal.status !== "pending") return;

    const normalized = normalizeReviewTasks(tasks);
    const validationError = validateReviewTasks(normalized);

    if (validationError) {
      setError(validationError);
      return;
    }

    const confirmed = window.confirm(
      `Approve this proposal and create ${normalized.length} tasks?`,
    );

    if (!confirmed) return;

    setError("");
    await onApprove({ tasks: normalized });
  }

  async function handleReject() {
    if (isBusy || proposal.status !== "pending") return;

    const confirmed = window.confirm(
      "Reject this proposal? This action cannot be undone.",
    );

    if (!confirmed) return;

    setError("");
    await onReject();
  }

  if (proposal.status !== "pending") return null;

  return (
    <section className="mt-6 space-y-4 border-t border-gray-200 pt-6">
      <div>
        <h3 className="text-lg font-semibold text-gray-900">
          Review AI Proposal
        </h3>

        <p className="mt-1 text-sm text-gray-600">
          Edit or remove suggested tasks before adding them to
          your Kanban board.
        </p>
      </div>

      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-gray-600">
          {tasks.length} tasks selected
        </span>

        <button
          type="button"
          disabled={isBusy}
          onClick={resetTasks}
          className="text-sm font-medium text-blue-600 hover:underline disabled:opacity-50"
        >
          Reset changes
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      {tasks.map((task, index) => (
        <AIEditableTask
          key={index}
          task={task}
          position={index + 1}
          isBusy={isBusy}
          canRemove={tasks.length > 1}
          onChange={(updated) => updateTask(index, updated)}
          onRemove={() => removeTask(index)}
        />
      ))}

      <div className="rounded-lg bg-blue-50 p-3 text-sm text-blue-800">
        Approved tasks will be added to the To Do column.
        They will initially have no assignee or deadline.
      </div>

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          disabled={isBusy}
          onClick={handleApprove}
          className="rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:opacity-50"
        >
          Approve and Create {tasks.length} Tasks
        </button>

        <button
          type="button"
          disabled={isBusy}
          onClick={handleReject}
          className="rounded-lg border border-red-300 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
        >
          Reject Proposal
        </button>
      </div>
    </section>
  );
}