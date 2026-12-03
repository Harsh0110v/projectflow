import Navbar from "../components/Navbar";
import { useAuth } from "../context/useAuth";

function ProfilePage() {
  const { user } = useAuth();

  if (!user) {
    return null;
  }

  const initials = user.full_name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((name) => name.charAt(0).toUpperCase())
    .join("");

  const joinedDate = new Date(
    user.created_at
  ).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric"
  });

  return (
    <div className="min-h-screen bg-slate-100">

      <Navbar />

      <main className="mx-auto max-w-4xl px-6 py-8">

        <h1 className="text-3xl font-bold text-slate-900">
          My Profile
        </h1>

        <p className="mt-2 text-slate-600">
          View your personal account information.
        </p>

        <div className="mt-8 rounded-xl border border-slate-200 bg-white p-6">

          <div className="flex items-center gap-5">

            <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-2xl font-bold text-indigo-600">
              {initials}
            </div>

            <div className="min-w-0">
              <h2 className="break-words text-xl font-semibold text-slate-900">
                {user.full_name}
              </h2>

              <p className="mt-1 break-all text-sm text-slate-600">
                {user.email}
              </p>
            </div>

          </div>

          <hr className="my-6 border-slate-200" />

          <h3 className="text-lg font-semibold text-slate-900">
            Account information
          </h3>

          <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-2">

            <div>
              <p className="text-sm text-slate-500">
                Full name
              </p>

              <p className="mt-1 font-medium text-slate-900">
                {user.full_name}
              </p>
            </div>

            <div>
              <p className="text-sm text-slate-500">
                Email address
              </p>

              <p className="mt-1 break-all font-medium text-slate-900">
                {user.email}
              </p>
            </div>

            <div>
              <p className="text-sm text-slate-500">
                Account status
              </p>

              <p className="mt-1 font-medium text-slate-900">
                {user.is_active ? "Active" : "Inactive"}
              </p>
            </div>

            <div>
              <p className="text-sm text-slate-500">
                Member since
              </p>

              <p className="mt-1 font-medium text-slate-900">
                {joinedDate}
              </p>
            </div>

          </div>

        </div>

      </main>

    </div>
  );
}

export default ProfilePage;