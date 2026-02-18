import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";

export function DashboardPage() {
  const { user, logout } = useAuth();
  const queryClient = useQueryClient();
  const [newGroupName, setNewGroupName] = useState("");
  const [error, setError] = useState("");

  const { data: groups = [], isLoading } = useQuery({
    queryKey: ["groups"],
    queryFn: api.listGroups,
  });

  const createGroup = useMutation({
    mutationFn: api.createGroup,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["groups"] });
      setNewGroupName("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed"),
  });

  function handleCreateGroup(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (!newGroupName.trim()) return;
    createGroup.mutate({ name: newGroupName.trim() });
  }

  return (
    <div className="dashboard">
      <header>
        <h1>Expense Splitter</h1>
        <div>
          <span>{user?.name}</span>
          <button onClick={logout}>Logout</button>
        </div>
      </header>
      <section>
        <h2>Your Groups</h2>
        {isLoading && <p>Loading...</p>}
        {groups.length === 0 && !isLoading && (
          <p>No groups yet. Create one below.</p>
        )}
        <ul>
          {groups.map((g) => (
            <li key={g.id}>
              <Link to={`/groups/${g.id}`}>
                {g.name} ({g.member_count} members)
              </Link>
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h2>Create Group</h2>
        {error && <p className="error">{error}</p>}
        <form onSubmit={handleCreateGroup}>
          <input
            type="text"
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            placeholder="Group name"
            required
          />
          <button type="submit" disabled={createGroup.isPending}>
            Create
          </button>
        </form>
      </section>
    </div>
  );
}
