import type {

    CalendarFilters,
    CalendarProject,
    CalendarAssignee,

} from "../types/calendar";


interface CalendarFilterBarProps {

    filters: CalendarFilters;

    projects: CalendarProject[];

    assignees: CalendarAssignee[];

    onChange: (filters: CalendarFilters) => void;

}


export default function CalendarFilterBar({

    filters,
    projects,
    assignees,
    onChange,

}: CalendarFilterBarProps) {

    const selectClassName =
        "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700";


    function resetFilters() {

        onChange({

            projectId: "all",

            assigneeId: "all",

            eventType: "all",

            showCompleted: true,

        });

    }


    return (

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

            <div className="mb-4 flex items-center justify-between">

                <h3 className="font-semibold text-slate-800">

                    Calendar Filters

                </h3>

                <button
                    type="button"
                    onClick={resetFilters}
                    className="text-sm font-medium text-blue-600 hover:underline"
                >

                    Reset Filters

                </button>

            </div>


            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">

                <label className="text-sm font-medium text-slate-700">

                    Project

                    <select
                        value={filters.projectId}
                        onChange={(event) => onChange({

                            ...filters,

                            projectId: event.target.value,

                        })}
                        className={selectClassName}
                    >

                        <option value="all">

                            All Projects

                        </option>

                        {projects.map((project) => (

                            <option
                                key={project.id}
                                value={project.id.toString()}
                            >

                                {project.name}

                            </option>

                        ))}

                    </select>

                </label>


                <label className="text-sm font-medium text-slate-700">

                    Assignee

                    <select
                        value={filters.assigneeId}
                        onChange={(event) => onChange({

                            ...filters,

                            assigneeId: event.target.value,

                        })}
                        className={selectClassName}
                    >

                        <option value="all">

                            All Assignees

                        </option>

                        <option value="unassigned">

                            Unassigned

                        </option>

                        {assignees.map((assignee) => (

                            <option
                                key={assignee.id}
                                value={assignee.id.toString()}
                            >

                                {assignee.full_name}

                            </option>

                        ))}

                    </select>

                </label>


                <label className="text-sm font-medium text-slate-700">

                    Event Type

                    <select
                        value={filters.eventType}
                        onChange={(event) => onChange({

                            ...filters,

                            eventType: event.target.value as
                                CalendarFilters["eventType"],

                        })}
                        className={selectClassName}
                    >

                        <option value="all">

                            All Events

                        </option>

                        <option value="task">

                            Task Deadlines

                        </option>

                        <option value="project">

                            Project Deadlines

                        </option>

                    </select>

                </label>


                <label className="flex items-center gap-2 self-end rounded-lg bg-slate-50 p-3 text-sm text-slate-700">

                    <input
                        type="checkbox"
                        checked={filters.showCompleted}
                        onChange={(event) => onChange({

                            ...filters,

                            showCompleted: event.target.checked,

                        })}
                        className="h-4 w-4 accent-blue-600"
                    />

                    Show Completed Tasks

                </label>

            </div>

        </section>

    );

}