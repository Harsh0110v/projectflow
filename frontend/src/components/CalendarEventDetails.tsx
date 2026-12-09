import { Link } from "react-router-dom";

import type {
    CalendarEvent,
} from "../types/calendar";


interface CalendarEventDetailsProps {

    event: CalendarEvent;

    onClose: () => void;

}


const priorityStyles = {

    high: "bg-red-100 text-red-700",

    medium: "bg-amber-100 text-amber-700",

    low: "bg-green-100 text-green-700",

};


function formatDate(value: string): string {

    return new Date(
        `${value}T00:00:00`
    ).toLocaleDateString("en-GB", {

        day: "numeric",

        month: "long",

        year: "numeric",

    });

}


export default function CalendarEventDetails({

    event,
    onClose,

}: CalendarEventDetailsProps) {

    return (

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

            <div className="flex items-start justify-between gap-4">

                <div>

                    <p className="text-xs font-semibold uppercase tracking-wide text-blue-600">

                        {event.event_type === "project"
                            ? "Project Deadline"
                            : "Task Deadline"}

                    </p>

                    <h2 className="mt-2 break-all text-xl font-bold text-slate-800">

                        {event.title}

                    </h2>

                </div>


                <button
                    type="button"
                    onClick={onClose}
                    aria-label="Close event details"
                    className="rounded-lg px-3 py-1 text-xl text-slate-500 hover:bg-slate-100"
                >

                    ×

                </button>

            </div>


            <dl className="mt-6 space-y-4 text-sm">

                <div>

                    <dt className="font-medium text-slate-500">

                        Project

                    </dt>

                    <dd className="mt-1 text-slate-800">

                        {event.project_name}

                    </dd>

                </div>


                <div>

                    <dt className="font-medium text-slate-500">

                        Deadline

                    </dt>

                    <dd className="mt-1 text-slate-800">

                        {formatDate(event.date)}

                    </dd>

                </div>


                {event.event_type === "task" && (

                    <>

                        <div>

                            <dt className="font-medium text-slate-500">

                                Assignee

                            </dt>

                            <dd className="mt-1 text-slate-800">

                                {event.assignee_name ?? "Unassigned"}

                            </dd>

                        </div>


                        {event.priority && (

                            <div>

                                <dt className="font-medium text-slate-500">

                                    Priority

                                </dt>

                                <dd className="mt-2">

                                    <span
                                        className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${
                                            priorityStyles[event.priority]
                                        }`}
                                    >

                                        {event.priority}

                                    </span>

                                </dd>

                            </div>

                        )}


                        <div>

                            <dt className="font-medium text-slate-500">

                                Status

                            </dt>

                            <dd className="mt-1">

                                {event.is_completed ? (

                                    <span className="font-medium text-green-600">

                                        Completed

                                    </span>

                                ) : event.is_overdue ? (

                                    <span className="font-medium text-red-600">

                                        Overdue

                                    </span>

                                ) : (

                                    <span className="font-medium text-amber-600">

                                        Pending

                                    </span>

                                )}

                            </dd>

                        </div>

                    </>

                )}

            </dl>


            <div className="mt-6 border-t border-slate-200 pt-4">

                <Link
                    to={`/workspaces/${event.workspace_id}/projects/${event.project_id}`}
                    className="inline-block rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
                >

                    Open Project

                </Link>

            </div>

        </section>

    );

}