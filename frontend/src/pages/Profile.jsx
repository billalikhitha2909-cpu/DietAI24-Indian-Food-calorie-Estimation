import { useEffect, useState } from 'react'
import { User, Mail, Target, Save, RefreshCw } from 'lucide-react'

import {
  getUserProfile,
  updateUserProfile,
} from '../services/api'

function Profile() {
  const [profile, setProfile] = useState({
    name: '',
    email: '',
    daily_calorie_goal: 2000,
  })

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    loadProfile()
  }, [])

  async function loadProfile() {
    try {
      setLoading(true)
      setError('')

      const data = await getUserProfile()

      setProfile({
        name: data.user.name || '',
        email: data.user.email || '',
        daily_calorie_goal: data.user.daily_calorie_goal || 2000,
      })
    } catch (err) {
      setError(err.message || 'Failed to load profile')
    } finally {
      setLoading(false)
    }
  }

  function handleChange(event) {
    const { name, value } = event.target

    setProfile((previous) => ({
      ...previous,
      [name]: value,
    }))

    setSuccess('')
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const name = profile.name.trim()
    const goal = Number(profile.daily_calorie_goal)

    if (!name) {
      setError('Please enter your name')
      return
    }

    if (!Number.isInteger(goal) || goal < 800 || goal > 5000) {
      setError('Daily calorie goal must be between 800 and 5000 kcal')
      return
    }

    try {
      setSaving(true)
      setError('')
      setSuccess('')

      const data = await updateUserProfile(name, goal)

      setProfile((previous) => ({
        ...previous,
        ...data.user,
      }))

      setSuccess('Profile updated successfully!')
    } catch (err) {
      setError(err.message || 'Failed to update profile')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="dashboard">
        <p>Loading profile...</p>
      </div>
    )
  }

  return (
    <div className="dashboard profile-page">
      <div className="dashboard-header">
        <div>
          <h1>My Profile</h1>
          <p>Manage your personal information and calorie goal.</p>
        </div>

        <button
          className="refresh-button"
          onClick={loadProfile}
          disabled={saving}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      <div className="profile-card">
        <div className="profile-card-header">
          <div className="profile-avatar">
            <User size={34} />
          </div>

          <div>
            <h2>{profile.name}</h2>
            <p>Calorie Counter Member</p>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="profile-form-group">
            <label htmlFor="name">
              <User size={17} />
              Full Name
            </label>

            <input
              id="name"
              type="text"
              name="name"
              value={profile.name}
              onChange={handleChange}
              placeholder="Enter your name"
              maxLength={100}
              required
            />
          </div>

          <div className="profile-form-group">
            <label htmlFor="email">
              <Mail size={17} />
              Email Address
            </label>

            <input
              id="email"
              type="email"
              name="email"
              value={profile.email}
              readOnly
            />

            <small>Email address cannot currently be changed.</small>
          </div>

          <div className="profile-form-group">
            <label htmlFor="daily_calorie_goal">
              <Target size={17} />
              Daily Calorie Goal
            </label>

            <div className="profile-goal-input">
              <input
                id="daily_calorie_goal"
                type="number"
                name="daily_calorie_goal"
                value={profile.daily_calorie_goal}
                onChange={handleChange}
                min="800"
                max="5000"
                step="1"
                required
              />

              <span>kcal/day</span>
            </div>

            <small>
              Choose a daily goal between 800 and 5000 kcal.
            </small>
          </div>

          {error && (
            <div className="profile-message profile-error">
              {error}
            </div>
          )}

          {success && (
            <div className="profile-message profile-success">
              {success}
            </div>
          )}

          <button
            type="submit"
            className="profile-save-button"
            disabled={saving}
          >
            <Save size={17} />
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default Profile