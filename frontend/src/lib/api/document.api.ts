import { apiClient } from "./client";

interface UploadResponse {
  id: string;
}

export const uploadDocument = (file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append("file", file);

  return apiClient.post<UploadResponse>("/generate", formData);
};
