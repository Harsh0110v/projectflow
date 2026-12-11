import { useState } from "react";

import type { FormEvent } from "react";

import type { AIPlanRequest } from "../types/aiPlanner";


interface AIPlannerFormProps {
    initialDescription: string;
    isGenerating: boolean;
    onGenerate: (data: AIPlanRequest) => Promise<void>;
}


export default function AIPlannerForm({
    initialDescription,
    isGenerating,
    onGenerate,
}: AIPlannerFormProps) {

    const [description, setDescription] = useState(
        initialDescription
    );

    const [taskCount, setTaskCount] = useState(8);

    const [error, setError] = useState("");


    async function handleSubmit(
        event: FormEvent<HTMLFormElement>
    ) {

        event.preventDefault();

        setError("");

        const trimmedDescription = description.trim();

        if (trimmedDescription.length < 20) {

            setError(
                "Please enter at least 20 characters."
            );

            return;
        }

        if (trimmedDescription.length > 5000) {

            setError(
                "Description cannot exceed 5000 characters."
            );

            return;
        }

        if (
            !Number.isInteger(taskCount) ||
            taskCount < 3 ||
            taskCount > 15
        ) {

            setError(
                "Please select between 3 and 15 tasks."
            );

            return;
        }

        await onGenerate({
            project_description: trimmedDescription,
            task_count: taskCount,
        });
    }


    return (

        <form
            onSubmit={handleSubmit}
            className="space-y-4"
        >

            <div>

                <label
                    htmlFor="ai-project-description"
                    className="block text-sm font-medium text-slate-700"
                >
                    Project description
                </label>

                <textarea
                    id="ai-project-description"
                    value={description}
                    onChange={(event) =>
                        setDescription(event.target.value)
                    }
                    rows={5}
                    maxLength={5000}
                    disabled={isGenerating}
                    placeholder="Describe what you want to build..."
                    className="mt-2 w-full rounded-lg border border-slate-300 p-3 text-sm focus:border-indigo-500 focus:outline-none"
                />

                <p className="mt-1 text-right text-xs text-slate-500">
                    {description.length}/5000 characters
                </p>

            </div>

            <div>

                <label
                    htmlFor="ai-task-count"
                    className="block text-sm font-medium text-slate-700"
                >
                    Number of proposed tasks
                </label>

                <select
                    id="ai-task-count"
                    value={taskCount}
                    disabled={isGenerating}
                    onChange={(event) =>
                        setTaskCount(Number(event.target.value))
                    }
                    className="mt-2 rounded-lg border border-slate-300 bg-white p-2 text-sm"
                >

                    {Array.from(
                        { length: 13 },
                        (_, index) => index + 3
                    ).map((count) => (

                        <option
                            key={count}
                            value={count}
                        >
                            {count} tasks
                        </option>

                    ))}

                </select>

            </div>

            {error && (

                <p
                    role="alert"
                    className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
                >
                    {error}
                </p>

            )}

            <button
                type="submit"
                disabled={isGenerating}
                className="rounded-lg bg-indigo-600 px-5 py-3 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
                {isGenerating
                    ? "Generating project plan..."
                    : "Generate AI Project Plan"}
            </button>

            <p className="text-xs text-slate-500">
                AI-generated tasks require human review.
                Generating a plan does not create Kanban tasks.
            </p>

        </form>

    );
}