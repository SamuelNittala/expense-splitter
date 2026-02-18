import { type FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";

interface Member {
  user_id: number;
  name: string;
  email: string;
}

interface MemberListProps {
  groupId: number;
  members: Member[];
}

export function MemberList({ groupId, members }: MemberListProps) {
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");

  const addMember = useMutation({
    mutationFn: (data: { email: string }) => api.addMember(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["group", groupId] });
      setEmail("");
      setError("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed"),
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    addMember.mutate({ email: email.trim() });
  }

  return (
    <section>
      <h2>Members</h2>
      <ul>
        {members.map((m) => (
          <li key={m.user_id}>
            {m.name} ({m.email})
          </li>
        ))}
      </ul>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleSubmit}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Add member by email"
          required
        />
        <button type="submit" disabled={addMember.isPending}>
          Add
        </button>
      </form>
    </section>
  );
}
