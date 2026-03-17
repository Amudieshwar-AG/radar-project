import { Smile, Hand, MessageCircle, Clock } from 'lucide-react';

const fastSteps = [
  {
    letter: 'F',
    title: 'Face Drooping',
    description: 'Does one side of the face droop or is it numb? Ask the person to smile.',
    icon: Smile,
    color: 'bg-emergency/10 border-emergency/30 text-emergency',
  },
  {
    letter: 'A',
    title: 'Arm Weakness',
    description: 'Is one arm weak or numb? Ask the person to raise both arms.',
    icon: Hand,
    color: 'bg-accent/10 border-accent/30 text-accent',
  },
  {
    letter: 'S',
    title: 'Speech Difficulty',
    description: 'Is speech slurred? Is the person unable to speak or hard to understand?',
    icon: MessageCircle,
    color: 'bg-primary/10 border-primary/30 text-primary',
  },
  {
    letter: 'T',
    title: 'Time to Act',
    description: 'If someone shows any of these symptoms, call emergency services immediately.',
    icon: Clock,
    color: 'bg-emergency/10 border-emergency/30 text-emergency',
  },
];

const FASTSection = () => {
  return (
    <section className="py-20 md:py-32 bg-primary relative overflow-hidden">
      {/* Background Pattern */}
      <div className="absolute inset-0 opacity-5">
        <div className="absolute top-10 left-10 w-40 h-40 rounded-full border-2 border-primary-foreground" />
        <div className="absolute bottom-10 right-10 w-60 h-60 rounded-full border-2 border-primary-foreground" />
        <div className="absolute top-1/2 left-1/3 w-20 h-20 rounded-full border-2 border-primary-foreground" />
      </div>

      <div className="container mx-auto px-4 relative z-10">
        {/* Section Header */}
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-emergency/20 text-emergency-foreground mb-6">
            <Clock className="w-4 h-4" />
            <span className="text-sm font-semibold">Act FAST - Every Second Counts</span>
          </div>
          <h2 className="text-3xl md:text-4xl lg:text-5xl font-bold text-primary-foreground mb-4">
            Recognize a Stroke with <span className="text-accent">F.A.S.T.</span>
          </h2>
          <p className="text-lg text-primary-foreground/80 max-w-2xl mx-auto">
            Remember this simple acronym to identify stroke symptoms and save lives.
          </p>
        </div>

        {/* FAST Cards */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto">
          {fastSteps.map((step, index) => (
            <div
              key={step.letter}
              className={`fast-card ${step.color} bg-card hover:scale-105 transition-all duration-300`}
              style={{ animationDelay: `${index * 0.1}s` }}
            >
              <div className="text-5xl md:text-6xl font-bold mb-4 opacity-20">
                {step.letter}
              </div>
              <div className="w-14 h-14 rounded-full bg-background flex items-center justify-center mx-auto mb-4 shadow-md">
                <step.icon className="w-7 h-7" />
              </div>
              <h3 className="text-lg font-bold text-foreground mb-2">{step.title}</h3>
              <p className="text-sm text-muted-foreground">{step.description}</p>
            </div>
          ))}
        </div>

        {/* Emergency Notice */}
        <div className="mt-12 text-center">
          <div className="inline-flex items-center gap-3 px-6 py-4 bg-emergency/20 rounded-2xl border border-emergency/30">
            <div className="w-3 h-3 rounded-full bg-emergency animate-pulse" />
            <p className="text-primary-foreground font-medium">
              <span className="font-bold">Time is critical!</span> Call emergency services immediately if you observe any symptoms.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};

export default FASTSection;
