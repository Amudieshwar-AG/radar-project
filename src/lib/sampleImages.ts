export interface SampleImage {
  id: string;
  name: string;
  description: string;
  url: string;
  expectedResult: 'stroke' | 'no-stroke';
}

export const sampleImages: SampleImage[] = [
  {
    id: 'normal-brain-1',
    name: 'Normal Brain Scan',
    description: 'Healthy brain CT scan - no stroke detected',
    url: 'https://images.unsplash.com/photo-1559757175-0eb30cd8c063?w=800&auto=format&fit=crop',
    expectedResult: 'no-stroke'
  },
  {
    id: 'stroke-ischemic-1',
    name: 'Ischemic Stroke Sample',
    description: 'Brain scan showing signs of ischemic stroke',
    url: 'https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=800&auto=format&fit=crop',
    expectedResult: 'stroke'
  },
  {
    id: 'brain-ct-1',
    name: 'Brain CT Scan',
    description: 'Standard brain CT scan for analysis',
    url: 'https://images.unsplash.com/photo-1530026405186-ed1f139313f8?w=800&auto=format&fit=crop',
    expectedResult: 'no-stroke'
  },
  {
    id: 'ct-scan-1',
    name: 'CT Brain Scan',
    description: 'CT scan of brain for stroke detection',
    url: 'https://images.unsplash.com/photo-1516549655169-df83a0774514?w=800&auto=format&fit=crop',
    expectedResult: 'stroke'
  }
];

export const getSampleImageById = (id: string): SampleImage | undefined => {
  return sampleImages.find(img => img.id === id);
};
