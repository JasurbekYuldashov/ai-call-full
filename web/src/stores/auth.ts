import { create } from "zustand";
import { persist } from "zustand/middleware";

export type Organization = {
  id: number;
  name: string;
  slug: string;
  locale: string;
  status: string;
};

export type User = {
  id: number;
  email: string;
  full_name: string | null;
  role: "super_admin" | "owner" | "admin" | "operator" | "viewer";
  is_active: boolean;
  is_email_verified: boolean;
  locale: string;
  organization_id: number | null;
  organization: Organization | null;
};

type AuthState = {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  setTokens: (access: string, refresh: string) => void;
  setUser: (u: User | null) => void;
  logout: () => void;
};

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      setTokens: (access, refresh) => set({ accessToken: access, refreshToken: refresh }),
      setUser: (u) => set({ user: u }),
      logout: () => set({ accessToken: null, refreshToken: null, user: null }),
    }),
    { name: "ai-call-auth" },
  ),
);
