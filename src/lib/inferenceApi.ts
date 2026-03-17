import type { PredictionResult } from '@/lib/strokeModel';

type ApiResponse = {
  label: string;
  confidence: number; // 0..1
  hasStroke: boolean;
  strokeType?: string | null;
};

export async function predictWithBackend(file: File): Promise<PredictionResult> {
  const baseUrl = (import.meta.env.VITE_INFERENCE_API_URL as string | undefined)?.trim();
  if (!baseUrl) {
    throw new Error('Backend inference is not configured. Missing VITE_INFERENCE_API_URL.');
  }

  const form = new FormData();
  form.append('file', file);

  const res = await fetch(`${baseUrl.replace(/\/$/, '')}/predict`, {
    method: 'POST',
    body: form
  });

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
      'Inference: FastAPI (PyTorch)'
    ]
  };
}
