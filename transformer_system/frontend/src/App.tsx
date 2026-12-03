import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { ReplayProvider } from './context/ReplayContext';
import { Layout } from './components/Layout';
import { OverviewPage } from './pages/OverviewPage';
import { MonitoringPage } from './pages/MonitoringPage';
import { LaboratoryPage } from './pages/LaboratoryPage';
import { CustomSimulationPage } from './pages/CustomSimulationPage';
import { AIAnomalyPage } from './pages/AIAnomalyPage';
import { RulesPage } from './pages/RulesPage';
import { CombinedAlertsPage } from './pages/CombinedAlertsPage';
import { ReportsPage } from './pages/ReportsPage';
import { ConfigurationPage } from './pages/ConfigurationPage';

export default function App() {
  return (
    <BrowserRouter>
      <ReplayProvider>
        <Layout>
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/monitoring" element={<MonitoringPage />} />
            <Route path="/laboratory" element={<LaboratoryPage />} />
            <Route path="/custom-simulation" element={<CustomSimulationPage />} />
            <Route path="/ai-anomaly" element={<AIAnomalyPage />} />
            <Route path="/rules" element={<RulesPage />} />
            <Route path="/combined-alerts" element={<CombinedAlertsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/configuration" element={<ConfigurationPage />} />
          </Routes>
        </Layout>
      </ReplayProvider>
    </BrowserRouter>
  );
}
