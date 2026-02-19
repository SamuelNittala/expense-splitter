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

  if (isLoading) return <p className="loading">Loading settlements...</p>;

  if (settlements.length === 0)
    return (
      <section>
        <h2>Suggested Settlements</h2>
        <p className="empty-state">All settled up!</p>
      </section>
    );

  return (
    <section>
      <h2>Suggested Settlements</h2>
      {settlements.map((s) => {
        const fromName = s.from_user_id === user?.id ? "You" : s.from_name;
        const toName = s.to_user_id === user?.id ? "You" : s.to_name;

        return (
          <div key={`${s.from_user_id}-${s.to_user_id}`} className="settlement-row">
            <div className="settlement-row__flow">
              <span>{fromName}</span>
              <span className="settlement-row__arrow">&rarr;</span>
              <span>{toName}</span>
            </div>
            <div className="settlement-row__actions">
              <span className="money">{formatCents(s.amount)}</span>
              {s.from_user_id === user?.id && (
                <button
                  className="btn--settle btn--small"
                  onClick={() =>
                    recordPayment.mutate({
                      paid_to: s.to_user_id,
                      amount: s.amount,
                    })
                  }
                  disabled={recordPayment.isPending}
                >
                  Settle
                </button>
              )}
            </div>
          </div>
        );
      })}
    </section>
  );
}
