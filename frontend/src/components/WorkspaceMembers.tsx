import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useAuth } from "../context/useAuth";

import {
  getWorkspaceMembers,
  addWorkspaceMember,
  updateWorkspaceMember,
  removeWorkspaceMember,
} from "../services/workspaceService";

import type {
  WorkspaceMember,
  WorkspaceRole,
} from "../types/workspace";

interface WorkspaceMembersProps {
  workspaceId: number;
  currentRole: WorkspaceRole;
}

function WorkspaceMembers({
  workspaceId,
  currentRole,
}: WorkspaceMembersProps) {
  const { token } = useAuth();

  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"admin" | "member">("member");

  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [success, setSuccess] = useState("");

  const isOwner = currentRole === "owner";
  const canManage = isOwner || currentRole === "admin";

  useEffect(() => {
    if (!token) return;

    let cancelled = false;

    getWorkspaceMembers(workspaceId, token)
      .then((data) => {
        if (!cancelled) {
          setMembers(data);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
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
  }, [workspaceId, token]);

  async function handleAddMember(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (!token || !canManage || isBusy) return;

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {
      const newMember = await addWorkspaceMember(
        workspaceId,
        {
          email: email.trim(),
          role: isOwner ? role : "member",
        },
        token
      );

      setMembers((previous) => [...previous, newMember]);
      setEmail("");
      setRole("member");
      setSuccess("Member added successfully.");
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to add member."
      );
    } finally {
      setIsBusy(false);
    }
  }

  async function handleRoleChange(
    member: WorkspaceMember,
    newRole: "admin" | "member"
  ) {
    if (
      !token ||
      !isOwner ||
      member.role === "owner" ||
      isBusy ||
      member.role === newRole
    ) {
      return;
    }

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {
      const updatedMember = await updateWorkspaceMember(
        workspaceId,
        member.user_id,
        { role: newRole },
        token
      );

      setMembers((previous) =>
        previous.map((item) =>
          item.user_id === updatedMember.user_id
            ? updatedMember
            : item
        )
      );

      setSuccess("Member role updated successfully.");
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to update member role."
      );
    } finally {
      setIsBusy(false);
    }
  }

  function canRemoveMember(member: WorkspaceMember) {
    if (member.role === "owner") return false;

    return isOwner ||
      (currentRole === "admin" && member.role === "member");
  }

  async function handleRemoveMember(member: WorkspaceMember) {
    if (!token || !canRemoveMember(member) || isBusy) {
      return;
    }

    const confirmed = window.confirm(
      `Remove ${member.full_name} from this workspace?`
    );

    if (!confirmed) return;

    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {
      await removeWorkspaceMember(
        workspaceId,
        member.user_id,
        token
      );

      setMembers((previous) =>
        previous.filter(
          (item) => item.user_id !== member.user_id
        )
      );

      setSuccess("Member removed successfully.");
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to remove member."
      );
    } finally {
      setIsBusy(false);
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-slate-900">
          Members
        </h2>

        <span className="rounded-full bg-slate-100 px-3 py-1 text-sm text-slate-600">
          {members.length}
        </span>
      </div>

      <p className="mt-2 text-sm text-slate-600">
        View and manage workspace members.
      </p>

      {isLoading && (
        <p className="mt-4 text-slate-600">
          Loading members...
        </p>
      )}

      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">
          {error}
        </p>
      )}

      {actionError && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">
          {actionError}
        </p>
      )}

      {success && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-green-700">
          {success}
        </p>
      )}

      {canManage && !isLoading && !error && (
        <form
          onSubmit={handleAddMember}
          className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4"
        >
          <h3 className="font-semibold text-slate-900">
            Add a member
          </h3>

          <label
            htmlFor="memberEmail"
            className="mt-3 block text-sm font-medium text-slate-700"
          >
            Email address
          </label>

          <input
            id="memberEmail"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            maxLength={255}
            disabled={isBusy}
            placeholder="Enter registered user email"
            className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
          />

          {isOwner && (
            <>
              <label
                htmlFor="memberRole"
                className="mt-3 block text-sm font-medium text-slate-700"
              >
                Role
              </label>

              <select
                id="memberRole"
                value={role}
                onChange={(event) =>
                  setRole(event.target.value as "admin" | "member")
                }
                disabled={isBusy}
                className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              >
                <option value="member">Member</option>
                <option value="admin">Administrator</option>
              </select>
            </>
          )}

          <button
            type="submit"
            disabled={isBusy}
            className="mt-4 rounded-lg bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Add Member
          </button>
        </form>
      )}

      {!isLoading && !error && (
        <div className="mt-5 space-y-3">
          {members.map((member) => (
            <div
              key={member.id}
              className="rounded-lg border border-slate-200 p-4"
            >
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-indigo-100 font-bold text-indigo-600">
                  {member.full_name.charAt(0).toUpperCase()}
                </div>

                <div className="min-w-0 flex-1">
                  <p className="break-words font-semibold text-slate-900">
                    {member.full_name}
                  </p>

                  <p className="break-all text-sm text-slate-500">
                    {member.email}
                  </p>

                  <span className="mt-2 inline-block rounded-full bg-slate-100 px-3 py-1 text-xs font-medium capitalize text-slate-700">
                    {member.role}
                  </span>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-3">
                {isOwner && member.role !== "owner" && (
                  <select
                    aria-label={`Role for ${member.full_name}`}
                    value={member.role}
                    onChange={(event) =>
                      handleRoleChange(
                        member,
                        event.target.value as "admin" | "member"
                      )
                    }
                    disabled={isBusy}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="member">Member</option>
                    <option value="admin">Administrator</option>
                  </select>
                )}

                {canRemoveMember(member) && (
                  <button
                    onClick={() => handleRemoveMember(member)}
                    disabled={isBusy}
                    className="rounded-lg border border-red-200 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                  >
                    Remove
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default WorkspaceMembers;