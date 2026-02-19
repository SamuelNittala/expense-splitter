import { type FormEvent, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { dollarsToCents } from "../utils/money";

interface AddExpenseFormProps {
  groupId: number;
}

export function AddExpenseForm({ groupId }: AddExpenseFormProps) {
  const queryClient = useQueryClient();
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const createExpense = useMutation({
    mutationFn: (data: { amount: number; description: string }) =>
      api.createExpense(groupId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["expenses", groupId] });
      queryClient.invalidateQueries({ queryKey: ["balances", groupId] });
      queryClient.invalidateQueries({ queryKey: ["settlements", groupId] });
      setAmount("");
      setDescription("");
      setError("");
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Failed"),
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const cents = dollarsToCents(amount);
    if (cents === null) {
      setError("Enter a valid positive amount");
      return;
    }
    if (!description.trim()) return;
    setError("");
    createExpense.mutate({ amount: cents, description: description.trim() });
  }

  return (
    <section>
      <h2>Add Expense</h2>
      {error && <p className="error">{error}</p>}
      <form className="inline-form" onSubmit={handleSubmit}>
        <input
          type="number"
          step="0.01"
          min="0.01"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="Amount ($)"
          required
          style={{ maxWidth: "120px", flex: "0 0 auto" }}
        />
        <input
          type="text"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="What was it for?"
          required
        />
        <button type="submit" disabled={createExpense.isPending}>
          Add
        </button>
      </form>
    </section>
  );
}
