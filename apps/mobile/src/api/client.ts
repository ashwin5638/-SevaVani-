import axios, { AxiosError, AxiosInstance, AxiosRequestConfig, AxiosResponse, InternalAxiosRequestConfig } from "axios";

const API_URL = (process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000").replace(/\/+$/, "");

interface AuthHandlers {
  getAccessToken: () => string | null;
  refreshAccessToken: () => Promise<void>;
  logout: () => void;
}

let authHandlers: AuthHandlers = {
  getAccessToken: () => null,
  refreshAccessToken: async () => {
    throw new Error("Auth handlers not initialized");
  },
  logout: () => {},
};

export function setAuthHandlers(handlers: AuthHandlers) {
  authHandlers = handlers;
}

class ApiClient {
  private client: AxiosInstance | null = null;

  private getClient(): AxiosInstance {
    if (this.client) return this.client;

    const axiosLib = typeof axios?.create === "function" ? axios : (axios as { default?: typeof axios })?.default;
    if (!axiosLib || typeof axiosLib.create !== "function") {
      throw new Error("Axios create() is unavailable");
    }

    const instance = axiosLib.create({
      baseURL: API_URL,
      timeout: 30000,
      headers: {
        "Content-Type": "application/json",
      },
    });

    instance.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const accessToken = authHandlers.getAccessToken();
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    instance.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;

        if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            await authHandlers.refreshAccessToken();
            const newAccessToken = authHandlers.getAccessToken();
            if (newAccessToken && originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
            }
            return instance(originalRequest);
          } catch {
            authHandlers.logout();
            return Promise.reject(error);
          }
        }

        return Promise.reject(error);
      }
    );

    this.client = instance;
    return instance;
  }

  get<T = any, D = any>(url: string, config?: AxiosRequestConfig<D>): Promise<AxiosResponse<T, D>> {
    return this.getClient().get<T, AxiosResponse<T, D>, D>(url, config);
  }

  post<T = any, D = any>(url: string, data?: D, config?: AxiosRequestConfig<D>): Promise<AxiosResponse<T, D>> {
    return this.getClient().post<T, AxiosResponse<T, D>, D>(url, data, config);
  }

  put<T = any, D = any>(url: string, data?: D, config?: AxiosRequestConfig<D>): Promise<AxiosResponse<T, D>> {
    return this.getClient().put<T, AxiosResponse<T, D>, D>(url, data, config);
  }

  patch<T = any, D = any>(url: string, data?: D, config?: AxiosRequestConfig<D>): Promise<AxiosResponse<T, D>> {
    return this.getClient().patch<T, AxiosResponse<T, D>, D>(url, data, config);
  }

  delete<T = any, D = any>(url: string, config?: AxiosRequestConfig<D>): Promise<AxiosResponse<T, D>> {
    return this.getClient().delete<T, AxiosResponse<T, D>, D>(url, config);
  }
}

export const api = new ApiClient();
