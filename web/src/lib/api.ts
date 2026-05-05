/**
 * Axios client + auth interceptors.
 * Token store'dan oladi va 401'da auto-logout qiladi.
 */
import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";

import { useAuthStore } from "@/stores/auth";

const BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api/v1";

export const api = axios.create({
  baseURL: BASE,
  timeout: 30000,
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAuthStore.getState().accessToken;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  async (err: AxiosError) => {
    const status = err.response?.status;
    if (status === 401) {
      // Refresh urinishi kelajakda; hozircha logout
      useAuthStore.getState().logout();
    }
    return Promise.reject(err);
  },
);

export default api;
