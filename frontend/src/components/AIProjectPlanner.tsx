import {
    useEffect,
    useRef,
    useState,
} from "react";

import { useAuth } from "../context/useAuth";

import {
    generateAIPlan,
    getAIProposals,
} from "../services/aiPlannerService";

import type {
    AIPlanRequest,
    AIProposal,
} from "../types/aiPlanner";

import AIPlannerForm from "./AIPlannerForm";
import AIPlanPreview from "./AIPlanPreview";
import AIProposalHistory from "./AIProposalHistory";


interface AIProjectPlannerProps {
    workspaceId: number;
    projectId: number;
    projectName: string;
    projectDescription: string | null;
}


export default function AIProjectPlanner({
    workspaceId,
    projectId,
    projectName,
    projectDescription,
}: AIProjectPlannerProps) {

    const { token } = useAuth();

    const [proposals, setProposals] = useState<AIProposal[]>([]);

    const [selectedProposalId, setSelectedProposalId] =
        useState<number | null>(null);

    const [isLoading, setIsLoading] = useState(true);

    const [isGenerating, setIsGenerating] = useState(false);

    const [error, setError] = useState("");

    const [success, setSuccess] = useState("");

    const [refreshCount, setRefreshCount] = useState(0);

    const generationInProgress = useRef(false);

    const selectedProposal = proposals.find(
        (proposal) => proposal.id === selectedProposalId
    );


    useEffect(() => {

        if (!token) {

            return;
        }

        let cancelled = false;

        getAIProposals(
            workspaceId,
            projectId,
            token,
        )
            .then((result) => {

                if (cancelled) {

                    return;
                }

                setProposals(result);

                setSelectedProposalId((currentId) => {

                    const stillExists = result.some(
                        (proposal) => proposal.id === currentId
                    );

                    return stillExists
                        ? currentId
                        : result[0]?.id ?? null;
                });

            })
            .catch((requestError: unknown) => {

                if (cancelled) {

                    return;
                }

                setError(
                    requestError instanceof Error
                        ? requestError.message
                        : "Unable to load AI proposals."
                );

            })
            .finally(() => {

                if (!cancelled) {

                    setIsLoading(false);
                }

            });

        return () => {

            cancelled = true;
        };

    }, [
        workspaceId,
        projectId,
        token,
        refreshCount,
    ]);


    function handleRefresh() {

        if (
            !token ||
            isLoading ||
            generationInProgress.current
        ) {

            return;
        }

        setIsLoading(true);

        setError("");

        setSuccess("");

        setRefreshCount((current) => current + 1);
    }


    async function handleGenerate(data: AIPlanRequest) {

        if (
            !token ||
            isLoading ||
            generationInProgress.current
        ) {

            return;
        }

        generationInProgress.current = true;

        setIsGenerating(true);

        setError("");

        setSuccess("");

        try {

            const proposal = await generateAIPlan(
                workspaceId,
                projectId,
                data,
                token,
            );

            setProposals((currentProposals) => [

                proposal,

                ...currentProposals.filter(
                    (item) => item.id !== proposal.id
                ),

            ]);

            setSelectedProposalId(proposal.id);

            setSuccess(
                `Successfully generated ${proposal.generated_plan.tasks.length} proposed tasks.`
            );

        } catch (requestError) {

            setError(
                requestError instanceof Error
                    ? requestError.message
                    : "Unable to generate an AI project plan."
            );

        } finally {

            generationInProgress.current = false;

            setIsGenerating(false);
        }
    }


    return (

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

            <div className="mb-6">

                <div className="flex flex-wrap items-center gap-3">

                    <h2 className="text-xl font-semibold text-slate-900">
                        AI Project Planner
                    </h2>

                    <span className="rounded-full bg-indigo-100 px-3 py-1 text-xs font-medium text-indigo-700">
                        Powered by Gemini
                    </span>

                </div>

                <p className="mt-2 text-sm text-slate-600">
                    Generate actionable tasks and recommended
                    next steps for {projectName}.
                </p>

            </div>

            {error && (

                <div
                    role="alert"
                    className="mb-4 rounded-lg bg-red-50 p-4 text-sm text-red-700"
                >
                    {error}
                </div>

            )}

            {success && (

                <div
                    role="status"
                    className="mb-4 rounded-lg bg-green-50 p-4 text-sm text-green-700"
                >
                    {success}
                </div>

            )}

            <div className="grid gap-6 xl:grid-cols-3">

                <div className="space-y-6">

                    <AIPlannerForm
                        initialDescription={
                            projectDescription ?? ""
                        }
                        isGenerating={
                            isGenerating || isLoading
                        }
                        onGenerate={handleGenerate}
                    />

                    <div className="border-t border-slate-200 pt-5">

                        <AIProposalHistory
                            proposals={proposals}
                            selectedProposalId={
                                selectedProposalId
                            }
                            isLoading={isLoading}
                            isBusy={isGenerating}
                            onSelect={(proposal) =>
                                setSelectedProposalId(
                                    proposal.id
                                )
                            }
                            onRefresh={handleRefresh}
                        />

                    </div>

                </div>

                <div className="xl:col-span-2">

                    {isGenerating && (

                        <div
                            role="status"
                            className="mb-4 rounded-lg border border-indigo-200 bg-indigo-50 p-4 text-sm text-indigo-700"
                        >
                            Gemini is generating your project plan.
                            Please wait and do not submit another request.
                        </div>

                    )}

                    {selectedProposal ? (

                        <AIPlanPreview
                            proposal={selectedProposal}
                        />

                    ) : (

                        <div className="flex min-h-64 items-center justify-center rounded-lg border border-dashed border-slate-300 p-6 text-center">

                            <div>

                                <h3 className="font-medium text-slate-700">
                                    Your AI-generated plan
                                </h3>

                                <p className="mt-2 text-sm text-slate-500">
                                    {isLoading
                                        ? "Loading project proposals..."
                                        : "Generate or select a proposal to view its tasks."}
                                </p>

                            </div>

                        </div>

                    )}

                </div>

            </div>

        </section>

    );
}