import { Brain, Mail, ExternalLink } from 'lucide-react';

const Footer = () => {
  const currentYear = new Date().getFullYear();

  const quickLinks = [
    { href: '#home', label: 'Home' },
    { href: '#upload', label: 'Upload' },
    { href: '#awareness', label: 'Stroke Awareness' },
    { href: '#about', label: 'About' },
  ];

  const scrollToSection = (href: string) => {
    const element = document.querySelector(href);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <footer className="bg-primary text-primary-foreground">
      <div className="container mx-auto px-4">
        {/* Main Footer */}
        <div className="py-12 md:py-16 grid md:grid-cols-2 lg:grid-cols-4 gap-8">
          {/* Brand */}
          <div className="lg:col-span-2">
            <a href="#home" className="flex items-center gap-2 mb-4">
              <div className="w-10 h-10 rounded-xl bg-accent flex items-center justify-center">
                <Brain className="w-6 h-6 text-accent-foreground" />
              </div>
              <span className="font-bold text-lg">
                BrainStroke<span className="text-accent">Detect</span>
              </span>
            </a>
            <p className="text-primary-foreground/70 max-w-md mb-6">
              An academic and research project focused on brain stroke detection and public awareness. 
              Empowering healthcare through accessible medical imaging analysis and education.
            </p>
            <div className="flex items-center gap-2 text-primary-foreground/70">
              <Mail className="w-4 h-4" />
              <span className="text-sm">research@brainstrokedetect.edu</span>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="font-semibold text-lg mb-4">Quick Links</h4>
            <ul className="space-y-3">
              {quickLinks.map((link) => (
                <li key={link.href}>
                  <a
                    href={link.href}
                    onClick={(e) => { e.preventDefault(); scrollToSection(link.href); }}
                    className="text-primary-foreground/70 hover:text-primary-foreground transition-colors"
                  >
                    {link.label}
                  </a>
                </li>
              ))}
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h4 className="font-semibold text-lg mb-4">Resources</h4>
            <ul className="space-y-3">
              <li>
                <a 
                  href="https://www.stroke.org" 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="text-primary-foreground/70 hover:text-primary-foreground transition-colors inline-flex items-center gap-1"
                >
                  American Stroke Association
                  <ExternalLink className="w-3 h-3" />
                </a>
              </li>
              <li>
                <a 
                  href="https://www.who.int/health-topics/stroke" 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="text-primary-foreground/70 hover:text-primary-foreground transition-colors inline-flex items-center gap-1"
                >
                  WHO - Stroke Information
                  <ExternalLink className="w-3 h-3" />
                </a>
              </li>
              <li>
                <a 
                  href="https://www.ninds.nih.gov" 
                  target="_blank" 
                  rel="noopener noreferrer"
                  className="text-primary-foreground/70 hover:text-primary-foreground transition-colors inline-flex items-center gap-1"
                >
                  NIH - Neurological Disorders
                  <ExternalLink className="w-3 h-3" />
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* Disclaimer */}
        <div className="py-6 border-t border-primary-foreground/10">
          <p className="text-sm text-primary-foreground/60 text-center max-w-3xl mx-auto">
            <strong>Medical Disclaimer:</strong> This platform is intended for educational and research purposes only. 
            It is not a substitute for professional medical advice, diagnosis, or treatment. 
            Always consult with qualified healthcare providers for medical concerns.
          </p>
        </div>

        {/* Copyright */}
        <div className="py-6 border-t border-primary-foreground/10">
          <p className="text-sm text-primary-foreground/60 text-center">
            © {currentYear} Brain Stroke Detection Project. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
