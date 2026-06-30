import { useState } from "react";
import type { Board } from "../api/types";
import { useStore } from "../store/useStore";

interface Props {
  onSelectBoard: (board: Board) => void;
}

export function BoardsPage({ onSelectBoard }: Props) {
  const { user, boards, createBoard, deleteBoard, logout } = useStore();
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [projectCode, setProjectCode] = useState("");
  const [saving, setSaving] = useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      const board = await createBoard(
        name.trim(),
        description.trim() || undefined,
        projectCode.trim() || undefined,
      );
      setName("");
      setDescription("");
      setProjectCode("");
      setCreating(false);
      onSelectBoard(board);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>My Boards</h1>
        <div className="header-right">
          <span className="user-email">{user?.email}</span>
          <button onClick={logout} className="btn-ghost">Sign out</button>
        </div>
      </header>

      <div className="boards-page">
        {boards.map((board, idx) => (
          <div
            key={board.id}
            className="board-card"
            style={{ animationDelay: `${idx * 0.08}s` }}
            onClick={() => onSelectBoard(board)}
          >
            <div className="board-card-body">
              {board.project_code && (
                <span className="board-card-number">{board.project_code}</span>
              )}
              <h3 className="board-card-name">{board.name}</h3>
              {board.description && (
                <p className="board-card-desc">{board.description}</p>
              )}
            </div>
            <button
              className="board-card-delete"
              title="Delete board"
              onClick={(e) => {
                e.stopPropagation();
                if (confirm(`Delete board "${board.name}" and all its data?`)) {
                  deleteBoard(board.id);
                }
              }}
            >
              ×
            </button>
          </div>
        ))}

        {creating ? (
          <form onSubmit={handleCreate} className="board-create-form">
            <input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Board name"
              required
            />
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Short description (optional)"
            />
            <input
              value={projectCode}
              onChange={(e) => setProjectCode(e.target.value)}
              placeholder="Project code (optional, e.g. PROJ-01)"
              maxLength={50}
            />
            <div className="add-list-actions">
              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? "Creating…" : "Create Board"}
              </button>
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setCreating(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        ) : (
          <button className="board-add-btn" onClick={() => setCreating(true)}>
            + New Board
          </button>
        )}
      </div>
    </div>
  );
}
