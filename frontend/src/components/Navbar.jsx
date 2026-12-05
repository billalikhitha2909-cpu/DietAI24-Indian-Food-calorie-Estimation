import { useEffect, useRef, useState } from 'react'
import { Bell, Menu, Search, UserCircle, X } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'

import { searchFoods } from '../services/api'

function Navbar({ menuOpen, onToggleMenu, userName }) {
  const [query, setQuery] = useState('')
  const [foods, setFoods] = useState([])
  const [selectedFood, setSelectedFood] = useState(null)
  const [searchOpen, setSearchOpen] = useState(false)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [searchExpanded, setSearchExpanded] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const searchRef = useRef(null)
  const rootRef = useRef(null)
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    setSearchOpen(false)
    setSelectedFood(null)
    setSearchExpanded(false)
    setNotificationsOpen(false)
  }, [location.pathname])

  useEffect(() => {
    function dismissPanels(event) {
      if (!rootRef.current?.contains(event.target)) {
        setSearchOpen(false)
        setSearchExpanded(false)
        setNotificationsOpen(false)
      }
    }

    document.addEventListener('pointerdown', dismissPanels)
    return () => document.removeEventListener('pointerdown', dismissPanels)
  }, [])

  async function handleSearch(event) {
    event.preventDefault()
    const trimmedQuery = query.trim()
    if (!trimmedQuery) {
      setSearchError('Enter a food name to search the nutrition catalog.')
      setSearchOpen(true)
      return
    }

    setSearching(true)
    setSearchOpen(true)
    setSelectedFood(null)
    setSearchError('')
    setNotificationsOpen(false)

    try {
      setFoods(await searchFoods(trimmedQuery))
    } catch (error) {
      setFoods([])
      setSearchError(error.message || 'Food search failed. Please try again.')
    } finally {
      setSearching(false)
    }
  }

  function handleSearchButton(event) {
    if (window.matchMedia('(max-width: 768px)').matches && !searchExpanded) {
      event.preventDefault()
      setSearchExpanded(true)
      requestAnimationFrame(() => searchRef.current?.focus())
    }
  }

  function closeSearch() {
    setSearchOpen(false)
    setSelectedFood(null)
    setSearchExpanded(false)
  }

  return (
    <header className="navbar" ref={rootRef}>
      <div className="navbar-left">
        <button
          className="menu-toggle"
          type="button"
          aria-label={menuOpen ? 'Close main menu' : 'Open main menu'}
          aria-expanded={menuOpen}
          aria-controls="main-navigation"
          onClick={onToggleMenu}
        >
          {menuOpen ? <X size={20} /> : <Menu size={20} />}
        </button>

        <div className="navbar-brand">
          <span className="brand-icon">🥗</span>
          <span>Calorie Counter</span>
        </div>
      </div>

      <div className="navbar-search-wrap">
        <form
          className={`navbar-search ${searchExpanded ? 'expanded' : ''}`}
          role="search"
          onSubmit={handleSearch}
          onKeyDown={(event) => {
            if (event.key === 'Escape') closeSearch()
          }}
        >
          <input
            ref={searchRef}
            type="search"
            aria-label="Search foods in the nutrition catalog"
            placeholder="Search foods..."
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onFocus={() => setNotificationsOpen(false)}
          />
          <button type="submit" aria-label="Search foods" onClick={handleSearchButton}>
            <Search size={18} />
          </button>
        </form>

        {searchOpen && (
          <section className="navbar-search-results" aria-label="Food search results" aria-live="polite">
            <div className="navbar-popover-heading">
              <div>
                <strong>{selectedFood ? selectedFood.name : 'Nutrition catalog'}</strong>
                <span>{selectedFood ? 'Nutrients per 100 g' : `Results for “${query.trim()}”`}</span>
              </div>
              <button type="button" className="navbar-popover-close" aria-label="Close search results" onClick={closeSearch}>
                <X size={17} />
              </button>
            </div>

            {selectedFood ? (
              <div className="navbar-food-detail">
                <span>{selectedFood.category || 'Food'}</span>
                <div className="navbar-food-nutrients">
                  <span>Calories <strong>{selectedFood.calories_per_100g ?? '—'} kcal</strong></span>
                  <span>Protein <strong>{selectedFood.protein_per_100g ?? '—'} g</strong></span>
                  <span>Carbs <strong>{selectedFood.carbs_per_100g ?? '—'} g</strong></span>
                  <span>Fat <strong>{selectedFood.fat_per_100g ?? '—'} g</strong></span>
                  <span>Fibre <strong>{selectedFood.fiber_per_100g ?? '—'} g</strong></span>
                </div>
                <button type="button" className="navbar-search-back" onClick={() => setSelectedFood(null)}>
                  Back to results
                </button>
              </div>
            ) : searching ? (
              <p className="navbar-search-message">Searching the food catalog…</p>
            ) : searchError ? (
              <p className="navbar-search-message error" role="alert">{searchError}</p>
            ) : foods.length ? (
              <ul className="navbar-search-list">
                {foods.map((food) => (
                  <li key={food.id}>
                    <button type="button" onClick={() => setSelectedFood(food)}>
                      <span><strong>{food.name}</strong><small>{food.category || 'Food'}</small></span>
                      <span className="navbar-search-calories">{food.calories_per_100g ?? '—'} kcal<small>per 100 g</small></span>
                    </button>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="navbar-search-message">No foods found. Try another name.</p>
            )}
          </section>
        )}
      </div>

      <div className="navbar-actions">
        <div className="navbar-popover-anchor">
          <button
            className="icon-button"
            type="button"
            aria-label="Notifications"
            aria-expanded={notificationsOpen}
            aria-controls="navbar-notifications"
            onClick={() => {
              setNotificationsOpen((open) => !open)
              setSearchOpen(false)
              setSearchExpanded(false)
              setSelectedFood(null)
            }}
          >
            <Bell size={20} />
          </button>
          {notificationsOpen && (
            <section className="navbar-notifications" id="navbar-notifications" aria-label="Notifications">
              <div className="navbar-popover-heading">
                <div><strong>Notifications</strong><span>Your food log updates</span></div>
                <button type="button" className="navbar-popover-close" aria-label="Close notifications" onClick={() => setNotificationsOpen(false)}>
                  <X size={17} />
                </button>
              </div>
              <div className="navbar-notification-empty">
                <span className="navbar-notification-icon"><Bell size={18} /></span>
                <strong>You’re all caught up</strong>
                <p>New food log activity will appear here.</p>
              </div>
              <button
                type="button"
                className="navbar-notification-link"
                onClick={() => {
                  setNotificationsOpen(false)
                  navigate('/history')
                }}
              >
                View food history
              </button>
            </section>
          )}
        </div>

        <button
          className="navbar-user"
          type="button"
          aria-label="Open profile"
          onClick={() => navigate('/profile')}
        >
          <UserCircle size={28} />
          <span>{userName || 'My Account'}</span>
        </button>
      </div>
    </header>
  )
}

export default Navbar
