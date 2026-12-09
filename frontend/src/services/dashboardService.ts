import { apiRequest } from "./api";

import type {
    DashboardResponse,
} from "../types/dashboard";


export async function getDashboard(
    token: string,
): Promise<DashboardResponse> {

    return apiRequest<DashboardResponse>(

        "/dashboard",

        {
            method: "GET",

            headers: {
                Authorization: `Bearer ${token}`,
            },
        },

    );

}