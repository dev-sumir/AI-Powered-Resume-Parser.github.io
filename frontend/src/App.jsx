import { useState } from 'react'
import Header from './components/Header'
import Hero from './components/Hero'
import AnalyzeSection from './components/AnalyzeSection'
import RankSection from './components/RankSection'
import MetricsSection from './components/MetricsSection'
import Footer from './components/Footer'

export default function App() {
  const [activeTab, setActiveTab] = useState('analyze')

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Header activeTab={activeTab} setActiveTab={setActiveTab} />
      <main style={{ flex: 1 }}>
        <Hero />
        <AnalyzeSection />
        <RankSection />
        <MetricsSection />
      </main>
      <Footer />
    </div>
  )
}
