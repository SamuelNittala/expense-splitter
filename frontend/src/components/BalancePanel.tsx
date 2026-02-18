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

  if (isLoading) return <p>Loading balances...</p>;

  function balanceLabel(balance: number): string {
    if (balance > 0) return `is owed ${formatCents(balance)}`;
    if (balance < 0) return `owes ${formatCents(Math.abs(balance))}`;
    return "settled up";
  }

  return (
    <section>
      <h2>Balances</h2>
      {balances.length === 0 && <p>No balances to show.</p>}
      <ul>
        {balances.map((b) => (
          <li key={b.user_id}>
            {b.user_id === user?.id ? "You" : b.name} - {balanceLabel(b.balance)}
          </li>
        ))}
      </ul>
    </section>
  );
}
