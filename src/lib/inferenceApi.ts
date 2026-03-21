import type { PredictionResult } from '@/lib/strokeModel';

type ApiResponse = {
  label: string;
  confidence: number; // 0..1
  hasStroke: boolean;
  strokeType?: string | null;
  comparisonImage?: string; // Base64 data URL
  annotatedImage?: string; // Base64 data URL
};

export async function predictWithBackend(file: File): Promise<PredictionResult> {
  const baseUrl = (import.meta.env.VITE_INFERENCE_API_URL as string | undefined)?.trim();
  if (!baseUrl) {
    throw new Error('Backend inference is not configured. Missing VITE_INFERENCE_API_URL.');
  }

  const form = new FormData();
  form.append('file', file);

  // Try visualized endpoint first, fallback to standard if not available
  let endpoint = '/predict-visualized';
  let res = await fetch(`${baseUrl.replace(/\/$/, '')}${endpoint}`, {
    method: 'POST',
    body: form
  });

  // Fallback to standard endpoint if visualized not available
  if (!res.ok && res.status === 404) {
    endpoint = '/predict';
    form.append('file', file); // Re-append since FormData was consumed
    res = await fetch(`${baseUrl.replace(/\/$/, '')}${endpoint}`, {
      method: 'POST',
      body: form
    });
  }

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Backend error (${res.status})`);
  }

  const data = (await res.json()) as ApiResponse;

  const hasStroke = Boolean(data.hasStroke);
  const strokeType = hasStroke ? (data.strokeType ?? `Model: ${data.label}`) : undefined;

  return {
    hasStroke,
    confidence: Math.max(0, Math.min(100, data.confidence * 100)),
    strokeType,
    accuracy: 0,
    detectedAbnormalities: [
      `Backend label: ${data.label}`,
      'Inference: FastAPI (PyTorch)',
      data.comparisonImage ? 'Grad-CAM visualization available' : ''
    ].filter(Boolean),
    comparisonImage: data.comparisonImage,
    annotatedImage: data.annotatedImage,
  };
}
