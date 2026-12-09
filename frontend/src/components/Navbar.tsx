import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../context/useAuth";


const navigationLinks = [

    {
        label: "Dashboard",
        path: "/dashboard",
    },

    {
        label: "Workspaces",
        path: "/workspaces",
    },

    {
        label: "Calendar",
        path: "/calendar",
    },

    {
        label: "Profile",
        path: "/profile",
    },

];


export default function Navbar() {

    const { user, logout } = useAuth();

    const navigate = useNavigate();


    function handleLogout() {

        logout();

        navigate("/login", {
            replace: true,
        });

    }


    return (

        <header className="border-b border-slate-200 bg-white shadow-sm">

            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">

                <div className="flex flex-wrap items-center gap-6">

                    <NavLink
                        to="/dashboard"
                        className="text-xl font-bold text-blue-600"
                    >

                        ProjectFlow

                    </NavLink>


                    <nav className="flex flex-wrap items-center gap-2">

                        {navigationLinks.map((link) => (

                            <NavLink
                                key={link.path}
                                to={link.path}
                                className={({ isActive }) =>
                                    `rounded-lg px-3 py-2 text-sm font-medium ${
                                        isActive
                                            ? "bg-blue-50 text-blue-700"
                                            : "text-slate-600 hover:bg-slate-100"
                                    }`
                                }
                            >

                                {link.label}

                            </NavLink>

                        ))}

                    </nav>

                </div>


                <div className="flex items-center gap-4">

                    <span className="text-sm font-medium text-slate-600">

                        {user?.full_name}

                    </span>


                    <button
                        type="button"
                        onClick={handleLogout}
                        className="rounded-lg bg-red-50 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-100"
                    >

                        Logout

                    </button>

                </div>

            </div>

        </header>

    );

}