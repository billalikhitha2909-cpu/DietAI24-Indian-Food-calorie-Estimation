import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'

import Dashboard from './pages/Dashboard'
import FoodRecognition from './pages/FoodRecognition'
import History from './pages/History'
import Profile from './pages/Profile'

import './App.css'

function Placeholder({ title }) {
  return (
    <div className="dashboard">
      <h1>{title}</h1>
      <p>This page will be developed next.</p>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <div className="app-container">
        <Navbar />

        <div className="app-body">
          <Sidebar />

          <main className="main-content">
            <Routes>
              <Route
                path="/"
                element={<Navigate to="/dashboard" replace />}
              />

              <Route
                path="/dashboard"
                element={<Dashboard />}
              />

              <Route
                path="/recognition"
                element={<FoodRecognition />}
              />

              <Route
                path="/history"
                element={<History />}
              />

              <Route
                path="/profile"
                element={<Profile />}
              />

              <Route
                path="/settings"
                element={<Placeholder title="Settings" />}
              />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  )
}

export default App