import { useEffect, useRef, useState } from "react";

import AIPlannerForm from "./AIPlannerForm";
import AIPlanPreview from "./AIPlanPreview";
import AIProposalHistory from "./AIProposalHistory";
import AIProposalReview from "./AIProposalReview";

import { useAuth } from "../context/useAuth";
import { canReviewAIProposal } from "../utils/aiPermissions";

import {
  generateAIPlan,
  getAIProposals,
  approveAIProposal,
  rejectAIProposal,
} from "../services/aiPlannerService";

import type {
  AIPlanRequest,
  AIProposal,
  AIProposalApproval,
} from "../types/aiPlanner";

import type { ProjectRole } from "../types/project";

interface Props {
  workspaceId: number;
  projectId: number;
  projectName: string;
  projectDescription: string | null;
  currentRole: ProjectRole;
  onApproved: () => void;
}

export default function AIProjectPlanner({
  workspaceId,
  projectId,
  projectName,
  projectDescription,
  currentRole,
  onApproved,
}: Props) {
  const { token } = useAuth();

  const [proposals, setProposals] = useState<AIProposal[]>([]);
  const [selectedProposalId, setSelectedProposalId] =
    useState<number | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isReviewing, setIsReviewing] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshCount, setRefreshCount] = useState(0);

  const actionInProgress = useRef(false);

  const isBusy = isLoading || isGenerating || isReviewing;

  const selectedProposal = proposals.find(
    (proposal) => proposal.id === selectedProposalId,
  );

  const canReview = canReviewAIProposal(currentRole);

  function clearMessages() {
    setError("");
    setSuccess("");
  }

  function replaceProposal(proposal: AIProposal) {
    setProposals((current) =>
      current.map((item) =>
        item.id === proposal.id ? proposal : item,
      ),
    );
  }

  useEffect(() => {
    if (!token) return;

    let cancelled = false;

    getAIProposals(workspaceId, projectId, token)
      .then((data) => {
        if (cancelled) return;

        setProposals(data);

        setSelectedProposalId((current) =>
          data.some((proposal) => proposal.id === current)
            ? current
            : data[0]?.id ?? null,
        );
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load AI proposals.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [workspaceId, projectId, token, refreshCount]);

  function handleRefresh() {
    if (!token || isBusy || actionInProgress.current) return;

    clearMessages();
    setIsLoading(true);
    setRefreshCount((current) => current + 1);
  }

  function handleSelect(proposal: AIProposal) {
    if (isBusy || actionInProgress.current) return;

    clearMessages();
    setSelectedProposalId(proposal.id);
  }

  async function handleGenerate(data: AIPlanRequest) {
    if (!token || isBusy || actionInProgress.current) return;

    actionInProgress.current = true;
    setIsGenerating(true);
    clearMessages();

    try {
      const proposal = await generateAIPlan(
        workspaceId,
        projectId,
        data,
        token,
      );

      setProposals((current) => [
        proposal,
        ...current.filter((item) => item.id !== proposal.id),
      ]);

      setSelectedProposalId(proposal.id);

      setSuccess(
        `AI generated ${proposal.generated_plan.tasks.length} tasks.`,
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate an AI project plan.",
      );
    } finally {
      actionInProgress.current = false;
      setIsGenerating(false);
    }
  }

  async function handleReview(
    approval?: AIProposalApproval,
  ) {
    if (
      !token ||
      !canReview ||
      !selectedProposal ||
      selectedProposal.status !== "pending" ||
      isBusy ||
      actionInProgress.current
    ) {
      return;
    }

    actionInProgress.current = true;
    setIsReviewing(true);
    clearMessages();

    try {
      if (approval) {
        const result = await approveAIProposal(
          workspaceId,
          projectId,
          selectedProposal.id,
          approval,
          token,
        );

        replaceProposal(result.proposal);

        setSuccess(
          `${result.created_task_count} tasks added to the Kanban board.`,
        );

        onApproved();
      } else {
        const proposal = await rejectAIProposal(
          workspaceId,
          projectId,
          selectedProposal.id,
          token,
        );

        replaceProposal(proposal);
        setSuccess("AI proposal rejected successfully.");
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to review the AI proposal.",
      );
    } finally {
      actionInProgress.current = false;
      setIsReviewing(false);
    }
  }

  return (
    <section className="rounded-xl border border-gray-200 bg-white p-6">
      <div className="mb-6">
        <h2 className="text-xl font-semibold text-gray-900">
          AI Project Planner
        </h2>

        <p className="mt-1 text-sm text-gray-600">
          Generate and review suggested tasks for {projectName}.
        </p>

        <span className="mt-2 inline-block rounded-full bg-purple-50 px-3 py-1 text-xs font-medium text-purple-700">
          Powered by Gemini
        </span>
      </div>

      {error && (
        <div
          role="alert"
          className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      {success && (
        <div
          role="status"
          className="mb-4 rounded-lg bg-green-50 p-3 text-sm text-green-700"
        >
          {success}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6">
          <AIPlannerForm
            initialDescription={projectDescription ?? ""}
            isGenerating={isBusy}
            onGenerate={handleGenerate}
          />

          <AIProposalHistory
            proposals={proposals}
            selectedProposalId={selectedProposalId}
            isLoading={isLoading}
            isBusy={isBusy}
            onSelect={handleSelect}
            onRefresh={handleRefresh}
          />
        </div>

        <div className="min-w-0 xl:col-span-2">
          {selectedProposal ? (
            <>
              <AIPlanPreview proposal={selectedProposal} />

              {selectedProposal.status === "pending" &&
                (canReview ? (
                  <AIProposalReview
                    key={selectedProposal.id}
                    proposal={selectedProposal}
                    isBusy={isBusy}
                    onApprove={handleReview}
                    onReject={() => handleReview()}
                  />
                ) : (
                  <div className="mt-4 rounded-lg bg-gray-100 p-4 text-sm text-gray-600">
                    Only workspace owners, administrators and
                    project managers can approve or reject
                    AI proposals.
                  </div>
                ))}

              {isReviewing && (
                <p className="mt-4 text-sm text-gray-600">
                  Processing proposal...
                </p>
              )}
            </>
          ) : (
            <div className="rounded-lg border border-dashed border-gray-300 p-8 text-center text-sm text-gray-500">
              {isLoading
                ? "Loading AI proposals..."
                : "Generate or select a proposal to view its tasks."}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}