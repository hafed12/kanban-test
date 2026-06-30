import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Task } from "../api/types";
import { useStore } from "../store/useStore";

interface Props {
  task: Task;
  onEdit: (task: Task) => void;
  animDelay?: number;
}

export function TaskCard({ task, onEdit, animDelay }: Props) {
  const { deleteTask, boardMembers } = useStore();
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: task.id, data: { type: "task", task } });

  const assignee = task.assigned_to_id
    ? boardMembers.find((m) => m.user_id === task.assigned_to_id)
    : null;

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
    animationDelay: animDelay != null ? `${animDelay}s` : undefined,
  };

  return (
    <div ref={setNodeRef} style={style} className="task-card" {...attributes}>
      <div className="task-drag-handle" {...listeners}>⠿</div>
      <div className="task-body" onClick={() => onEdit(task)}>
        <div className="task-meta">
          {task.task_number && (
            <span className="task-number-badge" title="Task number">
              {task.task_number}
            </span>
          )}
          <span
            className={`task-priority-badge priority-${task.priority}`}
            title={`Priority ${task.priority}`}
          >
            P{task.priority}
          </span>
          {task.story_points != null && (
            <span className="task-sp-badge" title="Story points">
              {task.story_points}sp
            </span>
          )}
          {task.estimated_hours != null && (
            <span className="task-hours-badge" title="Estimated hours">
              {task.estimated_hours}h
            </span>
          )}
          {task.submission_date && (
            <span className="task-date-badge" title="Due date">
              {new Date(task.submission_date).toLocaleDateString()}
            </span>
          )}
          {assignee && (
            <span
              className="task-assignee-badge"
              title={`Assigned to ${assignee.email}`}
            >
              {assignee.email[0].toUpperCase()}
            </span>
          )}
        </div>
        <p className="task-name">{task.name}</p>
        {task.description && <p className="task-desc">{task.description}</p>}
      </div>
      <button
        className="task-delete"
        title="Delete task"
        onClick={(e) => {
          e.stopPropagation();
          deleteTask(task.id);
        }}
      >
        ×
      </button>
    </div>
  );
}
