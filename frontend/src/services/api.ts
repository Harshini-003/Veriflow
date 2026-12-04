import axios from "axios";
import type {
  AuthResponse,
  CsvProfileResponse,
  DatasetAnalysisResponse,
  DatasetBatchHistoryItem,
  DriftStatusResponse,
  ModelsArenaResponse,
  PredictionResult,
  SystemSettingsResponse,
  TransactionPayload,
  UserProfile,
} from "../types/veriflow";

const TOKEN_KEY = "veriflow_jwt_token";

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/login" && path !== "/signup" && path !== "/") {
        localStorage.removeItem(TOKEN_KEY);
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  signup: async (payload: {
    full_name: string;
    email: string;
    password: string;
  }): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/auth/signup", payload);
    return data;
  },
  login: async (payload: { email: string; password: string }): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/auth/login", payload);
    return data;
  },
  capabilities: async () => {
    const { data } = await apiClient.get<{ demo_enabled: boolean }>("/api/auth/capabilities");
    return data;
  },
  demoLogin: async (): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/auth/demo-login");
    return data;
  },
  me: async (): Promise<UserProfile> => {
    const { data } = await apiClient.get<UserProfile>("/api/auth/me");
    return data;
  },
};

export const fraudApi = {
  health: async () => {
    const { data } = await apiClient.get("/api/health");
    return data;
  },
  predict: async (payload: TransactionPayload): Promise<PredictionResult> => {
    const { data } = await apiClient.post<PredictionResult>("/api/predict", payload);
    return data;
  },
  preview: async (payload: TransactionPayload): Promise<PredictionResult> => {
    const { data } = await apiClient.post<PredictionResult>("/api/predict/preview", payload);
    return data;
  },
  getTransactions: async (params?: Record<string, string | number | undefined>) => {
    const { data } = await apiClient.get("/api/transactions", { params });
    return data;
  },
  exportCsv: async (params?: Record<string, string | undefined>): Promise<Blob> => {
    const { data } = await apiClient.get("/api/transactions/export.csv", {
      params,
      responseType: "blob",
    });
    return data;
  },
  seedTransactions: async (count = 12) => {
    const { data } = await apiClient.post(`/api/transactions/seed?count=${count}`);
    return data;
  },
  getModels: async (): Promise<ModelsArenaResponse> => {
    const { data } = await apiClient.get<ModelsArenaResponse>("/api/models");
    return data;
  },
  promoteModel: async (model_key: string): Promise<ModelsArenaResponse> => {
    const { data } = await apiClient.post<ModelsArenaResponse>("/api/models/promote", { model_key });
    return data;
  },
  rollbackModel: async (): Promise<ModelsArenaResponse> => {
    const { data } = await apiClient.post<ModelsArenaResponse>("/api/models/rollback");
    return data;
  },
  getDrift: async (simulate_shift: "none" | "moderate" | "severe" = "none"): Promise<DriftStatusResponse> => {
    const { data } = await apiClient.get<DriftStatusResponse>("/api/monitoring/drift", {
      params: { simulate_shift, persist: true },
    });
    return data;
  },
  triggerRetrain: async (trigger_reason = "manual_monitoring_trigger") => {
    const { data } = await apiClient.post("/api/monitoring/retrain", { trigger_reason });
    return data;
  },
  getSettings: async (): Promise<SystemSettingsResponse> => {
    const { data } = await apiClient.get<SystemSettingsResponse>("/api/settings");
    return data;
  },
  updateSettings: async (payload: {
    medium_threshold: number;
    high_threshold: number;
    psi_moderate_threshold: number;
    psi_critical_threshold: number;
  }): Promise<SystemSettingsResponse> => {
    const { data } = await apiClient.put<SystemSettingsResponse>("/api/settings", payload);
    return data;
  },
};

export const datasetApi = {
  profileCsv: async (file: File): Promise<CsvProfileResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await apiClient.post<CsvProfileResponse>("/api/datasets/profile", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  uploadAnalyzeCsv: async (
    file: File,
    mode: string,
    targetColumn: string | null
  ): Promise<DatasetAnalysisResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("mode", mode);
    if (targetColumn) {
      formData.append("target_column", targetColumn);
    }
    const { data } = await apiClient.post<DatasetAnalysisResponse>("/api/datasets/upload-analyze", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 120000,
    });
    return data;
  },
  exportBatchCsv: async (batchId: string): Promise<Blob> => {
    const { data } = await apiClient.get(`/api/datasets/${batchId}/export`, {
      responseType: "blob",
    });
    return data;
  },
  getHistory: async (): Promise<DatasetBatchHistoryItem[]> => {
    const { data } = await apiClient.get<DatasetBatchHistoryItem[]>("/api/datasets/history");
    return data;
  },
  deleteBatch: async (batchId: string): Promise<void> => {
    await apiClient.delete(`/api/datasets/${encodeURIComponent(batchId)}`);
  },
  getBatchDetails: async (batchId: string): Promise<DatasetAnalysisResponse> => {
    const { data } = await apiClient.get<DatasetAnalysisResponse>(`/api/datasets/${batchId}`);
    return data;
  },
};

export { TOKEN_KEY };
