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

type MemberRole = "admin" | "member";

const inputClass =
  "mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2";

const labelClass =
  "mt-3 block text-sm font-medium text-slate-700";

const errorClass =
  "mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700";

function RoleOptions() {
  return (
    <>
      <option value="member">Member</option>
      <option value="admin">Administrator</option>
    </>
  );
}

export default function WorkspaceMembers({
  workspaceId,
  currentRole,
}: WorkspaceMembersProps) {
  const { token } = useAuth();

  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<MemberRole>("member");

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
        if (!cancelled) setMembers(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load workspace members.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [workspaceId, token]);

  async function runAction(
    action: () => Promise<void>,
    successMessage: string,
    errorMessage: string,
  ) {
    setActionError("");
    setSuccess("");
    setIsBusy(true);

    try {
      await action();
      setSuccess(successMessage);
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : errorMessage,
      );
    } finally {
      setIsBusy(false);
    }
  }

  async function handleAddMember(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!token || !canManage || isBusy) return;

    await runAction(
      async () => {
        const member = await addWorkspaceMember(
          workspaceId,
          {
            email: email.trim(),
            role: isOwner ? role : "member",
          },
          token,
        );

        setMembers((previous) => [...previous, member]);
        setEmail("");
        setRole("member");
      },
      "Member added successfully.",
      "Unable to add member.",
    );
  }

  async function handleRoleChange(
    member: WorkspaceMember,
    newRole: MemberRole,
  ) {
    if (
      !token || !isOwner || isBusy ||
      member.role === "owner" || member.role === newRole
    ) return;

    await runAction(
      async () => {
        const updatedMember = await updateWorkspaceMember(
          workspaceId,
          member.user_id,
          { role: newRole },
          token,
        );

        setMembers((previous) =>
          previous.map((item) =>
            item.user_id === updatedMember.user_id
              ? updatedMember
              : item,
          ),
        );
      },
      "Member role updated successfully.",
      "Unable to update member role.",
    );
  }

  function canRemoveMember(member: WorkspaceMember) {
    return member.role !== "owner" && (
      isOwner ||
      (currentRole === "admin" && member.role === "member")
    );
  }

  async function handleRemoveMember(member: WorkspaceMember) {
    if (!token || !canRemoveMember(member) || isBusy) return;

    if (!window.confirm(`Remove ${member.full_name} from this workspace?`)) {
      return;
    }

    await runAction(
      async () => {
        await removeWorkspaceMember(
          workspaceId,
          member.user_id,
          token,
        );

        setMembers((previous) =>
          previous.filter((item) => item.user_id !== member.user_id),
        );
      },
      "Member removed successfully.",
      "Unable to remove member.",
    );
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
        <p className="mt-4 text-slate-600">Loading members...</p>
      )}

      {error && <p className={errorClass}>{error}</p>}
      {actionError && <p className={errorClass}>{actionError}</p>}

      {success && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {success}
        </p>
      )}

      {canManage && !isLoading && !error && (
        <form
          onSubmit={handleAddMember}
          className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4"
        >
          <h3 className="font-semibold text-slate-900">Add a member</h3>

          <label htmlFor="memberEmail" className={labelClass}>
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
            className={inputClass}
          />

          {isOwner && (
            <>
              <label htmlFor="memberRole" className={labelClass}>
                Role
              </label>

              <select
                id="memberRole"
                value={role}
                onChange={(event) =>
                  setRole(event.target.value as MemberRole)
                }
                disabled={isBusy}
                className={inputClass}
              >
                <RoleOptions />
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
                      handleRoleChange(member, event.target.value as MemberRole)
                    }
                    disabled={isBusy}
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <RoleOptions />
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