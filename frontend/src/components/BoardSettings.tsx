import { useState } from "react";
import type { Board, MemberRole } from "../api/types";
import { useStore } from "../store/useStore";

interface Props {
  board: Board;
  onClose: () => void;
}

const ROLE_LABELS: Record<MemberRole, string> = {
  owner: "Owner",
  member: "Member",
  viewer: "Viewer",
};

export function BoardSettings({ board, onClose }: Props) {
  const { user, boardMembers, updateBoard, inviteMember, updateMemberRole, removeMember } = useStore();

  const [boardName, setBoardName] = useState(board.name);
  const [savingName, setSavingName] = useState(false);
  const [nameError, setNameError] = useState<string | null>(null);

  const [email, setEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<MemberRole>("member");
  const [inviting, setInviting] = useState(false);
  const [inviteError, setInviteError] = useState<string | null>(null);

  const currentMember = boardMembers.find((m) => m.user_id === user?.id);
  const isOwner = currentMember?.role === "owner";

  const handleSaveName = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!boardName.trim() || boardName.trim() === board.name) return;
    setSavingName(true);
    setNameError(null);
    try {
      await updateBoard(board.id, { name: boardName.trim() });
    } catch (err: any) {
      setNameError(err.message ?? "Failed to update name.");
    } finally {
      setSavingName(false);
    }
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim()) return;
    setInviting(true);
    setInviteError(null);
    try {
      await inviteMember(board.id, email.trim(), inviteRole);
      setEmail("");
    } catch (err: any) {
      setInviteError(err.message ?? "Failed to invite user.");
    } finally {
      setInviting(false);
    }
  };

  const handleRoleChange = async (userId: string, role: MemberRole) => {
    try {
      await updateMemberRole(board.id, userId, role);
    } catch {
      // role select reverts on next render
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal settings-modal" onClick={(e) => e.stopPropagation()}>
        <h2>Board Settings</h2>

        {isOwner && (
          <section className="settings-section">
            <h3>Board name</h3>
            <form onSubmit={handleSaveName} className="settings-name-form">
              <input
                type="text"
                value={boardName}
                onChange={(e) => setBoardName(e.target.value)}
                required
              />
              {board.project_code && (
                <span className="project-code-tag" title="Project code cannot be changed">
                  {board.project_code}
                </span>
              )}
              <button
                type="submit"
                className="btn-primary"
                disabled={savingName || !boardName.trim() || boardName.trim() === board.name}
              >
                {savingName ? "…" : "Save"}
              </button>
            </form>
            {nameError && <p className="error-msg">{nameError}</p>}
          </section>
        )}

        <section className="settings-section">
          <h3>Members</h3>
          <div className="member-list">
            {boardMembers.map((m) => (
              <div key={m.user_id} className="member-row">
                <span className="member-avatar">{m.email[0].toUpperCase()}</span>
                <span className="member-email">{m.email}</span>

                {m.is_creator ? (
                  <span className="member-badge-owner">Creator</span>
                ) : isOwner ? (
                  <>
                    <select
                      className="member-role-select"
                      value={m.role}
                      onChange={(e) => handleRoleChange(m.user_id, e.target.value as MemberRole)}
                    >
                      <option value="owner">Owner</option>
                      <option value="member">Member</option>
                      <option value="viewer">Viewer</option>
                    </select>
                    <button
                      className="member-remove"
                      title="Remove member"
                      onClick={() => removeMember(board.id, m.user_id)}
                    >
                      ×
                    </button>
                  </>
                ) : (
                  <span className="member-badge-role">{ROLE_LABELS[m.role]}</span>
                )}
              </div>
            ))}
          </div>
        </section>

        {isOwner && (
          <section className="settings-section">
            <h3>Invite member</h3>
            {inviteError && <p className="error-msg">{inviteError}</p>}
            <form onSubmit={handleInvite} className="invite-form">
              <input
                type="email"
                placeholder="colleague@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <select
                className="member-role-select"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value as MemberRole)}
              >
                <option value="member">Member</option>
                <option value="owner">Owner</option>
                <option value="viewer">Viewer</option>
              </select>
              <button type="submit" disabled={inviting} className="btn-primary">
                {inviting ? "…" : "Invite"}
              </button>
            </form>
          </section>
        )}

        <div className="modal-actions">
          <button onClick={onClose} className="btn-ghost">Close</button>
        </div>
      </div>
    </div>
  );
}
