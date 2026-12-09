import { useEffect, useState } from "react";

import Navbar from "../components/Navbar";

import DashboardSummaryCards from "../components/DashboardSummaryCards";
import DashboardCharts from "../components/DashboardCharts";
import DashboardProjectProgress from "../components/DashboardProjectProgress";
import DashboardMyTasks from "../components/DashboardMyTasks";

import { useAuth } from "../context/useAuth";

import { getDashboard } from "../services/dashboardService";

import type {
    DashboardResponse,
} from "../types/dashboard";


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

        const authToken = token;

        let cancelled = false;


        async function loadDashboard() {

            setIsLoading(true);

            setError("");

            try {

                const response = await getDashboard(
                    authToken
                );

                if (!cancelled) {

                    setDashboard(response);

                }

            } catch (error) {

                if (!cancelled) {

                    setDashboard(null);

                    setError(
                        error instanceof Error
                            ? error.message
                            : "Unable to load dashboard."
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


            <main className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">

                <div className="flex flex-wrap items-center justify-between gap-4">

                    <div>

                        <h1 className="text-3xl font-bold text-slate-800">

                            Welcome back, {user?.full_name}

                        </h1>

                        <p className="mt-2 text-sm text-slate-500">

                            Overview of your workspaces, projects and tasks.

                        </p>

                    </div>


                    <button
                        type="button"
                        disabled={isLoading}
                        onClick={() =>
                            setRefreshCount((count) => count + 1)
                        }
                        className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                    >

                        {isLoading ? "Loading..." : "Refresh Dashboard"}

                    </button>

                </div>


                {isLoading && (

                    <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-slate-500">

                        Loading dashboard...

                    </div>

                )}


                {error && (

                    <div
                        role="alert"
                        className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
                    >

                        {error}

                    </div>

                )}


                {!isLoading && !error && dashboard && (

                    <>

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

                    </>

                )}

            </main>

        </div>

    );

} 