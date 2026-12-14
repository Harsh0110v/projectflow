import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

const links = [
  { label: "Dashboard", path: "/dashboard" },
  { label: "Workspaces", path: "/workspaces" },
  { label: "Calendar", path: "/calendar" },
  { label: "Profile", path: "/profile" },
];

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="border-b border-slate-200 bg-white shadow-sm">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
        <NavLink to="/dashboard" className="text-xl font-bold text-indigo-600">
          ProjectFlow
        </NavLink>

        <nav className="order-last flex w-full flex-wrap gap-1 md:order-none md:w-auto">
          {links.map((link) => (
            <NavLink
              key={link.path}
              to={link.path}
              className={({ isActive }) =>
                `rounded-lg px-3 py-2 text-sm font-medium ${
                  isActive
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100"
                }`
              }
            >
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <span className="hidden max-w-40 truncate text-sm text-slate-600 lg:block">
            {user?.full_name}
          </span>

          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg bg-red-50 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-100"
          >
            Logout
          </button>
        </div>
      </div>
    </header>
  );
}