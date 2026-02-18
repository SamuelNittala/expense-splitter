import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatCents } from "../utils/money";

interface ExpenseListProps {
  groupId: number;
}

export function ExpenseList({ groupId }: ExpenseListProps) {
  const queryClient = useQueryClient();

  const { data: expenses = [], isLoading } = useQuery({
    queryKey: ["expenses", groupId],
    queryFn: () => api.listExpenses(groupId),
  });

  const deleteExpense = useMutation({
    mutationFn: (expenseId: number) => api.deleteExpense(groupId, expenseId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["expenses", groupId] });
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
    },
  });

  if (isLoading) return <p>Loading expenses...</p>;

  return (
    <section>
      <h2>Expenses</h2>
      {expenses.length === 0 && <p>No expenses yet.</p>}
      <ul>
        {expenses.map((exp) => (
          <li key={exp.id}>
            <span>
              {exp.description} - {formatCents(exp.amount)} (paid by{" "}
              {exp.payer_name})
            </span>
            <button
              onClick={() => deleteExpense.mutate(exp.id)}
              disabled={deleteExpense.isPending}
            >
              Delete
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
