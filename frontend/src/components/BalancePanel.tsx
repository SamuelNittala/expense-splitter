import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { useAuth } from "../hooks/useAuth";
import { formatCents } from "../utils/money";

interface BalancePanelProps {
  groupId: number;
}

export function BalancePanel({ groupId }: BalancePanelProps) {
  const { user } = useAuth();

  const { data: balances = [], isLoading } = useQuery({
    queryKey: ["balances", groupId],
    queryFn: () => api.getBalances(groupId),
  });

  if (isLoading) return <p className="loading">Loading balances...</p>;

  return (
    <section>
      <h2>Balances</h2>
      {balances.length === 0 && <p className="empty-state">No balances to show.</p>}
      <ul>
        {balances.map((b) => {
          const name = b.user_id === user?.id ? "You" : b.name;
          const isPositive = b.balance > 0;
          const isZero = b.balance === 0;

          return (
            <li key={b.user_id} className="balance-row">
              <span className="balance-row__name">{name}</span>
              <span className="balance-row__status">
                {isZero ? (
                  <span className="badge--settled">settled</span>
                ) : (
                  <>
                    <span className="balance-row__label">
                      {isPositive ? "is owed" : "owes"}
                    </span>
                    <span className={`money ${isPositive ? "money--positive" : "money--negative"}`}>
                      {formatCents(Math.abs(b.balance))}
                    </span>
                  </>
                )}
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
