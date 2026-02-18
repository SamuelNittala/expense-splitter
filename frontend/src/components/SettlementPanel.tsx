import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { formatCents } from "../utils/money";

interface SettlementPanelProps {
  groupId: number;
}

export function SettlementPanel({ groupId }: SettlementPanelProps) {
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const { data: settlements = [], isLoading } = useQuery({
    queryKey: ["settlements", groupId],
    queryFn: () => api.getSettlements(groupId),
  });

  const recordPayment = useMutation({
    mutationFn: (data: { paid_to: number; amount: number }) =>
      api.recordPayment(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
    },
  });

  if (isLoading) return <p>Loading settlements...</p>;

  if (settlements.length === 0) return (
    <section>
      <h2>Settlements</h2>
      <p>All settled up!</p>
    </section>
  );

  return (
    <section>
      <h2>Settlements</h2>
      <ul>
        {settlements.map((s) => (
          <li key={`${s.from_user_id}-${s.to_user_id}`}>
            <span>
              {s.from_user_id === user?.id ? "You" : s.from_name} owes{" "}
              {s.to_user_id === user?.id ? "You" : s.to_name}{" "}
              {formatCents(s.amount)}
            </span>
            {s.from_user_id === user?.id && (
              <button
                onClick={() =>
                  recordPayment.mutate({
                    paid_to: s.to_user_id,
                    amount: s.amount,
                  })
                }
                disabled={recordPayment.isPending}
              >
                Record Payment
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
