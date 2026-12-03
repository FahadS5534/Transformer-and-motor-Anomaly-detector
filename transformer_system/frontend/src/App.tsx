import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { ReplayProvider } from './context/ReplayContext';
import { MotorProvider } from './context/MotorContext';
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
import { MotorDashboardPage } from './modules/motor/MotorDashboardPage';
import { MotorLivePage } from './modules/motor/MotorLivePage';
import { MotorHealthPage } from './modules/motor/MotorHealthPage';
import { MotorRulesPage } from './modules/motor/MotorRulesPage';
import { MotorAlertsPage } from './modules/motor/MotorAlertsPage';
import { MotorSimulationPage } from './modules/motor/MotorSimulationPage';
import { MotorReplayPage } from './modules/motor/MotorReplayPage';
import { MotorHistoryPage } from './modules/motor/MotorHistoryPage';
import { DeviceManagementPage } from './modules/motor/DeviceManagementPage';

export default function App() {
  return (
    <BrowserRouter>
      <ReplayProvider>
        <MotorProvider>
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

              <Route path="/motor" element={<MotorDashboardPage />} />
              <Route path="/motor/live" element={<MotorLivePage />} />
              <Route path="/motor/health" element={<MotorHealthPage />} />
              <Route path="/motor/rules" element={<MotorRulesPage />} />
              <Route path="/motor/alerts" element={<MotorAlertsPage />} />
              <Route path="/motor/simulation" element={<MotorSimulationPage />} />
              <Route path="/motor/replay" element={<MotorReplayPage />} />
              <Route path="/motor/history" element={<MotorHistoryPage />} />
              <Route path="/system/devices" element={<DeviceManagementPage />} />
            </Routes>
          </Layout>
        </MotorProvider>
      </ReplayProvider>
    </BrowserRouter>
  );
}
