const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

class ApiError extends Error {
  status: number;
  code: string;
  details?: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = body.error || {};
    throw new ApiError(
      response.status,
      error.code || "UNKNOWN",
      error.message || "Request failed",
      error.details,
    );
  }

  return response.json();
}

export const api = {
  // Auth
  register: (data: { email: string; password: string; name: string }) =>
    request<{ id: number; email: string; name: string }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  login: (data: { email: string; password: string }) =>
    request<{ token: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  me: () => request<{ id: number; email: string; name: string }>("/auth/me"),

  // Groups
  createGroup: (data: { name: string }) =>
    request<{ id: number; name: string }>("/groups", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  listGroups: () =>
    request<Array<{ id: number; name: string; member_count: number }>>("/groups"),
  getGroup: (id: number) =>
    request<{
      id: number;
      name: string;
      members: Array<{ user_id: number; name: string; email: string }>;
    }>(`/groups/${id}`),
  addMember: (groupId: number, data: { email: string }) =>
    request(`/groups/${groupId}/members`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  removeMember: (groupId: number, userId: number) =>
    request(`/groups/${groupId}/members/${userId}`, { method: "DELETE" }),

  // Expenses
  createExpense: (
    groupId: number,
    data: { amount: number; description: string },
  ) =>
    request(`/groups/${groupId}/expenses`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  listExpenses: (groupId: number) =>
    request<
      Array<{
        id: number;
        amount: number;
        description: string;
        paid_by: number;
        payer_name: string;
        created_at: string;
        splits: Array<{ user_id: number; name: string; amount: number }>;
      }>
    >(`/groups/${groupId}/expenses`),
  deleteExpense: (groupId: number, expenseId: number) =>
    request(`/groups/${groupId}/expenses/${expenseId}`, { method: "DELETE" }),

  // Settlements
  getBalances: (groupId: number) =>
    request<Array<{ user_id: number; name: string; balance: number }>>(
      `/groups/${groupId}/balances`,
    ),
  getSettlements: (groupId: number) =>
    request<
      Array<{
        from_user_id: number;
        from_name: string;
        to_user_id: number;
        to_name: string;
        amount: number;
      }>
    >(`/groups/${groupId}/settlements`),
  recordPayment: (
    groupId: number,
    data: { paid_to: number; amount: number },
  ) =>
    request(`/groups/${groupId}/payments`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

export { ApiError };
