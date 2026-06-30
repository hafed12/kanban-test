import { useEffect, useRef, useState } from "react";
import {
  DndContext,
  DragEndEvent,
  DragOverEvent,
  DragOverlay,
  DragStartEvent,
  PointerSensor,
  closestCenter,
  pointerWithin,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import {
  SortableContext,
  arrayMove,
  horizontalListSortingStrategy,
} from "@dnd-kit/sortable";
import type { Board as BoardType, KanbanList as KanbanListType, SortOrder, Task } from "../api/types";
import { useStore } from "../store/useStore";
import { KanbanList as KanbanListComp } from "./KanbanList";
import { TaskCard } from "./TaskCard";
import { TaskModal } from "./TaskModal";
import { BoardSettings } from "./BoardSettings";

function collisionDetection(args: Parameters<typeof pointerWithin>[0]) {
  const pw = pointerWithin(args);
  return pw.length > 0 ? pw : closestCenter(args);
}

function useBoardWebSocket(boardId: string, onRefresh: () => void) {
  const onRefreshRef = useRef(onRefresh);
  onRefreshRef.current = onRefresh;

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) return;

    const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
    const wsBase = apiUrl.replace(/^http/, "ws");
    let ws: WebSocket | null = null;
    let retryCount = 0;
    let retryTimer: ReturnType<typeof setTimeout>;
    let unmounted = false;

    function connect() {
      if (unmounted) return;
      ws = new WebSocket(`${wsBase}/boards/${boardId}/ws?token=${token}`);

      ws.onopen = () => { retryCount = 0; };

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.type === "refresh") onRefreshRef.current();
        } catch {}
      };

      ws.onclose = () => {
        if (unmounted) return;
        const delay = Math.min(1000 * 2 ** retryCount, 30_000);
        retryCount++;
        retryTimer = setTimeout(connect, delay);
      };
    }

    connect();
    return () => {
      unmounted = true;
      clearTimeout(retryTimer);
      ws?.close();
    };
  }, [boardId]);
}

interface Props {
  board: BoardType;
  onBack: () => void;
}

export function Board({ board, onBack }: Props) {
  const {
    user,
    lists,
    boardMembers,
    fetchBoardLists,
    fetchBoardMembers,
    createList,
    updateTask,
    updateList,
    logout,
    searchTasks,
    clearSearch,
    searchResults,
    theme,
    toggleTheme,
  } = useStore();

  const currentMember = boardMembers.find((m) => m.user_id === user?.id);
  const isOwner = currentMember?.role === "owner";

  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [addingToList, setAddingToList] = useState<string | null>(null);
  const [newListName, setNewListName] = useState("");
  const [newListSortOrder, setNewListSortOrder] = useState<SortOrder>("creation");
  const [addingList, setAddingList] = useState(false);
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const [activeList, setActiveList] = useState<KanbanListType | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [showSettings, setShowSettings] = useState(false);
  const searchTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const originalListId = useRef<string | null>(null);

  useEffect(() => {
    fetchBoardLists(board.id);
    fetchBoardMembers(board.id);
  }, [board.id]);

  useBoardWebSocket(board.id, () => fetchBoardLists(board.id));

  const handleSearch = (q: string) => {
    setSearchQuery(q);
    if (searchTimeout.current) clearTimeout(searchTimeout.current);
    searchTimeout.current = setTimeout(() => {
      if (q.trim()) searchTasks(q);
      else clearSearch();
    }, 300);
  };

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } })
  );

  const listIds = lists.map((l) => l.id);

  const onDragStart = (e: DragStartEvent) => {
    if (e.active.data.current?.type === "task") {
      const task = e.active.data.current.task as Task;
      setActiveTask(task);
      originalListId.current = task.list_id;
    } else if (e.active.data.current?.type === "list") {
      const list = e.active.data.current.list as KanbanListType;
      setActiveList(list);
    }
  };

  const onDragOver = (e: DragOverEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    if (active.data.current?.type !== "task") return;

    const activeId = String(active.id);
    const overId = String(over.id);

    const currentLists = useStore.getState().lists;
    const sourceList = currentLists.find((l) => l.tasks.some((t) => t.id === activeId));
    if (!sourceList) return;

    const movingTask = sourceList.tasks.find((t) => t.id === activeId)!;

    const destList = currentLists.find((l) => l.id === overId);
    if (destList && destList.id !== sourceList.id) {
      useStore.setState((s) => ({
        lists: s.lists.map((l) => {
          if (l.id === sourceList.id)
            return { ...l, tasks: l.tasks.filter((t) => t.id !== activeId) };
          if (l.id === destList.id)
            return { ...l, tasks: [...l.tasks, { ...movingTask, list_id: destList.id }] };
          return l;
        }),
      }));
      return;
    }

    const destList2 = currentLists.find((l) => l.tasks.some((t) => t.id === overId));
    if (!destList2) return;

    const activeIdx = sourceList.tasks.findIndex((t) => t.id === activeId);
    const overIdx = destList2.tasks.findIndex((t) => t.id === overId);

    if (sourceList.id === destList2.id) {
      if (activeIdx === overIdx) return;
      useStore.setState((s) => ({
        lists: s.lists.map((l) =>
          l.id === sourceList.id
            ? { ...l, tasks: arrayMove(l.tasks, activeIdx, overIdx) }
            : l
        ),
      }));
    } else {
      useStore.setState((s) => ({
        lists: s.lists.map((l) => {
          if (l.id === sourceList.id)
            return { ...l, tasks: l.tasks.filter((t) => t.id !== activeId) };
          if (l.id === destList2.id) {
            const updated = [...l.tasks];
            updated.splice(overIdx, 0, { ...movingTask, list_id: l.id });
            return { ...l, tasks: updated };
          }
          return l;
        }),
      }));
    }
  };

  const onDragEnd = async (e: DragEndEvent) => {
    setActiveTask(null);
    setActiveList(null);
    const { active, over } = e;

    if (!over) {
      fetchBoardLists(board.id);
      return;
    }

    const activeData = active.data.current;

    if (activeData?.type === "list") {
      if (over.data.current?.type !== "list") return;
      const oldIdx = lists.findIndex((l) => l.id === active.id);
      const newIdx = lists.findIndex((l) => l.id === over.id);
      if (oldIdx !== newIdx && newIdx !== -1) {
        useStore.setState((s) => ({ lists: arrayMove(s.lists, oldIdx, newIdx) }));
        await updateList(String(active.id), { position: newIdx });
      }
      return;
    }

    if (activeData?.type === "task") {
      const activeId = String(active.id);
      const currentLists = useStore.getState().lists;
      const targetList = currentLists.find((l) => l.tasks.some((t) => t.id === activeId));
      if (!targetList) return;

      const newPosition = targetList.tasks.findIndex((t) => t.id === activeId);
      const isTransfer = targetList.id !== originalListId.current;

      await updateTask(activeId, {
        list_id: isTransfer ? targetList.id : undefined,
        position: newPosition,
      });
      originalListId.current = null;
    }
  };

  const addList = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newListName.trim()) return;
    await createList(newListName.trim(), newListSortOrder);
    setNewListName("");
    setNewListSortOrder("creation");
    setAddingList(false);
  };

  return (
    <div className="app">
      <header className="app-header">
        <button onClick={onBack} className="btn-ghost back-btn">← Boards</button>
        {board.project_code && (
          <span className="board-card-number">{board.project_code}</span>
        )}
        <h1>{board.name}</h1>
        {board.description && (
          <span className="board-desc-header">{board.description}</span>
        )}
        <div className="header-right">
          <input
            className="search-input"
            placeholder="Search tasks…"
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
          />
          <button
            className="btn-ghost theme-toggle-btn"
            title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            onClick={toggleTheme}
          >
            {theme === "dark" ? "🌙" : "☀"}
          </button>
          {isOwner ? (
            <button
              className="btn-ghost"
              title="Board settings"
              onClick={() => setShowSettings(true)}
            >
              ⚙ Settings
            </button>
          ) : (
            <button
              className="btn-ghost"
              title="View members"
              onClick={() => setShowSettings(true)}
            >
              Members
            </button>
          )}
          <span className="user-email">{user?.email}</span>
          <button onClick={logout} className="btn-ghost">Sign out</button>
        </div>
      </header>

      {searchResults !== null && (
        <div className="search-results">
          <div className="search-results-header">
            <h3>Search results ({searchResults.length})</h3>
            <button
              onClick={() => { clearSearch(); setSearchQuery(""); }}
              className="btn-ghost"
            >
              Clear
            </button>
          </div>
          {searchResults.length === 0 ? (
            <p className="empty-msg">No tasks match "{searchQuery}"</p>
          ) : (
            <div className="search-list">
              {searchResults.map((t) => {
                const listName = lists.find((l) => l.id === t.list_id)?.name;
                return (
                  <div
                    key={t.id}
                    className="search-result-item"
                    onClick={() => setEditingTask(t)}
                  >
                    <span className="task-name">{t.name}</span>
                    {listName && <span className="task-list-badge">{listName}</span>}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      <DndContext
        sensors={sensors}
        collisionDetection={collisionDetection}
        onDragStart={onDragStart}
        onDragOver={onDragOver}
        onDragEnd={onDragEnd}
      >
        <SortableContext items={listIds} strategy={horizontalListSortingStrategy}>
          <div className="board">
            {lists.map((list, idx) => (
              <KanbanListComp
                key={list.id}
                list={list}
                index={idx}
                onEditTask={setEditingTask}
                onAddTask={(listId) => setAddingToList(listId)}
              />
            ))}

            <div className="add-list-col">
              {addingList ? (
                <form onSubmit={addList} className="add-list-form">
                  <input
                    autoFocus
                    value={newListName}
                    onChange={(e) => setNewListName(e.target.value)}
                    placeholder="List name"
                    className="list-name-input"
                  />
                  <select
                    className="sort-order-select"
                    value={newListSortOrder}
                    onChange={(e) => setNewListSortOrder(e.target.value as SortOrder)}
                  >
                    <option value="creation">Sort by: creation order</option>
                    <option value="priority">Sort by: priority</option>
                    <option value="importance">Sort by: importance</option>
                    <option value="combined">Sort by: priority + importance</option>
                  </select>
                  <div className="add-list-actions">
                    <button type="submit" className="btn-primary">Add</button>
                    <button
                      type="button"
                      onClick={() => setAddingList(false)}
                      className="btn-ghost"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              ) : (
                <button className="add-list-btn" onClick={() => setAddingList(true)}>
                  + Add list
                </button>
              )}
            </div>
          </div>
        </SortableContext>

        <DragOverlay>
          {activeTask && (
            <div className="drag-overlay-wrapper">
              <TaskCard task={activeTask} onEdit={() => {}} />
            </div>
          )}
          {activeList && (
            <div className="drag-overlay-wrapper-list">
              <KanbanListComp list={activeList} onEditTask={() => {}} onAddTask={() => {}} />
            </div>
          )}
        </DragOverlay>
      </DndContext>

      {(editingTask || addingToList) && (
        <TaskModal
          task={editingTask}
          listId={addingToList}
          onClose={() => { setEditingTask(null); setAddingToList(null); }}
        />
      )}

      {showSettings && (
        <BoardSettings board={board} onClose={() => setShowSettings(false)} />
      )}
    </div>
  );
}
