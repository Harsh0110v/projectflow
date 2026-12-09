import type { EventInput } from "@fullcalendar/core";

import type {
    CalendarEvent,
} from "../types/calendar";


const priorityColors = {

    high: "#dc2626",

    medium: "#d97706",

    low: "#16a34a",

};


export function getCalendarEventColor(
    event: CalendarEvent,
): string {

    if (event.event_type === "project") {

        return "#2563eb";

    }

    if (event.is_completed) {

        return "#64748b";

    }

    if (event.priority) {

        return priorityColors[event.priority];

    }

    return "#64748b";

}


export function convertCalendarEvents(
    events: CalendarEvent[],
): EventInput[] {

    return events.map((event) => {

        const color = getCalendarEventColor(event);

        let title = event.title;

        if (event.event_type === "project") {

            title = `Project: ${event.title}`;

        } else if (event.is_overdue) {

            title = `Overdue: ${event.title}`;

        }

        return {

            id: event.id,

            title,

            start: event.date,

            allDay: true,

            backgroundColor: color,

            borderColor: color,

            textColor: "#ffffff",

            editable: false,

            extendedProps: {

                calendarEvent: event,

            },

        };

    });

}