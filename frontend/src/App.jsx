import { useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'

import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'
import Dashboard from './pages/Dashboard'
import FoodRecognition from './pages/FoodRecognition'
import History from './pages/History'
import Login from './pages/Login'
import Profile from './pages/Profile'
import { getUserProfile, logoutUser } from './services/api'

import './App.css'

function Placeholder({ title }) {
  return (
    <div className="dashboard">
      <h1>{title}</h1>
      <p>This page will be developed next.</p>
    </div>
  )
}

function AppRoutes() {
  const [authUser, setAuthUser] = useState(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [menuOpen, setMenuOpen] = useState(() =>
    window.matchMedia('(min-width: 769px)').matches,
  )
  const location = useLocation()
  const navigate = useNavigate()

  useEffect(() => {
    let active = true

    getUserProfile()
      .then((data) => {
        if (active) setAuthUser(data.user)
      })
      .catch(() => {
        if (active) setAuthUser(null)
      })
      .finally(() => {
        if (active) setAuthLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  function toggleMenu() {
    setMenuOpen((open) => !open)
  }

  function closeMenuAfterNavigation() {
    if (window.matchMedia('(max-width: 768px)').matches) {
      setMenuOpen(false)
    }
  }

  async function handleLogout() {
    try {
      await logoutUser()
    } catch {
      // Leave the authenticated area locally even if the server cannot be reached.
    } finally {
      setAuthUser(null)
      navigate('/login', { replace: true })
    }
  }

  if (authLoading) {
    return (
      <div className="auth-loading" role="status">
        <span className="auth-loading-mark">🥗</span>
        <span>Preparing your table...</span>
      </div>
    )
  }

  if (!authUser) {
    return (
      <Routes>
        <Route
          path="/login"
          element={(
            <Login
              onAuthenticated={setAuthUser}
              redirectTo={location.state?.from?.pathname}
            />
          )}
        />
        <Route
          path="*"
          element={<Navigate to="/login" replace state={{ from: location }} />}
        />
      </Routes>
    )
  }

  return (
    <div className={`app-container ${menuOpen ? 'menu-open' : 'menu-collapsed'}`}>
      <Navbar
        menuOpen={menuOpen}
        onToggleMenu={toggleMenu}
        userName={authUser.name}
      />

      <div className="app-body">
        <Sidebar
          onNavigate={closeMenuAfterNavigation}
          onLogout={handleLogout}
        />
        {menuOpen && (
          <button
            className="menu-backdrop"
            type="button"
            aria-label="Close main menu"
            onClick={toggleMenu}
          />
        )}

        <main className="main-content">
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/login" element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/recognition" element={<FoodRecognition />} />
            <Route path="/history" element={<History />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/settings" element={<Placeholder title="Settings" />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  )
}

export default App
