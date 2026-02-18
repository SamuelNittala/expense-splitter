import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { MemberList } from "../components/MemberList";
import { AddExpenseForm } from "../components/AddExpenseForm";
import { ExpenseList } from "../components/ExpenseList";
import { BalancePanel } from "../components/BalancePanel";
import { SettlementPanel } from "../components/SettlementPanel";

export function GroupPage() {
  const { groupId } = useParams<{ groupId: string }>();
  const id = Number(groupId);

  const {
    data: group,
    isLoading,
    error,
  } = useQuery({
    queryKey: ["group", id],
    queryFn: () => api.getGroup(id),
    enabled: !isNaN(id),
  });

  if (isLoading) return <p>Loading...</p>;
  if (error) return <p>Error loading group.</p>;
  if (!group) return <p>Group not found.</p>;

  return (
    <div className="group-page">
      <Link to="/">Back to Dashboard</Link>
      <h1>{group.name}</h1>
      <MemberList groupId={id} members={group.members} />
      <AddExpenseForm groupId={id} />
      <ExpenseList groupId={id} />
      <BalancePanel groupId={id} />
      <SettlementPanel groupId={id} />
    </div>
  );
}
