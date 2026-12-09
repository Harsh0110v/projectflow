import { describe, expect, it } from "vitest";

import { filterCalendarEvents } from "./calendarFilters";

import {
    getCalendarEventColor,
    convertCalendarEvents,
} from "./calendarEvents";

import type {
    CalendarEvent,
    CalendarFilters,
} from "../types/calendar";


const defaultFilters: CalendarFilters = {

    projectId: "all",
    assigneeId: "all",
    eventType: "all",
    showCompleted: true,

};


const baseEvent: CalendarEvent = {

    id: "task-1",
    title: "Backend Development",
    event_type: "task",
    date: "2027-01-10",
    workspace_id: 1,
    project_id: 1,
    project_name: "ProjectFlow",
    task_id: 1,
    assignee_id: 2,
    assignee_name: "Test User",
    priority: "high",
    is_completed: false,
    is_overdue: false,

};


const events: CalendarEvent[] = [

    baseEvent,

    {
        ...baseEvent,
        id: "task-2",
        task_id: 2,
        title: "Testing",
        project_id: 2,
        project_name: "Testing Project",
        priority: "medium",
        assignee_id: null,
        assignee_name: null,
        is_completed: true,
    },

    {
        ...baseEvent,
        id: "project-1",
        title: "ProjectFlow",
        event_type: "project",
        task_id: null,
        assignee_id: null,
        assignee_name: null,
        priority: null,
    },

];


describe("Calendar filtering", () => {

    it("returns all events by default", () => {

        expect(
            filterCalendarEvents(events, defaultFilters)
        ).toHaveLength(3);

    });


    it("filters by project", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            projectId: "1",
        });

        expect(result).toHaveLength(2);

    });


    it("filters by assignee", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            assigneeId: "2",
        });

        expect(result.map((event) => event.id))
            .toEqual(["task-1"]);

    });


    it("filters unassigned tasks", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            assigneeId: "unassigned",
        });

        expect(result.map((event) => event.id))
            .toEqual(["task-2"]);

    });


    it("filters project deadlines", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            eventType: "project",
        });

        expect(result.map((event) => event.id))
            .toEqual(["project-1"]);

    });


    it("filters task deadlines", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            eventType: "task",
        });

        expect(result).toHaveLength(2);

    });


    it("hides completed tasks", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            showCompleted: false,
        });

        expect(result.map((event) => event.id))
            .toEqual(["task-1", "project-1"]);

    });


    it("combines multiple filters", () => {

        const result = filterCalendarEvents(events, {
            ...defaultFilters,
            projectId: "1",
            assigneeId: "2",
            eventType: "task",
            showCompleted: false,
        });

        expect(result).toEqual([baseEvent]);

    });


    it("handles empty events", () => {

        expect(
            filterCalendarEvents([], defaultFilters)
        ).toEqual([]);

    });

});


describe("Calendar event styling", () => {

    it("uses red for high priority", () => {

        expect(
            getCalendarEventColor(baseEvent)
        ).toBe("#dc2626");

    });


    it("uses amber for medium priority", () => {

        expect(
            getCalendarEventColor({
                ...baseEvent,
                priority: "medium",
            })
        ).toBe("#d97706");

    });


    it("uses green for low priority", () => {

        expect(
            getCalendarEventColor({
                ...baseEvent,
                priority: "low",
            })
        ).toBe("#16a34a");

    });


    it("uses grey for completed tasks", () => {

        expect(
            getCalendarEventColor(events[1])
        ).toBe("#64748b");

    });


    it("uses blue for project deadlines", () => {

        expect(
            getCalendarEventColor(events[2])
        ).toBe("#2563eb");

    });


    it("adds overdue labels", () => {

        const result = convertCalendarEvents([
            {
                ...baseEvent,
                is_overdue: true,
            },
        ]);

        expect(result[0].title)
            .toBe("Overdue: Backend Development");

    });


    it("creates read-only all-day events", () => {

        const result = convertCalendarEvents([baseEvent]);

        expect(result[0].allDay).toBe(true);

        expect(result[0].editable).toBe(false);

        expect(result[0].start).toBe(baseEvent.date);

    });

});