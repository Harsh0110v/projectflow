import { useState } from "react";

import { Link } from "react-router-dom";

import type {
    DashboardTask,
} from "../types/dashboard";


interface DashboardMyTasksProps {

    tasks: DashboardTask[];

}


type TaskFilter = "all" | "pending" | "completed" | "overdue";


const priorityStyles = {

    high: "bg-red-100 text-red-700",
    medium: "bg-amber-100 text-amber-700",
    low: "bg-green-100 text-green-700",

};


function formatDate(value: string | null): string {

    if (!value) {

        return "No deadline";

    }

    return new Date(
        `${value}T00:00:00`
    ).toLocaleDateString("en-GB");

}


export default function DashboardMyTasks({

    tasks,

}: DashboardMyTasksProps) {

    const [filter, setFilter] =
        useState<TaskFilter>("pending");


    const filteredTasks = tasks.filter((task) => {

        switch (filter) {

            case "pending":

                return !task.is_completed;

            case "completed":

                return task.is_completed;

            case "overdue":

                return task.is_overdue;

            default:

                return true;

        }

    });


    const filters: {
        label: string;
        value: TaskFilter;
    }[] = [

        { label: "All", value: "all" },

        { label: "Pending", value: "pending" },

        { label: "Completed", value: "completed" },

        { label: "Overdue", value: "overdue" },

    ];


    return (

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">

                <div>

                    <h3 className="font-semibold text-slate-800">

                        My Tasks

                    </h3>

                    <p className="mt-1 text-sm text-slate-500">

                        Tasks assigned to you

                    </p>

                </div>

                <span className="text-sm text-slate-500">

                    {filteredTasks.length} tasks

                </span>

            </div>


            <div className="mb-4 flex flex-wrap gap-2">

                {filters.map((item) => (

                    <button
                        key={item.value}
                        type="button"
                        onClick={() => setFilter(item.value)}
                        aria-pressed={filter === item.value}
                        className={`rounded-lg px-3 py-1.5 text-sm ${
                            filter === item.value
                                ? "bg-blue-600 text-white"
                                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                        }`}
                    >

                        {item.label}

                    </button>

                ))}

            </div>


            {filteredTasks.length === 0 && (

                <p className="py-6 text-center text-sm text-slate-500">

                    No tasks match this filter.

                </p>

            )}


            {filteredTasks.length > 0 && (

                <div className="overflow-x-auto">

                    <table className="w-full text-left text-sm">

                        <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">

                            <tr>

                                <th className="p-3">Task</th>

                                <th className="p-3">Project</th>

                                <th className="p-3">Priority</th>

                                <th className="p-3">Status</th>

                                <th className="p-3">Deadline</th>

                            </tr>

                        </thead>

                        <tbody>

                            {filteredTasks.map((task) => (

                                <tr
                                    key={task.task_id}
                                    className="border-b border-slate-100"
                                >

                                    <td className="p-3 font-medium text-slate-800">

                                        {task.title}

                                    </td>

                                    <td className="p-3">

                                        <Link
                                            to={`/workspaces/${task.workspace_id}/projects/${task.project_id}`}
                                            className="text-blue-600 hover:underline"
                                        >

                                            {task.project_name}

                                        </Link>

                                    </td>

                                    <td className="p-3">

                                        <span
                                            className={`rounded-full px-2.5 py-1 text-xs font-medium capitalize ${
                                                priorityStyles[task.priority]
                                            }`}
                                        >

                                            {task.priority}

                                        </span>

                                    </td>

                                    <td className="p-3 text-slate-600">

                                        {task.column_name}

                                    </td>

                                    <td className="p-3">

                                        <span
                                            className={
                                                task.is_overdue
                                                    ? "font-medium text-red-600"
                                                    : "text-slate-600"
                                            }
                                        >

                                            {formatDate(task.deadline)}

                                        </span>

                                        {task.is_overdue && (

                                            <p className="mt-1 text-xs text-red-600">

                                                Overdue

                                            </p>

                                        )}

                                    </td>

                                </tr>

                            ))}

                        </tbody>

                    </table>

                </div>

            )}

        </section>

    );

}