import Navbar from '@/components/Navbar';
import HeroSection from '@/components/HeroSection';
import ImageUploadSection from '@/components/ImageUploadSection';
import ModelInfoSection from '@/components/ModelInfoSection';
import AwarenessSection from '@/components/AwarenessSection';
import FASTSection from '@/components/FASTSection';
import StatisticsSection from '@/components/StatisticsSection';
import EthicsSection from '@/components/EthicsSection';
import Footer from '@/components/Footer';

const Index = () => {
  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      <main>
        <HeroSection />
        <ImageUploadSection />
        <ModelInfoSection />
        <AwarenessSection />
        <FASTSection />
        <StatisticsSection />
        <EthicsSection />
      </main>
      <Footer />
    </div>
  );
};

export default Index;
