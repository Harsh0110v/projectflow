import { Link, NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../context/useAuth";

function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">

        <Link
          to="/dashboard"
          className="text-2xl font-bold text-indigo-600"
        >
          ProjectFlow
        </Link>

        <nav className="flex items-center gap-6">

          <NavLink
            to="/dashboard"
            className={({ isActive }) =>
              isActive
                ? "font-semibold text-indigo-600"
                : "text-slate-600 hover:text-indigo-600"
            }
          >
            Dashboard
          </NavLink>

          <NavLink
            to="/profile"
            className={({ isActive }) =>
              isActive
                ? "font-semibold text-indigo-600"
                : "text-slate-600 hover:text-indigo-600"
            }
          >
            Profile
          </NavLink>

        </nav>

        <div className="flex items-center gap-4">

          <span className="text-sm font-medium text-slate-700">
            {user?.full_name}
          </span>

          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            Logout
          </button>

        </div>

      </div>
    </header>
  );
}

export default Navbar;