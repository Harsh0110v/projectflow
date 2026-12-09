import { useEffect, useMemo, useState } from "react";

import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";

import type { EventClickArg } from "@fullcalendar/core";

import Navbar from "../components/Navbar";
import CalendarFilterBar from "../components/CalendarFilterBar";
import CalendarEventDetails from "../components/CalendarEventDetails";

import { useAuth } from "../context/useAuth";

import { getCalendar } from "../services/calendarService";

import { filterCalendarEvents } from "../utils/calendarFilters";
import { convertCalendarEvents } from "../utils/calendarEvents";

import type {
    CalendarEvent,
    CalendarFilters,
    CalendarResponse,
} from "../types/calendar";


const defaultFilters: CalendarFilters = {

    projectId: "all",

    assigneeId: "all",

    eventType: "all",

    showCompleted: true,

};


const calendarLegend = [

    { label: "Project Deadline", color: "#2563eb" },

    { label: "High Priority", color: "#dc2626" },

    { label: "Medium Priority", color: "#d97706" },

    { label: "Low Priority", color: "#16a34a" },

    { label: "Completed", color: "#64748b" },

];


export default function CalendarPage() {

    const { token } = useAuth();

    const [calendar, setCalendar] =
        useState<CalendarResponse | null>(null);

    const [filters, setFilters] =
        useState<CalendarFilters>(defaultFilters);

    const [selectedEvent, setSelectedEvent] =
        useState<CalendarEvent | null>(null);

    const [selectedDate, setSelectedDate] =
        useState<string | null>(null);

    const [isLoading, setIsLoading] = useState(true);

    const [error, setError] = useState("");

    const [refreshCount, setRefreshCount] = useState(0);


    useEffect(() => {

        if (!token) {

            return;

        }

        const authToken = token;

        let cancelled = false;


        async function loadCalendar() {

            setIsLoading(true);

            setError("");

            try {

                const response = await getCalendar(authToken);

                if (!cancelled) {

                    setCalendar(response);

                }

            } catch (error) {

                if (!cancelled) {

                    setCalendar(null);

                    setError(
                        error instanceof Error
                            ? error.message
                            : "Unable to load calendar."
                    );

                }

            } finally {

                if (!cancelled) {

                    setIsLoading(false);

                }

            }

        }


        void loadCalendar();


        return () => {

            cancelled = true;

        };

    }, [token, refreshCount]);


    const filteredEvents = useMemo(() => {

        return filterCalendarEvents(
            calendar?.events ?? [],
            filters,
        );

    }, [calendar, filters]);


    const calendarEvents = useMemo(() => {

        return convertCalendarEvents(filteredEvents);

    }, [filteredEvents]);


    const selectedDateEvents = filteredEvents.filter(
        (event) => event.date === selectedDate
    );


    function handleEventClick(info: EventClickArg) {

        const event = filteredEvents.find(
            (item) => item.id === info.event.id
        );

        if (event) {

            setSelectedEvent(event);

            setSelectedDate(null);

        }

    }


    function handleFilterChange(newFilters: CalendarFilters) {

        setFilters(newFilters);

        setSelectedEvent(null);

        setSelectedDate(null);

    }


    function refreshCalendar() {

        setSelectedEvent(null);

        setSelectedDate(null);

        setFilters(defaultFilters);

        setRefreshCount((count) => count + 1);

    }


    return (

        <div className="min-h-screen bg-slate-50">

            <Navbar />


            <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">

                <div className="flex flex-wrap items-center justify-between gap-4">

                    <div>

                        <h1 className="text-3xl font-bold text-slate-800">

                            Project Calendar

                        </h1>

                        <p className="mt-2 text-sm text-slate-500">

                            Track project deadlines and upcoming tasks.

                        </p>

                    </div>


                    <button
                        type="button"
                        disabled={isLoading}
                        onClick={refreshCalendar}
                        className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                    >

                        {isLoading ? "Loading..." : "Refresh Calendar"}

                    </button>

                </div>


                {isLoading && (

                    <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-slate-500">

                        Loading calendar...

                    </div>

                )}


                {error && (

                    <div
                        role="alert"
                        className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
                    >

                        {error}

                    </div>

                )}


                {!isLoading && !error && calendar && (

                    <>

                        <CalendarFilterBar
                            filters={filters}
                            projects={calendar.projects}
                            assignees={calendar.assignees}
                            onChange={handleFilterChange}
                        />


                        <div className="flex flex-wrap gap-4 rounded-xl border border-slate-200 bg-white p-4">

                            {calendarLegend.map((item) => (

                                <div
                                    key={item.label}
                                    className="flex items-center gap-2 text-xs text-slate-600"
                                >

                                    <span
                                        className="h-3 w-3 rounded-full"
                                        style={{
                                            backgroundColor: item.color,
                                        }}
                                    />

                                    {item.label}

                                </div>

                            ))}

                        </div>


                        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

                            <div className="mb-4 text-sm text-slate-500">

                                {filteredEvents.length} matching deadlines

                            </div>


                            <div className="min-w-[650px]">

                                <FullCalendar
                                    plugins={[
                                        dayGridPlugin,
                                        interactionPlugin,
                                    ]}
                                    initialView="dayGridMonth"
                                    firstDay={1}
                                    headerToolbar={{
                                        left: "prev,next today",
                                        center: "title",
                                        right: "",
                                    }}
                                    events={calendarEvents}
                                    eventClick={handleEventClick}
                                    dateClick={(info) => {

                                        setSelectedDate(info.dateStr);

                                        setSelectedEvent(null);

                                    }}
                                    editable={false}
                                    selectable={false}
                                    dayMaxEvents={3}
                                    displayEventTime={false}
                                    height="auto"
                                    fixedWeekCount={false}
                                />

                            </div>

                        </div>


                        {selectedDate && (

                            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

                                <div className="mb-4 flex items-center justify-between">

                                    <h3 className="font-semibold text-slate-800">

                                        Deadlines for {

                                            new Date(
                                                `${selectedDate}T00:00:00`
                                            ).toLocaleDateString("en-GB")

                                        }

                                    </h3>

                                    <button
                                        type="button"
                                        onClick={() => setSelectedDate(null)}
                                        className="text-sm text-slate-500 hover:text-slate-800"
                                    >

                                        Close

                                    </button>

                                </div>


                                {selectedDateEvents.length === 0 && (

                                    <p className="text-sm text-slate-500">

                                        No matching deadlines on this date.

                                    </p>

                                )}


                                <div className="space-y-2">

                                    {selectedDateEvents.map((event) => (

                                        <button
                                            key={event.id}
                                            type="button"
                                            onClick={() => {

                                                setSelectedEvent(event);

                                                setSelectedDate(null);

                                            }}
                                            className="block w-full rounded-lg border border-slate-200 p-3 text-left hover:bg-slate-50"
                                        >

                                            <p className="font-medium text-slate-800">

                                                {event.title}

                                            </p>

                                            <p className="mt-1 text-xs text-slate-500">

                                                {event.project_name}

                                            </p>

                                        </button>

                                    ))}

                                </div>

                            </section>

                        )}


                        {selectedEvent && (

                            <CalendarEventDetails
                                event={selectedEvent}
                                onClose={() => setSelectedEvent(null)}
                            />

                        )}

                    </>

                )}

            </main>

        </div>

    );

}