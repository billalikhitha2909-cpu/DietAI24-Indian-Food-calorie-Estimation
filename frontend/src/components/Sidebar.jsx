import {
  LayoutDashboard,
  Camera,
  History,
  UserRound,
  Settings,
  LogOut
} from 'lucide-react'

import { NavLink } from 'react-router-dom'

function Sidebar({ onNavigate, onLogout }) {
  return (
    <aside className="sidebar" id="main-navigation" aria-label="Main navigation">
      <div className="sidebar-heading">
        MAIN MENU
      </div>

      <nav className="sidebar-nav">
        <NavLink to="/dashboard" className="sidebar-link" title="Dashboard" aria-label="Dashboard" onClick={onNavigate}>
          <LayoutDashboard size={20} />
          <span>Dashboard</span>
        </NavLink>

        <NavLink to="/recognition" className="sidebar-link" title="Food Recognition" aria-label="Food Recognition" onClick={onNavigate}>
          <Camera size={20} />
          <span>Food Recognition</span>
        </NavLink>

        <NavLink to="/history" className="sidebar-link" title="Food History" aria-label="Food History" onClick={onNavigate}>
          <History size={20} />
          <span>Food History</span>
        </NavLink>

        <NavLink to="/profile" className="sidebar-link" title="Profile" aria-label="Profile" onClick={onNavigate}>
          <UserRound size={20} />
          <span>Profile</span>
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <NavLink to="/settings" className="sidebar-link" title="Settings" aria-label="Settings" onClick={onNavigate}>
          <Settings size={20} />
          <span>Settings</span>
        </NavLink>

        <button
          className="sidebar-link logout-button"
          type="button"
          aria-label="Logout"
          title="Logout"
          onClick={onLogout}
        >
          <LogOut size={20} />
          <span>Logout</span>
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
