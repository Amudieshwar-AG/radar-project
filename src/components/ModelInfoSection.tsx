import { Brain, Cpu, Zap, Target } from 'lucide-react';

const ModelInfoSection = () => {
  return (
    <section className="py-20 bg-background">
      <div className="container mx-auto px-4">
        <div className="max-w-6xl mx-auto">
          {/* Section Header */}
          <div className="text-center mb-12">
            <h2 className="section-title">AI Model Details</h2>
            <p className="section-subtitle">
              Powered by EfficientNet-B0, a state-of-the-art Convolutional Neural Network
            </p>
          </div>

          {/* Model Cards */}
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {/* Architecture */}
            <div className="medical-card bg-card p-6 hover:shadow-xl transition-shadow">
              <div className="w-12 h-12 rounded-full bg-accent/10 flex items-center justify-center mb-4">
                <Brain className="w-6 h-6 text-accent" />
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Architecture</h3>
              <p className="text-3xl font-bold text-accent mb-2">EfficientNet-B0</p>
              <p className="text-sm text-muted-foreground">
                Custom-trained on brain CT scan datasets
              </p>
            </div>

            {/* Input Size */}
            <div className="medical-card bg-card p-6 hover:shadow-xl transition-shadow">
              <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center mb-4">
                <Target className="w-6 h-6 text-primary" />
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Input Size</h3>
              <p className="text-3xl font-bold text-primary mb-2">224x224</p>
              <p className="text-sm text-muted-foreground">
                Standardized image dimensions for optimal processing
              </p>
            </div>

            {/* Parameters */}
            <div className="medical-card bg-card p-6 hover:shadow-xl transition-shadow">
              <div className="w-12 h-12 rounded-full bg-accent/10 flex items-center justify-center mb-4">
                <Cpu className="w-6 h-6 text-accent" />
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Parameters</h3>
              <p className="text-3xl font-bold text-accent mb-2">5.3M</p>
              <p className="text-sm text-muted-foreground">
                Efficient model size for fast inference
              </p>
            </div>

            {/* Performance */}
            <div className="medical-card bg-card p-6 hover:shadow-xl transition-shadow">
              <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center mb-4">
                <Zap className="w-6 h-6 text-primary" />
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">Accuracy</h3>
              <p className="text-3xl font-bold text-primary mb-2">91.8%</p>
              <p className="text-sm text-muted-foreground">
                Validated on medical imaging datasets
              </p>
            </div>
          </div>

          {/* Technical Details */}
          <div className="mt-12 medical-card bg-gradient-to-br from-primary/5 to-accent/5 border-2 border-primary/20 p-8">
            <h3 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
              <Brain className="w-6 h-6 text-accent" />
              Technical Specifications
            </h3>
            <div className="grid md:grid-cols-2 gap-6">
              <div>
                <h4 className="font-medium text-foreground mb-2">Model Architecture</h4>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li>• EfficientNet-B0 deep learning backbone</li>
                  <li>• Trained exclusively on brain CT scan images</li>
                  <li>• Asymmetry detection algorithms</li>
                  <li>• Dark region identification (hemorrhage)</li>
                  <li>• Contrast variation analysis</li>
                </ul>
              </div>
              <div>
                <h4 className="font-medium text-foreground mb-2">Detection Capabilities</h4>
                <ul className="space-y-2 text-sm text-muted-foreground">
                  <li>• Ischemic stroke detection</li>
                  <li>• Hemorrhagic stroke indicators</li>
                  <li>• Brain asymmetry analysis</li>
                  <li>• Abnormality region mapping</li>
                  <li>• Confidence scoring system</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default ModelInfoSection;
