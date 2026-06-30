import { useEffect, useState } from "react";
import type { Task } from "../api/types";
import { useStore } from "../store/useStore";

interface Props {
  task: Task | null;
  listId: string | null;
  onClose: () => void;
}

export function TaskModal({ task, listId, onClose }: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [storyPoints, setStoryPoints] = useState("");
  const [estimatedHours, setEstimatedHours] = useState("");
  const [priority, setPriority] = useState(3);
  const [importance, setImportance] = useState(3);
  const [submissionDate, setSubmissionDate] = useState("");
  const [assignedToId, setAssignedToId] = useState<string>("");
  const [reviewById, setReviewById] = useState<string>("");
  const [saving, setSaving] = useState(false);

  const { createTask, updateTask, lists, boardMembers } = useStore();
  const parentList = task ? lists.find((l) => l.id === task.list_id) : null;

  useEffect(() => {
    setName(task?.name ?? "");
    setDescription(task?.description ?? "");
    setStoryPoints(task?.story_points != null ? String(task.story_points) : "");
    setEstimatedHours(task?.estimated_hours != null ? String(task.estimated_hours) : "");
    setPriority(task?.priority ?? 3);
    setImportance(task?.importance ?? 3);
    setSubmissionDate(task?.submission_date ? task.submission_date.slice(0, 10) : "");
    setAssignedToId(task?.assigned_to_id ?? "");
    setReviewById(task?.review_by_id ?? "");
  }, [task]);

  const ownerMember = task?.owned_by_id
    ? boardMembers.find((m) => m.user_id === task.owned_by_id)
    : null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      const payload = {
        name: name.trim(),
        description: description.trim() || null,
        story_points: storyPoints !== "" ? Number(storyPoints) : null,
        estimated_hours: estimatedHours !== "" ? Number(estimatedHours) : null,
        priority,
        importance,
        submission_date: submissionDate
          ? new Date(submissionDate + "T00:00:00").toISOString()
          : null,
        assigned_to_id: assignedToId || null,
        review_by_id: reviewById || null,
      };
      if (task) {
        await updateTask(task.id, payload);
      } else if (listId) {
        await createTask(listId, payload);
      }
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>{task ? "Edit Task" : "New Task"}</h2>

        {parentList && (
          <div className="task-status-row">
            Status: <span className="task-list-badge">{parentList.name}</span>
            {ownerMember && (
              <span className="task-status-owner">
                Owned by: <strong>{ownerMember.email}</strong>
              </span>
            )}
          </div>
        )}

        <form onSubmit={submit}>
          <div className="field">
            <label>Name</label>
            <input
              autoFocus
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              placeholder="Task name"
            />
          </div>

          <div className="field">
            <label>Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="Optional description"
            />
          </div>

          <div className="modal-row">
            <div className="field">
              <label>Priority (1=Low, 5=High)</label>
              <select value={priority} onChange={(e) => setPriority(Number(e.target.value))}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Importance (1=Low, 5=High)</label>
              <select value={importance} onChange={(e) => setImportance(Number(e.target.value))}>
                {[1, 2, 3, 4, 5].map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Story Points</label>
              <input
                type="number"
                min="0"
                value={storyPoints}
                onChange={(e) => setStoryPoints(e.target.value)}
                placeholder="—"
              />
            </div>
            <div className="field">
              <label>Est. Hours</label>
              <input
                type="number"
                min="0"
                step="0.5"
                value={estimatedHours}
                onChange={(e) => setEstimatedHours(e.target.value)}
                placeholder="—"
              />
            </div>
          </div>

          <div className="field">
            <label>Submission Date</label>
            <input
              type="date"
              value={submissionDate}
              onChange={(e) => setSubmissionDate(e.target.value)}
            />
          </div>

          <div className="modal-section">People</div>

          <div className="modal-row-2">
            <div className="field">
              <label>Assigned To</label>
              <select value={assignedToId} onChange={(e) => setAssignedToId(e.target.value)}>
                <option value="">(none)</option>
                {boardMembers.map((m) => (
                  <option key={m.user_id} value={m.user_id}>{m.email}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Review By</label>
              <select value={reviewById} onChange={(e) => setReviewById(e.target.value)}>
                <option value="">(none)</option>
                {boardMembers.map((m) => (
                  <option key={m.user_id} value={m.user_id}>{m.email}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="modal-actions">
            <button type="button" onClick={onClose} className="btn-ghost">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Saving…" : task ? "Save" : "Create"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
