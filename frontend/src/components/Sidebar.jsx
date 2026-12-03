import {
  LayoutDashboard,
  Camera,
  History,
  UserRound,
  Settings,
  LogOut
} from 'lucide-react'

import { NavLink } from 'react-router-dom'

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-heading">
        MAIN MENU
      </div>

      <nav className="sidebar-nav">
        <NavLink to="/dashboard" className="sidebar-link">
          <LayoutDashboard size={20} />
          <span>Dashboard</span>
        </NavLink>

        <NavLink to="/recognition" className="sidebar-link">
          <Camera size={20} />
          <span>Food Recognition</span>
        </NavLink>

        <NavLink to="/history" className="sidebar-link">
          <History size={20} />
          <span>Food History</span>
        </NavLink>

        <NavLink to="/profile" className="sidebar-link">
          <UserRound size={20} />
          <span>Profile</span>
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <NavLink to="/settings" className="sidebar-link">
          <Settings size={20} />
          <span>Settings</span>
        </NavLink>

        <button className="sidebar-link logout-button">
          <LogOut size={20} />
          <span>Logout</span>
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
