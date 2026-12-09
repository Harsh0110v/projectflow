import type {
    CalendarEvent,
    CalendarFilters,
} from "../types/calendar";


export function filterCalendarEvents(
    events: CalendarEvent[],
    filters: CalendarFilters,
): CalendarEvent[] {

    return events.filter((event) => {

        if (
            filters.projectId !== "all" &&
            event.project_id.toString() !== filters.projectId
        ) {

            return false;

        }

        if (
            filters.eventType !== "all" &&
            event.event_type !== filters.eventType
        ) {

            return false;

        }

        if (filters.assigneeId !== "all") {

            if (event.event_type !== "task") {

                return false;

            }

            if (filters.assigneeId === "unassigned") {

                if (event.assignee_id !== null) {

                    return false;

                }

            } else if (
                event.assignee_id?.toString() !== filters.assigneeId
            ) {

                return false;

            }

        }

        if (
            !filters.showCompleted &&
            event.event_type === "task" &&
            event.is_completed
        ) {

            return false;

        }

        return true;

    });

}