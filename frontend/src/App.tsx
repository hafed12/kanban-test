import { useEffect } from "react";
import { api } from "./api/client";
import type { User } from "./api/types";
import { AuthPage } from "./components/AuthPage";
import { BoardsPage } from "./components/BoardsPage";
import { Board } from "./components/Board";
import { useStore } from "./store/useStore";

export default function App() {
  const { user, setUser, fetchBoards, selectBoard, currentBoard } = useStore();

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) return;
    api
      .get<User>("/users/me")
      .then((u) => setUser(u))
      .catch(() => localStorage.removeItem("access_token"));
  }, []);

  useEffect(() => {
    if (user) fetchBoards();
  }, [user?.id]);

  if (!user) return <AuthPage />;

  if (currentBoard) {
    return (
      <Board
        board={currentBoard}
        onBack={() => selectBoard(null)}
      />
    );
  }

  return <BoardsPage onSelectBoard={(board) => selectBoard(board)} />;
}
