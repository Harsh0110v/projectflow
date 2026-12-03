import Navbar from "../components/Navbar";
import { useAuth } from "../context/useAuth";

function DashboardPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-100">

      <Navbar />

      <main className="mx-auto max-w-7xl px-6 py-8">

        <h1 className="text-3xl font-bold text-slate-900">
          Dashboard
        </h1>

        <p className="mt-2 text-slate-600">
          Welcome back, {user?.full_name}!
        </p>

        <div className="mt-8 rounded-xl border border-slate-200 bg-white p-6">

          <h2 className="text-lg font-semibold text-slate-900">
            Getting started
          </h2>

          <p className="mt-2 text-sm text-slate-600">
            Your workspaces, projects and tasks will appear here.
          </p>

        </div>

      </main>

    </div>
  );
}

export default DashboardPage;