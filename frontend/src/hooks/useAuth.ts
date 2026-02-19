import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";

export function useAuth() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const token = localStorage.getItem("token");

  const { data: user, isLoading } = useQuery({
    queryKey: ["auth", "me"],
    queryFn: api.me,
    enabled: !!token,
    retry: false,
  });

  const login = async (email: string, password: string) => {
    const { token } = await api.login({ email, password });
    localStorage.setItem("token", token);
    await queryClient.invalidateQueries({ queryKey: ["auth"] });
  };

  const register = async (email: string, password: string, name: string) => {
    await api.register({ email, password, name });
    await login(email, password);
  };

  const logout = () => {
    localStorage.removeItem("token");
    queryClient.clear();
    navigate("/login");
  };

  return {
    user: user || null,
    isLoading,
    isAuthenticated: !!user,
    login,
    register,
    logout,
  };
}
