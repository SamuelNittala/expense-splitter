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

  if (isLoading) return <div className="page"><p className="loading">Loading...</p></div>;
  if (error) return <div className="page"><p className="error">Error loading group.</p></div>;
  if (!group) return <div className="page"><p className="error">Group not found.</p></div>;

  return (
    <div className="page">
      <Link to="/" className="back-link">Dashboard</Link>
      <h1 className="group-title">{group.name}</h1>
      <BalancePanel groupId={id} />
      <SettlementPanel groupId={id} />
      <hr className="divider" />
      <ExpenseList groupId={id} />
      <AddExpenseForm groupId={id} />
      <hr className="divider" />
      <MemberList groupId={id} members={group.members} />
    </div>
  );
}
