import axios from "axios";

const apiClient = axios.create({
  baseURL: "http://localhost:8000",
  timeout: 120000,
});

export async function analyzePDF(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await apiClient.post("/analyze", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });

  return response.data;
}

export default apiClient;
