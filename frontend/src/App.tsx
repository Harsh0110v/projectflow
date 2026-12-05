import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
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


function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>

          <Route
            path="/"
            element={<Navigate to="/dashboard" replace />}
          />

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
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />

          <Route
            path="*"
            element={<Navigate to="/dashboard" replace />}
          />

        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}


export default App;