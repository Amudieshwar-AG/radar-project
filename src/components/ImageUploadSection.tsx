import { useState, useCallback } from 'react';
import { Upload, Image, X, AlertCircle, FileImage, CheckCircle2, Brain, TrendingUp, Sparkles, Database } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { strokeModel, type PredictionResult } from '@/lib/strokeModel';
import { predictWithBackend } from '@/lib/inferenceApi';
import { sampleImages } from '@/lib/sampleImages';
import { uploadScanImage, saveScanAnalysis } from '@/lib/firebaseService';

const ImageUploadSection = () => {
  const [isDragging, setIsDragging] = useState(false);
  const [uploadedImage, setUploadedImage] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string>('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [predictionResult, setPredictionResult] = useState<PredictionResult | null>(null);
  const [showSampleImages, setShowSampleImages] = useState(false);
  const [currentFile, setCurrentFile] = useState<File | null>(null);
  const [isSavingToDb, setIsSavingToDb] = useState(false);
  const [savedToDb, setSavedToDb] = useState(false);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const simulateUpload = () => {
    setIsUploading(true);
    setUploadProgress(0);
    
    const interval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 100) {
          clearInterval(interval);
          setIsUploading(false);
          return 100;
        }
        return prev + 10;
      });
    }, 150);
  };

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) {
      processFile(file);
    }
  }, []);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  const processFile = (file: File) => {
    setFileName(file.name);
    setCurrentFile(file);
    simulateUpload();
    
    const reader = new FileReader();
    reader.onload = (e) => {
      setUploadedImage(e.target?.result as string);
    };
    reader.readAsDataURL(file);
  };

  const removeImage = () => {
    setUploadedImage(null);
    setFileName('');
    setUploadProgress(0);
    setPredictionResult(null);
    setCurrentFile(null);
    setSavedToDb(false);
  };

  const analyzeImage = async () => {
    if (!uploadedImage) return;

    setIsAnalyzing(true);
    setPredictionResult(null);

    try {
      const backendUrl = (import.meta.env.VITE_INFERENCE_API_URL as string | undefined)?.trim();

      // Always validate input (even when using backend) to reject obvious non-medical photos.
      const validation = await strokeModel.validateMedicalImage(uploadedImage);
      if (!validation.isValid) {
        throw new Error(validation.reason || 'Invalid medical image');
      }

      const baseUrl = backendUrl?.trim();

      const imageUrlToFile = async (imageUrl: string, name: string): Promise<File> => {
        const res = await fetch(imageUrl);
        const blob = await res.blob();
        const type = blob.type || 'image/png';
        return new File([blob], name, { type });
      };

      let result: PredictionResult;
      if (baseUrl) {
        // Use backend if configured.
        if (currentFile) {
          result = await predictWithBackend(currentFile);
        } else {
          // Sample images are URLs (no File). Convert to File so backend is still used.
          try {
            const derivedFile = await imageUrlToFile(uploadedImage, fileName || 'scan.png');
            result = await predictWithBackend(derivedFile);
          } catch {
            // If fetching the URL is blocked (CORS), fall back to in-browser prototype.
            result = await strokeModel.predict(uploadedImage);
          }
        }
      } else {
        // No backend configured -> prototype
        result = await strokeModel.predict(uploadedImage);
      }

      setPredictionResult(result);
    } catch (error) {
      console.error('Analysis error:', error);
      const errorMessage = error instanceof Error ? error.message : 'Failed to analyze the image. Please try again.';
      
      // Show user-friendly error
      if (errorMessage.includes('photo') || errorMessage.includes('color') || errorMessage.includes('bright')) {
        alert('⚠️ Invalid Image Type\n\n' + errorMessage + '\n\nPlease upload:\n• CT brain scans only\n• Grayscale medical images only\n• Note: MRI not yet supported');
      } else if (errorMessage.includes('VITE_INFERENCE_API_URL')) {
        alert('⚠️ Backend inference not configured\n\nSet VITE_INFERENCE_API_URL in .env and restart npm run dev.');
      } else {
        alert(errorMessage);
      }
    } finally {
      setIsAnalyzing(false);
    }
  };

  const saveToDatabase = async () => {
    if (!predictionResult || !uploadedImage || !fileName) {
      alert('Please analyze the image first');
      return;
    }

    setIsSavingToDb(true);
    
    try {
      let imageUrl = uploadedImage;
      
      // If it's a file (not a sample image URL), upload to Firebase Storage
      if (currentFile) {
        imageUrl = await uploadScanImage(currentFile);
      }
      
      // Save analysis results to Firestore
      await saveScanAnalysis(fileName, imageUrl, predictionResult);
      
      setSavedToDb(true);
      alert('Analysis results saved to database successfully!');
    } catch (error) {
      console.error('Database save error:', error);
      alert('Failed to save to database. Please check your Firebase configuration.');
    } finally {
      setIsSavingToDb(false);
    }
  };

  const loadSampleImage = (imageUrl: string, imageName: string) => {
    setFileName(imageName);
    setUploadedImage(imageUrl);
    setPredictionResult(null);
    setShowSampleImages(false);
    setCurrentFile(null);
    setSavedToDb(false);
    simulateUpload();
  };

  return (
    <section id="upload" className="py-20 md:py-32 bg-secondary/50">
      <div className="container mx-auto px-4">
        <div className="max-w-4xl mx-auto">
          {/* Section Header */}
          <div className="text-center mb-12">
            <h2 className="section-title">Upload Brain Scan</h2>
            <p className="section-subtitle">
              Upload CT brain scan images for stroke analysis and research purposes.
              <span className="block text-sm text-orange-600 dark:text-orange-400 font-medium mt-1">Only CT scans supported — MRI not yet trained.</span>
            </p>
          </div>

          {/* Upload Card */}
          <div className="medical-card bg-card">
            {!uploadedImage ? (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={`upload-zone flex flex-col items-center justify-center min-h-[300px] ${
                  isDragging ? 'dragging' : ''
                }`}
              >
                <div className="w-20 h-20 rounded-full bg-accent/10 flex items-center justify-center mb-6">
                  <FileImage className="w-10 h-10 text-accent" />
                </div>
                
                <h3 className="text-xl font-semibold text-foreground mb-2">
                  Drag & Drop your brain scan image
                </h3>
                <p className="text-muted-foreground mb-2">
                  or click to browse files
                </p>
                <p className="text-sm text-orange-600 dark:text-orange-400 mb-6 font-medium">
                  ⚠️ Only upload CT brain scans (grayscale). MRI not yet supported.
                </p>
                
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.bmp,.webp,.tif,.tiff"
                  onChange={handleFileSelect}
                  className="hidden"
                  id="file-upload"
                />
                <label htmlFor="file-upload">
                  <Button asChild className="bg-primary hover:bg-primary/90 cursor-pointer">
                    <span>
                      <Upload className="w-4 h-4 mr-2" />
                      Browse CT Scans
                    </span>
                  </Button>
                </label>
                
                <div className="text-sm text-muted-foreground mt-4 mb-2">
                  Supported formats: JPG, JPEG, PNG, BMP, WebP, TIFF
                </div>
                <div className="text-xs text-orange-600 dark:text-orange-400 mt-2">
                  Regular photos will be rejected. Upload medical scans only.
                </div>

                {/* Sample Images Button */}
                <Button
                  variant="outline"
                  onClick={() => setShowSampleImages(!showSampleImages)}
                  className="mt-4"
                >
                  <Sparkles className="w-4 h-4 mr-2" />
                  {showSampleImages ? 'Hide' : 'Try'} Sample Images
                </Button>

                {/* Sample Images Grid */}
                {showSampleImages && (
                  <div className="mt-6 pt-6 border-t border-border">
                    <h4 className="text-sm font-medium text-foreground mb-4">Select a sample brain scan:</h4>
                    <div className="grid grid-cols-2 gap-4">
                      {sampleImages.map((sample) => (
                        <button
                          key={sample.id}
                          onClick={() => loadSampleImage(sample.url, sample.name)}
                          className="group relative overflow-hidden rounded-lg border-2 border-border hover:border-accent transition-all hover:shadow-lg"
                        >
                          <div className="aspect-video bg-secondary">
                            <img
                              src={sample.url}
                              alt={sample.name}
                              className="w-full h-full object-cover opacity-80 group-hover:opacity-100 transition-opacity"
                            />
                          </div>
                          <div className="p-3 bg-card">
                            <p className="text-sm font-medium text-foreground truncate">{sample.name}</p>
                            <p className="text-xs text-muted-foreground truncate">{sample.description}</p>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-6">
                {/* Image Preview */}
                <div className="relative">
                  <div className="aspect-video rounded-xl overflow-hidden bg-secondary flex items-center justify-center">
                    <img
                      src={uploadedImage}
                      alt="Uploaded brain scan"
                      className="max-w-full max-h-full object-contain"
                    />
                  </div>
                  <button
                    onClick={removeImage}
                    className="absolute top-3 right-3 w-10 h-10 rounded-full bg-destructive text-destructive-foreground flex items-center justify-center hover:bg-destructive/90 transition-colors shadow-lg"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                {/* File Info & Progress */}
                <div className="flex items-center gap-4 p-4 bg-secondary rounded-xl">
                  <div className="w-12 h-12 rounded-lg bg-accent/10 flex items-center justify-center flex-shrink-0">
                    <Image className="w-6 h-6 text-accent" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-foreground truncate">{fileName}</p>
                    {isUploading ? (
                      <div className="mt-2">
                        <Progress value={uploadProgress} className="h-2" />
                        <p className="text-xs text-muted-foreground mt-1">
                          Uploading... {uploadProgress}%
                        </p>
                      </div>
                    ) : (
                      <div className="flex items-center gap-1 text-sm text-accent mt-1">
                        <CheckCircle2 className="w-4 h-4" />
                        <span>Upload complete</span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Actions */}
                <div className="flex flex-col sm:flex-row gap-3">
                  <Button 
                    onClick={analyzeImage}
                    disabled={isAnalyzing}
                    className="flex-1 bg-accent hover:bg-accent/90"
                  >
                    {isAnalyzing ? (
                      <>
                        <Brain className="w-4 h-4 mr-2 animate-pulse" />
                        Analyzing scan...
                      </>
                    ) : (
                      <>
                        <Brain className="w-4 h-4 mr-2" />
                        Analyze Scan
                      </>
                    )}
                  </Button>
                  <Button variant="outline" onClick={removeImage} className="flex-1">
                    Upload Different Image
                  </Button>
                </div>

                {/* Save to Database Button */}
                {predictionResult && (
                  <Button
                    onClick={saveToDatabase}
                    disabled={isSavingToDb || savedToDb}
                    variant="default"
                    className="w-full bg-primary hover:bg-primary/90"
                  >
                    {isSavingToDb ? (
                      <>
                        <Database className="w-4 h-4 mr-2 animate-pulse" />
                        Saving to Database...
                      </>
                    ) : savedToDb ? (
                      <>
                        <CheckCircle2 className="w-4 h-4 mr-2" />
                        Saved to Database
                      </>
                    ) : (
                      <>
                        <Database className="w-4 h-4 mr-2" />
                        Save Results to Database
                      </>
                    )}
                  </Button>
                )}

                {/* Prediction Results */}
                {predictionResult && (
                  <div className="mt-6 space-y-6">
                    {/* Visualization - Uploaded vs Output (no text overlays) */}
                    {uploadedImage && predictionResult.annotatedImage && (
                      <div className="p-6 bg-gradient-to-br from-accent/5 to-primary/5 border-2 border-accent/30 rounded-xl">
                        <h3 className="text-lg font-semibold text-foreground mb-4 flex items-center gap-2">
                          <Brain className="w-5 h-5 text-accent" />
                          Uploaded vs Output
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                          <div className="rounded-lg overflow-hidden bg-secondary border border-border">
                            <img
                              src={uploadedImage}
                              alt="Uploaded CT scan"
                              className="w-full h-auto"
                            />
                          </div>
                          <div className="rounded-lg overflow-hidden bg-secondary border border-border">
                            <img
                              src={predictionResult.annotatedImage}
                              alt="Output image with circled region"
                              className="w-full h-auto"
                            />
                          </div>
                        </div>
                        <p className="text-sm text-muted-foreground mt-3 text-center">
                          Left: uploaded image. Right: output with circled area only.
                        </p>
                      </div>
                    )}

                    {/* Analysis Results Card */}
                    <div className="p-6 bg-gradient-to-br from-primary/5 to-accent/5 border-2 border-accent/20 rounded-xl">
                    <div className="flex items-center gap-3 mb-4">
                      <div className="w-12 h-12 rounded-full bg-accent flex items-center justify-center">
                        <Brain className="w-6 h-6 text-white" />
                      </div>
                      <div>
                        <h3 className="text-lg font-semibold text-foreground">Analysis Results</h3>
                        <p className="text-sm text-muted-foreground">Prototype: scan validation + feature analysis</p>
                      </div>
                    </div>

                    <div className="space-y-4">
                      {/* Prediction Status */}
                      <div className={`p-4 rounded-lg ${
                        predictionResult.hasStroke 
                          ? 'bg-destructive/10 border border-destructive/20' 
                          : 'bg-accent/10 border border-accent/20'
                      }`}>
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-foreground">Detection:</span>
                          <span className={`font-bold ${
                            predictionResult.hasStroke ? 'text-destructive' : 'text-accent'
                          }`}>
                            {predictionResult.hasStroke ? 'Stroke Detected' : 'No Stroke Detected'}
                          </span>
                        </div>
                        {predictionResult.strokeType && (
                          <div className="mt-2 text-sm text-muted-foreground">
                            Type: {predictionResult.strokeType}
                          </div>
                        )}
                      </div>

                      {/* Confidence Score */}
                      <div className="p-4 bg-card rounded-lg border border-border">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-medium text-foreground">Confidence Score:</span>
                          <span className="text-lg font-bold text-accent">
                            {predictionResult.confidence.toFixed(2)}%
                          </span>
                        </div>
                        <Progress value={predictionResult.confidence} className="h-2" />
                      </div>

                      {/* Model Accuracy */}
                      <div className="p-4 bg-card rounded-lg border border-border">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <TrendingUp className="w-4 h-4 text-accent" />
                            <span className="text-sm font-medium text-foreground">Model Accuracy:</span>
                          </div>
                          <span className="text-lg font-bold text-accent">
                            {predictionResult.accuracy > 0 ? `${predictionResult.accuracy.toFixed(1)}%` : 'N/A'}
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-2">
                          Accuracy reflects performance on the CT scan training dataset.
                        </p>
                      </div>

                      {/* Detected Abnormalities */}
                      {predictionResult.detectedAbnormalities && predictionResult.detectedAbnormalities.length > 0 && (
                        <div className="p-4 bg-card rounded-lg border border-border">
                          <h4 className="text-sm font-medium text-foreground mb-2">Detected Features:</h4>
                          <ul className="space-y-1">
                            {predictionResult.detectedAbnormalities.map((abnormality, index) => (
                              <li key={index} className="text-sm text-muted-foreground flex items-center gap-2">
                                <span className="w-1.5 h-1.5 rounded-full bg-accent" />
                                {abnormality}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Disclaimer */}
          <div className="mt-8 p-4 bg-emergency/10 border border-emergency/20 rounded-xl flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-emergency flex-shrink-0 mt-0.5" />
            <div>
              <p className="font-medium text-foreground mb-1">Important Disclaimer</p>
              <p className="text-sm text-muted-foreground">
                This tool is intended for educational and research purposes only and is not a medical diagnosis. 
                Always consult with qualified healthcare professionals for medical advice.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default ImageUploadSection;
