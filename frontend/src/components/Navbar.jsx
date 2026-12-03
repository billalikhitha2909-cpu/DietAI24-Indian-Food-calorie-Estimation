import { Bell, Search, UserCircle } from 'lucide-react'

function Navbar() {
  return (
    <header className="navbar">
      <div className="navbar-brand">
        <span className="brand-icon">🥗</span>
        <span>Calorie Counter</span>
      </div>

      <div className="navbar-search">
        <Search size={18} />
        <input
          type="text"
          placeholder="Search foods..."
        />
      </div>

      <div className="navbar-actions">
        <button className="icon-button" aria-label="Notifications">
          <Bell size={20} />
        </button>

        <div className="navbar-user">
          <UserCircle size={28} />
          <span>My Account</span>
        </div>
      </div>
    </header>
  )
}

export default Navbar