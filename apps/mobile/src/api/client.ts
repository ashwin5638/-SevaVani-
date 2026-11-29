import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from "axios";
import { useAuthStore } from "@/hooks/useAuth";

const API_URL = process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000";

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: `${API_URL}/api`,
      timeout: 30000,
      headers: {
        "Content-Type": "application/json",
      },
    });

    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const accessToken = useAuthStore.getState().accessToken;
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            await useAuthStore.getState().refreshAccessToken();
            const newAccessToken = useAuthStore.getState().accessToken;
            if (newAccessToken && originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
            }
            return this.client(originalRequest);
          } catch {
            useAuthStore.getState().logout();
            return Promise.reject(error);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  get = this.client.get.bind(this.client);
  post = this.client.post.bind(this.client);
  put = this.client.put.bind(this.client);
  patch = this.client.patch.bind(this.client);
  delete = this.client.delete.bind(this.client);
}

export const api = new ApiClient();