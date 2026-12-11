import { useEffect, useState } from "react";

import Navbar from "../components/Navbar";

import DashboardSummaryCards from "../components/DashboardSummaryCards";
import DashboardCharts from "../components/DashboardCharts";
import DashboardProjectProgress from "../components/DashboardProjectProgress";
import DashboardMyTasks from "../components/DashboardMyTasks";
import DashboardRecentActivity from "../components/DashboardRecentActivity";

import { useAuth } from "../context/useAuth";

import { getDashboard } from "../services/dashboardService";

import type { DashboardResponse } from "../types/dashboard";


export default function DashboardPage() {

  const { user, token } = useAuth();

  const [dashboard, setDashboard] =
    useState<DashboardResponse | null>(null);

  const [isLoading, setIsLoading] = useState(true);

  const [error, setError] = useState("");

  const [refreshCount, setRefreshCount] = useState(0);


  useEffect(() => {

    if (!token) {
      return;
    }

    let cancelled = false;

    async function loadDashboard() {

      setIsLoading(true);
      setError("");

      try {

        const response = await getDashboard(token!);

        if (!cancelled) {
          setDashboard(response);
        }

      } catch (error) {

        if (!cancelled) {

          setError(
            error instanceof Error
              ? error.message
              : "Unable to load dashboard.",
          );
        }

      } finally {

        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadDashboard();

    return () => {
      cancelled = true;
    };

  }, [token, refreshCount]);


  return (

    <div className="min-h-screen bg-slate-50">

      <Navbar />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">

        <div className="mb-8 flex flex-wrap items-center justify-between gap-4">

          <div>

            <h1 className="text-3xl font-bold text-slate-900">
              Dashboard
            </h1>

            <p className="mt-2 text-slate-600">
              Welcome back, {user?.full_name}.
            </p>

          </div>

          <button
            type="button"
            onClick={() =>
              setRefreshCount((previous) => previous + 1)
            }
            disabled={isLoading}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {isLoading
              ? "Refreshing..."
              : "Refresh Dashboard"}
          </button>

        </div>


        {isLoading && (

          <div className="rounded-xl bg-white p-8 text-center text-slate-500">
            Loading dashboard...
          </div>

        )}


        {!isLoading && error && (

          <div className="rounded-xl bg-red-50 p-5 text-red-700">
            {error}
          </div>

        )}


        {!isLoading && !error && dashboard && (

          <div className="space-y-6">

            <DashboardSummaryCards
              summary={dashboard.summary}
            />

            <DashboardCharts
              taskStatus={dashboard.task_status}
              taskPriorities={dashboard.task_priorities}
            />

            <DashboardProjectProgress
              projects={dashboard.projects}
            />

            <DashboardMyTasks
              tasks={dashboard.my_tasks}
            />

          </div>

        )}


        {token && (

          <div className="mt-6">

            <DashboardRecentActivity
              token={token}
              refreshCount={refreshCount}
            />

          </div>

        )}

      </main>

    </div>
  );
}
