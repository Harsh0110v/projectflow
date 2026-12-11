import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getRecentActivity } from "../services/activityService";

import type { Activity } from "../types/activity";


interface DashboardRecentActivityProps {
  token: string;
  refreshCount: number;
}


function formatActivityAction(action: string): string {

  const words = action.replace(/_/g, " ");

  return words.charAt(0).toUpperCase() + words.slice(1);
}


function getActivityStyle(action: string): string {

  if (
    action.endsWith("_created") ||
    action.endsWith("_added") ||
    action.endsWith("_completed")
  ) {
    return "bg-green-100 text-green-700";
  }

  if (
    action.endsWith("_deleted") ||
    action.endsWith("_removed") ||
    action.endsWith("_unassigned")
  ) {
    return "bg-red-100 text-red-700";
  }

  if (
    action.endsWith("_updated") ||
    action.endsWith("_renamed") ||
    action.endsWith("_role_changed")
  ) {
    return "bg-amber-100 text-amber-700";
  }

  return "bg-blue-100 text-blue-700";
}


function getActivitySymbol(action: string): string {

  if (action.endsWith("_completed")) {
    return "✓";
  }

  if (
    action.endsWith("_created") ||
    action.endsWith("_added")
  ) {
    return "+";
  }

  if (
    action.endsWith("_deleted") ||
    action.endsWith("_removed")
  ) {
    return "−";
  }

  if (
    action.endsWith("_moved") ||
    action.endsWith("_reordered")
  ) {
    return "→";
  }

  return "↻";
}


function formatActivityDate(value: string): string {

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unknown date";
  }

  return date.toLocaleString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}


export default function DashboardRecentActivity({
  token,
  refreshCount,
}: DashboardRecentActivityProps) {

  const [activities, setActivities] = useState<Activity[]>([]);

  const [isLoading, setIsLoading] = useState(true);

  const [error, setError] = useState("");

  const [showAll, setShowAll] = useState(false);


  useEffect(() => {

    let cancelled = false;

    async function loadActivity() {

      setIsLoading(true);
      setError("");

      try {

        const response = await getRecentActivity(
          token,
          20,
        );

        if (!cancelled) {
          setActivities(response.activities);
        }

      } catch (error) {

        if (!cancelled) {

          setActivities([]);

          setError(
            error instanceof Error
              ? error.message
              : "Unable to load recent activity.",
          );
        }

      } finally {

        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadActivity();

    return () => {
      cancelled = true;
    };

  }, [token, refreshCount]);


  const visibleActivities = showAll
    ? activities
    : activities.slice(0, 5);


  return (

    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

      <div className="mb-5 flex items-center justify-between">

        <div>

          <h2 className="text-xl font-semibold text-slate-900">
            Recent Activity
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Latest updates across your workspaces and projects.
          </p>

        </div>

        <span className="rounded-full bg-slate-100 px-3 py-1 text-sm text-slate-600">
          {activities.length} events
        </span>

      </div>


      {isLoading && (

        <p className="py-6 text-center text-sm text-slate-500">
          Loading recent activity...
        </p>

      )}


      {!isLoading && error && (

        <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>

      )}


      {!isLoading && !error && activities.length === 0 && (

        <div className="rounded-lg bg-slate-50 p-6 text-center">

          <p className="font-medium text-slate-700">
            No recent activity
          </p>

          <p className="mt-1 text-sm text-slate-500">
            Workspace, project and task updates will appear here.
          </p>

        </div>

      )}


      {!isLoading && !error && activities.length > 0 && (

        <div className="divide-y divide-slate-100">

          {visibleActivities.map((activity) => (

            <article
              key={activity.id}
              className="flex items-start gap-4 py-4"
            >

              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-lg font-semibold ${getActivityStyle(activity.action)}`}
              >
                {getActivitySymbol(activity.action)}
              </div>


              <div className="min-w-0 flex-1">

                <h3 className="font-medium text-slate-900">
                  {formatActivityAction(activity.action)}
                </h3>

                <p className="mt-1 break-words text-sm text-slate-700">
                  {activity.description}
                </p>

                <p className="mt-2 text-xs text-slate-500">
                  {activity.actor_name}
                  {" · "}
                  {formatActivityDate(activity.created_at)}
                </p>

                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">

                  <Link
                    to={`/workspaces/${activity.workspace_id}`}
                    className="rounded bg-slate-100 px-2 py-1 text-slate-600 hover:bg-slate-200"
                  >
                    {activity.workspace_name}
                  </Link>

                  {activity.project_id !== null && (

                    <Link
                      to={`/workspaces/${activity.workspace_id}/projects/${activity.project_id}`}
                      className="rounded bg-blue-50 px-2 py-1 text-blue-700 hover:bg-blue-100"
                    >
                      {activity.project_name ?? "Project"}
                    </Link>

                  )}

                </div>

              </div>

            </article>

          ))}

        </div>

      )}


      {!isLoading && !error && activities.length > 5 && (

        <button
          type="button"
          onClick={() => setShowAll(!showAll)}
          className="mt-4 w-full rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >

          {showAll
            ? "Show less"
            : `Show all ${activities.length} activities`}

        </button>

      )}

    </section>
  );
}