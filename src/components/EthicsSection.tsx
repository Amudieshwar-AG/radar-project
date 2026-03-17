import { Shield, Lock, FileText, Eye } from 'lucide-react';

const ethicsPoints = [
  {
    icon: Shield,
    title: 'Data Privacy Protection',
    description: 'Your uploaded images are processed securely and never shared with third parties.',
  },
  {
    icon: Lock,
    title: 'Secure Processing',
    description: 'All data transfers are encrypted and images are automatically deleted after analysis.',
  },
  {
    icon: FileText,
    title: 'Research Purpose Only',
    description: 'This platform is designed for educational and research purposes, not clinical diagnosis.',
  },
  {
    icon: Eye,
    title: 'Transparent Practices',
    description: 'We maintain clear communication about how your data is used and protected.',
  },
];

const EthicsSection = () => {
  return (
    <section id="about" className="py-20 md:py-32 bg-background">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-accent/10 text-accent mb-6">
            <Shield className="w-4 h-4" />
            <span className="text-sm font-semibold">Your Trust Matters</span>
          </div>
          <h2 className="section-title">Ethics & Data Safety</h2>
          <p className="section-subtitle">
            We are committed to maintaining the highest standards of data privacy and ethical practices.
          </p>
        </div>

        {/* Ethics Grid */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto">
          {ethicsPoints.map((point, index) => (
            <div
              key={point.title}
              className="medical-card text-center group"
              style={{ animationDelay: `${index * 0.1}s` }}
            >
              <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mx-auto mb-4 group-hover:bg-primary/20 transition-colors">
                <point.icon className="w-8 h-8 text-primary" />
              </div>
              <h3 className="text-lg font-semibold text-foreground mb-2">{point.title}</h3>
              <p className="text-sm text-muted-foreground">{point.description}</p>
            </div>
          ))}
        </div>

        {/* Commitment Statement */}
        <div className="mt-16 max-w-3xl mx-auto">
          <div className="p-8 bg-secondary rounded-2xl border border-border text-center">
            <div className="w-16 h-16 rounded-full bg-accent/10 flex items-center justify-center mx-auto mb-6">
              <Lock className="w-8 h-8 text-accent" />
            </div>
            <h3 className="text-xl font-bold text-foreground mb-4">Our Commitment to You</h3>
            <p className="text-muted-foreground leading-relaxed">
              This platform was developed with a focus on accessibility and education in brain stroke awareness. 
              We believe that understanding stroke symptoms and the role of medical imaging can save lives. 
              Your privacy and trust are paramount to our mission of advancing healthcare awareness.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};

export default EthicsSection;
