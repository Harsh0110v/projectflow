import { apiRequest } from "./api";

import type {
    CalendarResponse,
} from "../types/calendar";


export async function getCalendar(
    token: string,
): Promise<CalendarResponse> {

    return apiRequest<CalendarResponse>(

        "/calendar",

        {
            method: "GET",

            headers: {
                Authorization: `Bearer ${token}`,
            },
        },

    );

}