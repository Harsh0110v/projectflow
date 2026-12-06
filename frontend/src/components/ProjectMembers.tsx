import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { useAuth } from "../context/useAuth";

import {
  getProjectMembers,
  addProjectMember,
  updateProjectMember,
  removeProjectMember,
} from "../services/projectService";

import type {
  ProjectMember,
  ProjectRole,
  AssignedProjectRole,
} from "../types/project";


interface ProjectMembersProps {
  workspaceId: number;
  projectId: number;
  currentRole: ProjectRole;
}


export default function ProjectMembers({
  workspaceId,
  projectId,
  currentRole,
}: ProjectMembersProps) {

  const { token } = useAuth();

  const [members, setMembers] = useState<ProjectMember[]>([]);
  const [email, setEmail] = useState("");
  const [role, setRole] =
    useState<AssignedProjectRole>("member");

  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);

  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [success, setSuccess] = useState("");

  const isAdmin =
    currentRole === "owner" ||
    currentRole === "admin";

  const canManage =
    isAdmin || currentRole === "manager";


  useEffect(() => {

    if (!token) return;

    let cancelled = false;

    getProjectMembers(
      workspaceId,
      projectId,
      token,
    )
      .then((data) => {

        if (!cancelled) {
          setMembers(data);
        }

      })
      .catch((err) => {

        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load project members.",
          );
        }

      })
      .finally(() => {

        if (!cancelled) {
          setIsLoading(false);
        }

      });

    return () => {
      cancelled = true;
    };

  }, [workspaceId, projectId, token]);


  async function handleAddMember(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (!token || isBusy || !canManage) return;

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {

      const member = await addProjectMember(
        workspaceId,
        projectId,
        {
          email: email.trim(),
          role: isAdmin ? role : "member",
        },
        token,
      );

      setMembers((previous) => [
        ...previous,
        member,
      ]);

      setEmail("");
      setRole("member");

      setSuccess("Project member added successfully.");

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to add project member.",
      );

    } finally {

      setIsBusy(false);

    }
  }


  async function handleRoleChange(
    member: ProjectMember,
    newRole: AssignedProjectRole,
  ) {

    if (
      !token ||
      isBusy ||
      !isAdmin ||
      member.role === newRole
    ) return;

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {

      const updatedMember = await updateProjectMember(
        workspaceId,
        projectId,
        member.user_id,
        { role: newRole },
        token,
      );

      setMembers((previous) =>
        previous.map((item) =>
          item.user_id === member.user_id
            ? updatedMember
            : item,
        ),
      );

      setSuccess("Project member role updated.");

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to update member role.",
      );

    } finally {

      setIsBusy(false);

    }
  }


  function canRemoveMember(member: ProjectMember) {

    return (
      isAdmin ||
      (
        currentRole === "manager" &&
        member.role === "member"
      )
    );
  }


  async function handleRemoveMember(
    member: ProjectMember,
  ) {

    if (
      !token ||
      isBusy ||
      !canRemoveMember(member)
    ) return;

    const confirmed = window.confirm(
      `Remove ${member.full_name} from this project?`,
    );

    if (!confirmed) return;

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {

      await removeProjectMember(
        workspaceId,
        projectId,
        member.user_id,
        token,
      );

      setMembers((previous) =>
        previous.filter(
          (item) => item.user_id !== member.user_id,
        ),
      );

      setSuccess("Project member removed.");

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to remove project member.",
      );

    } finally {

      setIsBusy(false);

    }
  }


  return (

    <section className="rounded-xl border border-slate-200 bg-white p-6">

      <div className="flex items-center justify-between">

        <h2 className="text-xl font-semibold text-slate-900">
          Project Members
        </h2>

        <span className="rounded-full bg-slate-100 px-3 py-1 text-sm text-slate-600">
          {members.length}
        </span>

      </div>

      <p className="mt-2 text-sm text-slate-500">
        Manage assigned project members and their roles.
      </p>

      <p className="mt-2 text-xs text-slate-500">
        Workspace owners and administrators have automatic
        project access.
      </p>

      {isLoading && (
        <p className="mt-4 text-slate-500">
          Loading project members...
        </p>
      )}

      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {actionError && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {actionError}
        </p>
      )}

      {success && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {success}
        </p>
      )}

      {canManage && !isLoading && !error && (

        <form
          onSubmit={handleAddMember}
          className="mt-5 space-y-3 rounded-lg bg-slate-50 p-4"
        >

          <h3 className="font-medium text-slate-800">
            Assign a member
          </h3>

          <label
            htmlFor="project-member-email"
            className="block text-sm text-slate-700"
          >
            Workspace member email
          </label>

          <input
            id="project-member-email"
            type="email"
            value={email}
            onChange={(event) =>
              setEmail(event.target.value)
            }
            placeholder="member@example.com"
            required
            maxLength={255}
            disabled={isBusy}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
          />

          {isAdmin && (

            <>

              <label
                htmlFor="project-member-role"
                className="block text-sm text-slate-700"
              >
                Project role
              </label>

              <select
                id="project-member-role"
                value={role}
                onChange={(event) =>
                  setRole(
                    event.target.value as AssignedProjectRole,
                  )
                }
                disabled={isBusy}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              >

                <option value="member">
                  Member
                </option>

                <option value="manager">
                  Project Manager
                </option>

              </select>

            </>

          )}

          <button
            type="submit"
            disabled={isBusy}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {isBusy ? "Please wait..." : "Add Member"}
          </button>

        </form>

      )}

      {!isLoading && !error && members.length === 0 && (

        <p className="mt-5 rounded-lg border border-dashed border-slate-300 p-4 text-center text-sm text-slate-500">
          No assigned project members yet.
        </p>

      )}

      <div className="mt-5 space-y-3">

        {members.map((member) => (

          <div
            key={member.id}
            className="rounded-lg border border-slate-200 p-4"
          >

            <div className="flex flex-wrap items-start justify-between gap-2">

              <div className="min-w-0">

                <p className="font-medium text-slate-900">
                  {member.full_name}
                </p>

                <p className="break-all text-sm text-slate-500">
                  {member.email}
                </p>

              </div>

              <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium capitalize text-indigo-700">
                {member.role}
              </span>

            </div>

            {canManage && (

              <div className="mt-3 flex flex-wrap items-center gap-2">

                {isAdmin && (

                  <select
                    aria-label={`Role for ${member.full_name}`}
                    value={member.role}
                    onChange={(event) =>
                      handleRoleChange(
                        member,
                        event.target.value as AssignedProjectRole,
                      )
                    }
                    disabled={isBusy}
                    className="rounded-md border border-slate-300 px-2 py-1 text-sm"
                  >

                    <option value="member">
                      Member
                    </option>

                    <option value="manager">
                      Project Manager
                    </option>

                  </select>

                )}

                {canRemoveMember(member) && (

                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() =>
                      handleRemoveMember(member)
                    }
                    className="rounded-md px-3 py-1 text-sm text-red-600 hover:bg-red-50 disabled:opacity-50"
                  >
                    Remove
                  </button>

                )}

              </div>

            )}

          </div>

        ))}

      </div>

    </section>

  );
}