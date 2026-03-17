import { Brain, Zap, AlertTriangle, Clock, HeartPulse, Scan } from 'lucide-react';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';

const strokeTypes = [
  {
    title: 'Ischemic Stroke',
    description: 'Caused by a blocked artery in the brain, accounting for about 87% of all strokes.',
    icon: Zap,
  },
  {
    title: 'Hemorrhagic Stroke',
    description: 'Occurs when a blood vessel in the brain ruptures, causing bleeding in the brain.',
    icon: AlertTriangle,
  },
  {
    title: 'Transient Ischemic Attack (TIA)',
    description: 'A temporary blockage of blood flow to the brain, often called a "mini-stroke."',
    icon: Clock,
  },
];

const symptoms = [
  'Sudden numbness or weakness in face, arm, or leg',
  'Confusion or difficulty speaking and understanding',
  'Trouble seeing in one or both eyes',
  'Difficulty walking, dizziness, or loss of balance',
  'Severe headache with no known cause',
];

const AwarenessSection = () => {
  return (
    <section id="awareness" className="py-20 md:py-32 bg-background">
      <div className="container mx-auto px-4">
        {/* Section Header */}
        <div className="text-center mb-16">
          <h2 className="section-title">Understanding Brain Stroke</h2>
          <p className="section-subtitle">
            Learn about the types, symptoms, and importance of early detection in brain stroke cases.
          </p>
        </div>

        <div className="max-w-6xl mx-auto">
          {/* What is Stroke */}
          <div className="medical-card mb-8 flex flex-col md:flex-row items-center gap-8">
            <div className="w-20 h-20 md:w-24 md:h-24 rounded-2xl bg-primary/10 flex items-center justify-center flex-shrink-0">
              <Brain className="w-10 h-10 md:w-12 md:h-12 text-primary" />
            </div>
            <div>
              <h3 className="text-2xl font-bold text-foreground mb-3">What is a Brain Stroke?</h3>
              <p className="text-muted-foreground leading-relaxed">
                A brain stroke occurs when blood flow to a part of the brain is interrupted or reduced, 
                preventing brain tissue from getting oxygen and nutrients. Brain cells begin to die within 
                minutes, making stroke a medical emergency that requires immediate attention.
              </p>
            </div>
          </div>

          {/* Types of Stroke */}
          <div className="mb-12">
            <h3 className="text-2xl font-bold text-foreground mb-6 text-center">Types of Stroke</h3>
            <div className="grid md:grid-cols-3 gap-6">
              {strokeTypes.map((type, index) => (
                <div 
                  key={type.title}
                  className="medical-card text-center"
                  style={{ animationDelay: `${index * 0.1}s` }}
                >
                  <div className="w-16 h-16 rounded-full bg-accent/10 flex items-center justify-center mx-auto mb-4">
                    <type.icon className="w-8 h-8 text-accent" />
                  </div>
                  <h4 className="text-lg font-semibold text-foreground mb-2">{type.title}</h4>
                  <p className="text-sm text-muted-foreground">{type.description}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Symptoms & Detection */}
          <div className="grid md:grid-cols-2 gap-8">
            {/* Common Symptoms */}
            <div className="medical-card">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-12 h-12 rounded-xl bg-emergency/10 flex items-center justify-center">
                  <HeartPulse className="w-6 h-6 text-emergency" />
                </div>
                <h3 className="text-xl font-bold text-foreground">Common Symptoms</h3>
              </div>
              <ul className="space-y-3">
                {symptoms.map((symptom, index) => (
                  <li key={index} className="flex items-start gap-3">
                    <div className="w-1.5 h-1.5 rounded-full bg-emergency mt-2 flex-shrink-0" />
                    <span className="text-muted-foreground">{symptom}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Early Detection */}
            <div className="medical-card">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-12 h-12 rounded-xl bg-accent/10 flex items-center justify-center">
                  <Scan className="w-6 h-6 text-accent" />
                </div>
                <h3 className="text-xl font-bold text-foreground">Importance of Early Detection</h3>
              </div>
              <Accordion type="single" collapsible className="w-full">
                <AccordionItem value="item-1">
                  <AccordionTrigger className="text-foreground hover:no-underline">
                    Why is early detection crucial?
                  </AccordionTrigger>
                  <AccordionContent className="text-muted-foreground">
                    Every minute counts during a stroke. Faster treatment reduces brain damage, 
                    improves survival rates, and leads to better recovery outcomes.
                  </AccordionContent>
                </AccordionItem>
                <AccordionItem value="item-2">
                  <AccordionTrigger className="text-foreground hover:no-underline">
                    How do CT scans help detect stroke?
                  </AccordionTrigger>
                  <AccordionContent className="text-muted-foreground">
                    CT scans are a key diagnostic tool that helps identify the type 
                    of stroke, locate the affected brain area, and guide treatment decisions. This tool currently supports CT scans only.
                  </AccordionContent>
                </AccordionItem>
                <AccordionItem value="item-3">
                  <AccordionTrigger className="text-foreground hover:no-underline">
                    What treatment options exist?
                  </AccordionTrigger>
                  <AccordionContent className="text-muted-foreground">
                    Treatment depends on the stroke type and may include clot-dissolving medications, 
                    mechanical thrombectomy, surgery, or rehabilitation therapy.
                  </AccordionContent>
                </AccordionItem>
              </Accordion>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default AwarenessSection;
