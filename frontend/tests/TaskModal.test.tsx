import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { TaskModal } from "../src/components/TaskModal";

const mockCreateTask = vi.fn();
const mockUpdateTask = vi.fn();

vi.mock("../src/store/useStore", () => ({
  useStore: () => ({
    createTask: mockCreateTask,
    updateTask: mockUpdateTask,
    lists: [],
    boardMembers: [],
  }),
}));

const makeTask = (overrides = {}) => ({
  id: "t1",
  task_number: null,
  name: "Fix bug",
  description: "Detailed desc",
  story_points: null,
  estimated_hours: null,
  priority: 3,
  importance: 3,
  position: 0,
  submission_date: null,
  assigned_to_id: null,
  review_by_id: null,
  owned_by_id: null,
  list_id: "l1",
  created_at: "",
  updated_at: "",
  ...overrides,
});

describe("TaskModal", () => {
  beforeEach(() => {
    mockCreateTask.mockReset();
    mockUpdateTask.mockReset();
  });

  it("renders create mode when no task is provided", () => {
    render(<TaskModal task={null} listId="list-1" onClose={() => {}} />);
    expect(screen.getByText("New Task")).toBeInTheDocument();
    expect(screen.getByText("Create")).toBeInTheDocument();
  });

  it("renders edit mode when a task is provided", () => {
    const task = makeTask();
    render(<TaskModal task={task} listId={null} onClose={() => {}} />);
    expect(screen.getByText("Edit Task")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Fix bug")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Detailed desc")).toBeInTheDocument();
  });

  it("calls createTask with name on submit", async () => {
    mockCreateTask.mockResolvedValue(undefined);
    const onClose = vi.fn();
    render(<TaskModal task={null} listId="list-1" onClose={onClose} />);

    fireEvent.change(screen.getByPlaceholderText("Task name"), {
      target: { value: "  New task  " },
    });
    fireEvent.click(screen.getByText("Create"));

    await waitFor(() => {
      expect(mockCreateTask).toHaveBeenCalledWith(
        "list-1",
        expect.objectContaining({ name: "New task" })
      );
    });
  });

  it("calls updateTask with updated name on save", async () => {
    mockUpdateTask.mockResolvedValue(undefined);
    const task = makeTask({ name: "Old name", description: "Old desc" });
    render(<TaskModal task={task} listId={null} onClose={() => {}} />);

    fireEvent.change(screen.getByDisplayValue("Old name"), {
      target: { value: "New name" },
    });
    fireEvent.click(screen.getByText("Save"));

    await waitFor(() => {
      expect(mockUpdateTask).toHaveBeenCalledWith(
        "t1",
        expect.objectContaining({ name: "New name" })
      );
    });
  });
});
