import { create } from "zustand";
import { api } from "../api/client";
import type { Board, BoardMember, KanbanList, MemberRole, SortOrder, Task, User } from "../api/types";
import { applyTheme, getStoredTheme, type Theme } from "../theme";

interface TaskData {
  name?: string;
  description?: string | null;
  story_points?: number | null;
  estimated_hours?: number | null;
  priority?: number;
  importance?: number;
  position?: number;
  list_id?: string;
  submission_date?: string | null;
  assigned_to_id?: string | null;
  review_by_id?: string | null;
  owned_by_id?: string | null;
}

interface KanbanStore {
  user: User | null;
  boards: Board[];
  currentBoard: Board | null;
  lists: KanbanList[];
  boardMembers: BoardMember[];
  searchResults: Task[] | null;
  isLoading: boolean;
  error: string | null;
  theme: Theme;

  setUser: (user: User | null) => void;
  toggleTheme: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;

  fetchBoards: () => Promise<void>;
  createBoard: (name: string, description?: string, project_code?: string) => Promise<Board>;
  updateBoard: (id: string, data: { name?: string; description?: string }) => Promise<void>;
  deleteBoard: (id: string) => Promise<void>;
  selectBoard: (board: Board | null) => void;

  fetchBoardLists: (boardId: string) => Promise<void>;
  fetchBoardMembers: (boardId: string) => Promise<void>;
  inviteMember: (boardId: string, email: string, role?: MemberRole) => Promise<void>;
  updateMemberRole: (boardId: string, userId: string, role: MemberRole) => Promise<void>;
  removeMember: (boardId: string, userId: string) => Promise<void>;

  createList: (name: string, sort_order?: SortOrder) => Promise<void>;
  updateList: (id: string, data: { name?: string; position?: number; sort_order?: SortOrder }) => Promise<void>;
  deleteList: (id: string) => Promise<void>;

  createTask: (listId: string, data: TaskData & { name: string }) => Promise<void>;
  updateTask: (id: string, data: TaskData) => Promise<void>;
  deleteTask: (id: string) => Promise<void>;

  searchTasks: (query: string) => Promise<void>;
  clearSearch: () => void;
}

export const useStore = create<KanbanStore>((set, get) => ({
  user: null,
  boards: [],
  currentBoard: null,
  lists: [],
  boardMembers: [],
  searchResults: null,
  isLoading: false,
  error: null,
  theme: getStoredTheme(),

  setUser: (user) => set({ user }),

  toggleTheme: () => {
    const next: Theme = get().theme === "dark" ? "light" : "dark";
    applyTheme(next);
    set({ theme: next });
  },

  login: async (email, password) => {
    const form = new FormData();
    form.append("username", email);
    form.append("password", password);
    const res = await fetch(
      `${import.meta.env.VITE_API_URL ?? "http://localhost:8000"}/auth/login`,
      { method: "POST", body: form }
    );
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail ?? "Login failed");
    }
    const data = await res.json();
    localStorage.setItem("access_token", data.access_token);
    const me = await api.get<User>("/users/me");
    set({ user: me });
  },

  register: async (email, password) => {
    await api.post("/auth/register", { email, password });
    await get().login(email, password);
  },

  logout: () => {
    localStorage.removeItem("access_token");
    set({ user: null, boards: [], currentBoard: null, lists: [], boardMembers: [], searchResults: null });
  },

  fetchBoards: async () => {
    set({ isLoading: true, error: null });
    try {
      const boards = await api.get<Board[]>("/boards");
      set({ boards, isLoading: false });
    } catch (e: any) {
      set({ error: e.message ?? "Failed to load boards", isLoading: false });
    }
  },

  createBoard: async (name, description, project_code) => {
    const board = await api.post<Board>("/boards", { name, description, project_code });
    set((s) => ({ boards: [...s.boards, board] }));
    return board;
  },

  updateBoard: async (id, data) => {
    const updated = await api.patch<Board>(`/boards/${id}`, data);
    set((s) => ({
      boards: s.boards.map((b) => (b.id === id ? updated : b)),
      currentBoard: s.currentBoard?.id === id ? updated : s.currentBoard,
    }));
  },

  deleteBoard: async (id) => {
    await api.delete(`/boards/${id}`);
    set((s) => ({
      boards: s.boards.filter((b) => b.id !== id),
      currentBoard: s.currentBoard?.id === id ? null : s.currentBoard,
      lists: s.currentBoard?.id === id ? [] : s.lists,
    }));
  },

  selectBoard: (board) => set({ currentBoard: board, lists: [], boardMembers: [] }),

  fetchBoardLists: async (boardId) => {
    set({ isLoading: true, error: null });
    try {
      const lists = await api.get<KanbanList[]>(`/boards/${boardId}/lists`);
      set({ lists, isLoading: false });
    } catch (e: any) {
      set({ error: e.message ?? "Failed to load lists", isLoading: false });
    }
  },

  fetchBoardMembers: async (boardId) => {
    try {
      const boardMembers = await api.get<BoardMember[]>(`/boards/${boardId}/members`);
      set({ boardMembers });
    } catch {
      // non-fatal — members list stays empty
    }
  },

  inviteMember: async (boardId, email, role = "member") => {
    const member = await api.post<BoardMember>(`/boards/${boardId}/members`, { email, role });
    set((s) => ({ boardMembers: [...s.boardMembers, member] }));
  },

  updateMemberRole: async (boardId, userId, role) => {
    const updated = await api.patch<BoardMember>(`/boards/${boardId}/members/${userId}`, { role });
    set((s) => ({
      boardMembers: s.boardMembers.map((m) => (m.user_id === userId ? updated : m)),
    }));
  },

  removeMember: async (boardId, userId) => {
    await api.delete(`/boards/${boardId}/members/${userId}`);
    set((s) => ({ boardMembers: s.boardMembers.filter((m) => m.user_id !== userId) }));
  },

  createList: async (name, sort_order = "creation") => {
    const { currentBoard } = get();
    if (!currentBoard) return;
    const lst = await api.post<KanbanList>(`/boards/${currentBoard.id}/lists`, { name, sort_order });
    set((s) => ({ lists: [...s.lists, { ...lst, tasks: [] }] }));
  },

  updateList: async (id, data) => {
    const updated = await api.patch<KanbanList>(`/lists/${id}`, data);
    if (data.position !== undefined) {
      const { currentBoard } = get();
      if (currentBoard) {
        const lists = await api.get<KanbanList[]>(`/boards/${currentBoard.id}/lists`);
        set({ lists });
      }
    } else {
      set((s) => ({
        lists: s.lists.map((l) => (l.id === id ? { ...updated, tasks: l.tasks } : l)),
      }));
    }
  },

  deleteList: async (id) => {
    await api.delete(`/lists/${id}`);
    set((s) => ({ lists: s.lists.filter((l) => l.id !== id) }));
  },

  createTask: async (listId, data) => {
    const task = await api.post<Task>(`/lists/${listId}/tasks`, data);
    set((s) => ({
      lists: s.lists.map((l) =>
        l.id === listId ? { ...l, tasks: [...l.tasks, task] } : l
      ),
    }));
  },

  updateTask: async (id, data) => {
    await api.patch<Task>(`/tasks/${id}`, data);
    const { currentBoard } = get();
    if (currentBoard) {
      const lists = await api.get<KanbanList[]>(`/boards/${currentBoard.id}/lists`);
      set({ lists });
    }
  },

  deleteTask: async (id) => {
    await api.delete(`/tasks/${id}`);
    set((s) => ({
      lists: s.lists.map((l) => ({
        ...l,
        tasks: l.tasks.filter((t) => t.id !== id),
      })),
    }));
  },

  searchTasks: async (query) => {
    if (!query.trim()) {
      set({ searchResults: null });
      return;
    }
    const results = await api.get<Task[]>(`/tasks?search=${encodeURIComponent(query)}`);
    set({ searchResults: results });
  },

  clearSearch: () => set({ searchResults: null }),
}));
