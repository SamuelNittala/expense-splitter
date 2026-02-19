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
    <div className="page">
      <header className="page-header">
        <h1>Settle Up</h1>
        <div className="page-header__actions">
          <span className="page-header__user">{user?.name}</span>
          <button className="btn--ghost" onClick={logout}>
            Sign Out
          </button>
        </div>
      </header>

      <section>
        <h2>Your Groups</h2>
        {isLoading && <p className="loading">Loading...</p>}
        {groups.length === 0 && !isLoading && (
          <p className="empty-state">No groups yet. Create one below.</p>
        )}
        {groups.map((g) => (
          <Link key={g.id} to={`/groups/${g.id}`} style={{ textDecoration: "none" }}>
            <div className="card">
              <span className="card__title">{g.name}</span>
              <span className="card__meta">
                {g.member_count} {g.member_count === 1 ? "member" : "members"}
              </span>
            </div>
          </Link>
        ))}
      </section>

      <hr className="divider" />

      <section>
        <h2>New Group</h2>
        {error && <p className="error">{error}</p>}
        <form className="inline-form" onSubmit={handleCreateGroup}>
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
