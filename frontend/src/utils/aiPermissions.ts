import type { ProjectRole } from "../types/project";

export function canReviewAIProposal(role: ProjectRole): boolean {
  return (
    role === "owner" ||
    role === "admin" ||
    role === "manager"
  );
}