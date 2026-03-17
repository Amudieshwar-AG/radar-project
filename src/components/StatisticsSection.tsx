import { TrendingUp, Globe, Brain, Clock } from 'lucide-react';

const stats = [
  {
    icon: Globe,
    value: '15M',
    label: 'People suffer strokes worldwide annually',
    description: 'Making it a leading cause of disability',
  },
  {
    icon: Clock,
    value: '4.5h',
    label: 'Critical treatment window',
    description: 'For clot-dissolving medication effectiveness',
  },
  {
    icon: Brain,
    value: '80%',
    label: 'Strokes are preventable',
    description: 'With proper lifestyle and medical care',
  },
  {
    icon: TrendingUp,
    value: '3x',
    label: 'Better outcomes with early treatment',
    description: 'CT scans enable rapid stroke diagnosis',
  },
];

const StatisticsSection = () => {
  return (
    <section className="py-20 md:py-32 bg-secondary/50">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16">
          <h2 className="section-title">Stroke Facts & Statistics</h2>
          <p className="section-subtitle">
            Understanding the global impact of stroke and the importance of timely intervention.
          </p>
        </div>

        {/* Stats Grid */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto">
          {stats.map((stat, index) => (
            <div
              key={stat.label}
              className="stat-card group"
              style={{ animationDelay: `${index * 0.1}s` }}
            >
              <div className="w-14 h-14 rounded-xl bg-accent/10 flex items-center justify-center mx-auto mb-4 group-hover:bg-accent/20 transition-colors">
                <stat.icon className="w-7 h-7 text-accent" />
              </div>
              <div className="text-4xl md:text-5xl font-bold text-primary mb-2">
                {stat.value}
              </div>
              <p className="font-medium text-foreground mb-1">{stat.label}</p>
              <p className="text-sm text-muted-foreground">{stat.description}</p>
            </div>
          ))}
        </div>

        {/* Infographic Card */}
        <div className="mt-16 max-w-4xl mx-auto">
          <div className="medical-card bg-card">
            <div className="flex flex-col md:flex-row items-center gap-8">
              <div className="flex-shrink-0">
                <div className="w-24 h-24 rounded-full bg-primary/10 flex items-center justify-center">
                  <Brain className="w-12 h-12 text-primary" />
                </div>
              </div>
              <div className="text-center md:text-left">
                <h3 className="text-2xl font-bold text-foreground mb-3">
                  CT Scans: Key Diagnostic Tool
                </h3>
                <p className="text-muted-foreground leading-relaxed">
                  CT scans are essential for accurate stroke 
                  diagnosis. They help identify the type of stroke (ischemic or hemorrhagic), locate the 
                  affected area, and determine the best treatment approach. This AI model is trained exclusively 
                  on CT scan images — MRI support is not yet available.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default StatisticsSection;
