import { collection, addDoc, getDocs, query, where, orderBy, Timestamp } from 'firebase/firestore';
import { ref, uploadBytes, getDownloadURL } from 'firebase/storage';
import { db, storage } from './firebase';
import type { PredictionResult } from './strokeModel';

export interface ScanRecord {
  id?: string;
  fileName: string;
  imageUrl: string;
  uploadedAt: Date;
  analysisResult: PredictionResult;
  userId?: string;
}

// Upload image to Firebase Storage
export const uploadScanImage = async (file: File): Promise<string> => {
  try {
    const timestamp = Date.now();
    const fileName = `scans/${timestamp}_${file.name}`;
    const storageRef = ref(storage, fileName);
    
    await uploadBytes(storageRef, file);
    const downloadURL = await getDownloadURL(storageRef);
    
    return downloadURL;
  } catch (error) {
    console.error('Error uploading image:', error);
    throw new Error('Failed to upload image to storage');
  }
};

// Save scan analysis to Firestore
export const saveScanAnalysis = async (
  fileName: string,
  imageUrl: string,
  analysisResult: PredictionResult,
  userId?: string
): Promise<string> => {
  try {
    const scanData: Omit<ScanRecord, 'id'> = {
      fileName,
      imageUrl,
      uploadedAt: new Date(),
      analysisResult,
      userId: userId || 'anonymous'
    };

    const docRef = await addDoc(collection(db, 'scans'), {
      ...scanData,
      uploadedAt: Timestamp.fromDate(scanData.uploadedAt)
    });

    console.log('Scan analysis saved with ID:', docRef.id);
    return docRef.id;
  } catch (error) {
    console.error('Error saving scan analysis:', error);
    throw new Error('Failed to save scan analysis');
  }
};

// Get all scan records
export const getAllScans = async (): Promise<ScanRecord[]> => {
  try {
    const scansCollection = collection(db, 'scans');
    const q = query(scansCollection, orderBy('uploadedAt', 'desc'));
    const querySnapshot = await getDocs(q);
    
    return querySnapshot.docs.map(doc => ({
      id: doc.id,
      ...doc.data(),
      uploadedAt: doc.data().uploadedAt.toDate()
    })) as ScanRecord[];
  } catch (error) {
    console.error('Error fetching scans:', error);
    throw new Error('Failed to fetch scan records');
  }
};

// Get scans by user ID
export const getUserScans = async (userId: string): Promise<ScanRecord[]> => {
  try {
    const scansCollection = collection(db, 'scans');
    const q = query(
      scansCollection,
      where('userId', '==', userId),
      orderBy('uploadedAt', 'desc')
    );
    const querySnapshot = await getDocs(q);
    
    return querySnapshot.docs.map(doc => ({
      id: doc.id,
      ...doc.data(),
      uploadedAt: doc.data().uploadedAt.toDate()
    })) as ScanRecord[];
  } catch (error) {
    console.error('Error fetching user scans:', error);
    throw new Error('Failed to fetch user scan records');
  }
};

// Get statistics from all scans
export const getScanStatistics = async () => {
  try {
    const scans = await getAllScans();
    
    const totalScans = scans.length;
    const strokeDetected = scans.filter(scan => scan.analysisResult.hasStroke).length;
    const noStrokeDetected = totalScans - strokeDetected;
    const averageConfidence = scans.reduce((sum, scan) => 
      sum + scan.analysisResult.confidence, 0) / totalScans || 0;

    return {
      totalScans,
      strokeDetected,
      noStrokeDetected,
      averageConfidence: averageConfidence.toFixed(2),
      strokePercentage: ((strokeDetected / totalScans) * 100).toFixed(1)
    };
  } catch (error) {
    console.error('Error fetching statistics:', error);
    return {
      totalScans: 0,
      strokeDetected: 0,
      noStrokeDetected: 0,
      averageConfidence: '0',
      strokePercentage: '0'
    };
  }
};
