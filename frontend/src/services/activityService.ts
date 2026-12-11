import { apiRequest } from "./api";

import type {
  RecentActivityResponse,
} from "../types/activity";


export function getRecentActivity(
  token: string,
  limit: number = 20,
): Promise<RecentActivityResponse> {

  return apiRequest<RecentActivityResponse>(
    `/activity?limit=${limit}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  );
}