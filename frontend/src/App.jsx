import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/ui/Layout'
import Dashboard from './pages/Dashboard'
import PublicComplaint from './pages/PublicComplaint'
import Analytics from './pages/Analytics'
import Customer360 from './pages/Customer360'
import Regulatory from './pages/Regulatory'
import Customers from './pages/Customers'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public portal — no layout wrapper */}
        <Route path="/submit-complaint" element={<PublicComplaint />} />

        {/* Agent workspace — wrapped in Layout */}
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="customers" element={<Customers />} />
          <Route path="customers/:id" element={<Customer360 />} />
          <Route path="regulatory" element={<Regulatory />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
