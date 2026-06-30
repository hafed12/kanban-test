import { useState } from "react";
import { SortableContext, useSortable, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { KanbanList as KanbanListType, Task } from "../api/types";

const SORT_LABEL: Record<string, string> = {
  creation: "",
  priority: "↕ priority",
  importance: "↕ importance",
  combined: "↕ priority+importance",
};
import { useStore } from "../store/useStore";
import { TaskCard } from "./TaskCard";

interface Props {
  list: KanbanListType;
  index?: number;
  onEditTask: (task: Task) => void;
  onAddTask: (listId: string) => void;
}

export function KanbanList({ list, index = 0, onEditTask, onAddTask }: Props) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(list.name);
  const { updateList, deleteList } = useStore();

  // useSortable makes this element both draggable (for list reordering) and
  // droppable (so tasks can be dropped onto empty lists via the list's own ID).
  const {
    setNodeRef,
    attributes,
    listeners,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: list.id, data: { type: "list", list } });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
    animationDelay: `${index * 0.06}s`,
  };

  const commitRename = async () => {
    setEditing(false);
    if (name.trim() && name.trim() !== list.name) {
      await updateList(list.id, { name: name.trim() });
    } else {
      setName(list.name);
    }
  };

  const taskIds = list.tasks.map((t) => t.id);

  return (
    <div ref={setNodeRef} style={style} className="kanban-list">
      <div className="list-header">
        <div className="list-drag" {...attributes} {...listeners}>⠿</div>
        {editing ? (
          <input
            autoFocus
            value={name}
            onChange={(e) => setName(e.target.value)}
            onBlur={commitRename}
            onKeyDown={(e) => {
              if (e.key === "Enter") commitRename();
              if (e.key === "Escape") { setEditing(false); setName(list.name); }
            }}
            className="list-name-input"
          />
        ) : (
          <h2 className="list-name" onClick={() => setEditing(true)}>{list.name}</h2>
        )}
        {SORT_LABEL[list.sort_order] && (
          <span className="list-sort-badge" title="List sort order">
            {SORT_LABEL[list.sort_order]}
          </span>
        )}
        <button
          className="list-delete"
          title="Delete list"
          onClick={() => {
            if (confirm(`Delete list "${list.name}" and all its tasks?`)) deleteList(list.id);
          }}
        >
          ×
        </button>
      </div>

      <SortableContext items={taskIds} strategy={verticalListSortingStrategy}>
        <div className="task-list">
          {list.tasks.map((task, taskIdx) => (
            <TaskCard
              key={task.id}
              task={task}
              onEdit={onEditTask}
              animDelay={taskIdx * 0.04}
            />
          ))}
          {taskIds.length === 0 && (
            <div className="empty-list-placeholder">Drop tasks here</div>
          )}
        </div>
      </SortableContext>

      <button className="add-task-btn" onClick={() => onAddTask(list.id)}>
        + Add task
      </button>
    </div>
  );
}
