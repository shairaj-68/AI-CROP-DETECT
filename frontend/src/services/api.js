import axios from "axios";

const api = axios.create({
  baseURL: "/api",
});

export async function predictDisease(file, region = "Unknown") {
  const formData = new FormData();
  formData.append("file", file);
  const res = await axios.post(`/api/predict?region=${encodeURIComponent(region)}`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function fetchHistory() {
  const res = await api.get("/history?limit=50");
  return res.data;
}

export async function fetchAlerts() {
  const res = await api.get("/alerts?min_count=3");
  return res.data;
}

export async function fetchEducation() {
  const res = await api.get("/education");
  return res.data.topics;
}

export async function requestEducationLiveContent(payload) {
  const res = await api.post("/education/live-content", payload);
  return res.data;
}

export async function fetchCommunity() {
  const res = await api.get("/community?limit=20");
  return res.data;
}

export async function createCommunity(payload) {
  const res = await api.post("/community", payload);
  return res.data;
}

export async function requestAdvisory(payload) {
  const res = await api.post("/advisory", payload);
  return res.data;
}

export async function requestChat(payload) {
  const res = await api.post("/chat", payload);
  return res.data;
}

export async function requestWeatherRisk(payload) {
  const res = await api.post("/weather-risk", payload);
  return res.data;
}

export async function createGrowth(payload) {
  const res = await api.post("/growth", payload);
  return res.data;
}

export async function fetchGrowth(cropName = "") {
  const suffix = cropName ? `?crop_name=${encodeURIComponent(cropName)}` : "";
  const res = await api.get(`/growth${suffix}`);
  return res.data;
}

export async function createReport(predictionId) {
  const res = await api.post(`/reports/${predictionId}`);
  return res.data;
}
