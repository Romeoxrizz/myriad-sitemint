import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import Landing from './pages/Landing';
import Dashboard from './pages/Dashboard';
import NewAudit from './pages/NewAudit';
import ScanGate from './pages/ScanGate';
import LiveScan from './pages/LiveScan';
import Overview from './pages/Overview';
import CategoryPage from './pages/CategoryPage';
import IssueDetail from './pages/IssueDetail';
import Repair from './pages/Repair';
import History from './pages/History';
import ReportViewer from './pages/ReportViewer';
import Settings from './pages/Settings';
import Compare from './pages/Compare';
import NotFound from './pages/NotFound';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/app" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="new" element={<NewAudit />} />
        <Route path="history" element={<History />} />
        <Route path="settings" element={<Settings />} />
        <Route path="compare" element={<Compare />} />
        <Route path="scans/:id" element={<ScanGate />} />
        <Route path="scans/:id/live" element={<LiveScan />} />
        <Route path="scans/:id/overview" element={<Overview />} />
        <Route path="scans/:id/seo" element={<CategoryPage category="seo" />} />
        <Route path="scans/:id/performance" element={<CategoryPage category="performance" />} />
        <Route path="scans/:id/accessibility" element={<CategoryPage category="accessibility" />} />
        <Route path="scans/:id/security" element={<CategoryPage category="security" />} />
        <Route path="scans/:id/technical" element={<CategoryPage category="technical" />} />
        <Route path="scans/:id/issues/:issueId" element={<IssueDetail />} />
        <Route path="scans/:id/repair" element={<Repair />} />
        <Route path="scans/:id/report" element={<ReportViewer />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
