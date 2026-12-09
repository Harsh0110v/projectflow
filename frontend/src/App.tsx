import {
    BrowserRouter,
    Navigate,
    Route,
    Routes,
    useParams,
} from "react-router-dom";

import AuthProvider from "./context/AuthProvider";

import ProtectedRoute from "./components/ProtectedRoute";
import GuestRoute from "./components/GuestRoute";

import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import DashboardPage from "./pages/DashboardPage";
import ProfilePage from "./pages/ProfilePage";
import WorkspacesPage from "./pages/WorkspacesPage";
import WorkspaceDetailsPage from "./pages/WorkspaceDetailsPage";
import ProjectDetailsPage from "./pages/ProjectDetailsPage";
import CalendarPage from "./pages/CalendarPage";


function WorkspaceDetailsRoute() {

    const { workspaceId } = useParams();

    return (

        <WorkspaceDetailsPage key={workspaceId} />

    );

}


function ProjectDetailsRoute() {

    const { workspaceId, projectId } = useParams();

    return (

        <ProjectDetailsPage
            key={`${workspaceId}-${projectId}`}
        />

    );

}


export default function App() {

    return (

        <BrowserRouter>

            <AuthProvider>

                <Routes>

                    <Route
                        path="/login"
                        element={

                            <GuestRoute>

                                <LoginPage />

                            </GuestRoute>

                        }
                    />


                    <Route
                        path="/register"
                        element={

                            <GuestRoute>

                                <RegisterPage />

                            </GuestRoute>

                        }
                    />


                    <Route
                        path="/dashboard"
                        element={

                            <ProtectedRoute>

                                <DashboardPage />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/profile"
                        element={

                            <ProtectedRoute>

                                <ProfilePage />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/workspaces"
                        element={

                            <ProtectedRoute>

                                <WorkspacesPage />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/workspaces/:workspaceId"
                        element={

                            <ProtectedRoute>

                                <WorkspaceDetailsRoute />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/workspaces/:workspaceId/projects/:projectId"
                        element={

                            <ProtectedRoute>

                                <ProjectDetailsRoute />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/calendar"
                        element={

                            <ProtectedRoute>

                                <CalendarPage />

                            </ProtectedRoute>

                        }
                    />


                    <Route
                        path="/"
                        element={

                            <Navigate
                                to="/dashboard"
                                replace
                            />

                        }
                    />


                    <Route
                        path="*"
                        element={

                            <Navigate
                                to="/dashboard"
                                replace
                            />

                        }
                    />

                </Routes>

            </AuthProvider>

        </BrowserRouter>

    );

}