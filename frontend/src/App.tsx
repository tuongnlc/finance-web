import { Navigate, Route, Routes } from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import ChatbotPage from './pages/ChatbotPage'
import MarketNewsPage from './pages/MarketNewsPage'

function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route index element={<Navigate to="/chatbot" replace />} />
        <Route path="/chatbot" element={<ChatbotPage />} />
        <Route path="/tin-tuc" element={<MarketNewsPage />} />
      </Route>
    </Routes>
  )
}

export default App
