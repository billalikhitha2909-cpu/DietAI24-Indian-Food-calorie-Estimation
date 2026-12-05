import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, Leaf, LockKeyhole, Mail, UserRound } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'

import { loginUser, registerUser } from '../services/api'

function Login({ onAuthenticated, redirectTo }) {
  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const navigate = useNavigate()
  const isRegistering = mode === 'register'

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSubmitting(true)

    try {
      if (isRegistering) {
        await registerUser(name, email, password)
      }

      const user = await loginUser(email, password)
      onAuthenticated(user)
      navigate(
        redirectTo && redirectTo !== '/login' ? redirectTo : '/dashboard',
        { replace: true },
      )
    } catch (submitError) {
      setError(submitError.message || 'Something went wrong. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  function switchMode(nextMode) {
    setMode(nextMode)
    setError('')
  }

  return (
    <main className="auth-page">
      <section className="auth-photo-panel" aria-label="Indian meal">
        <Link className="auth-brand" to="/login" aria-label="Calorie Counter home">
          <span className="auth-brand-icon"><Leaf size={19} /></span>
          <span>nourish<span className="auth-brand-dot">.</span></span>
        </Link>

        <div className="auth-photo-copy">
          <span className="auth-eyebrow">GOOD FOOD, BETTER DAYS</span>
          <h1>A little more mindful.<br />A lot more nourished.</h1>
          <p>Make every meal count, one thoughtful choice at a time.</p>
        </div>

        <div className="auth-photo-caption">
          <span className="auth-caption-line" />
          <span>Simple, balanced, beautifully yours.</span>
        </div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-card">
          <div className="auth-mobile-brand">
            <span className="auth-brand-icon"><Leaf size={18} /></span>
            <span>nourish<span className="auth-brand-dot">.</span></span>
          </div>

          <div className="auth-heading">
            <span className="auth-kicker">YOUR TABLE IS READY</span>
            <h2>{isRegistering ? 'Create your account' : 'Welcome back'}</h2>
            <p>
              {isRegistering
                ? 'Start building a healthier relationship with food.'
                : 'Sign in to pick up where your wellness journey left off.'}
            </p>
          </div>

          <div className="auth-mode-switch" role="tablist" aria-label="Account access">
            <button
              type="button"
              role="tab"
              aria-selected={!isRegistering}
              className={!isRegistering ? 'active' : ''}
              onClick={() => switchMode('login')}
            >
              Sign in
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={isRegistering}
              className={isRegistering ? 'active' : ''}
              onClick={() => switchMode('register')}
            >
              Create account
            </button>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {isRegistering && (
              <label className="auth-field">
                <span>Your name</span>
                <div className="auth-input-wrap">
                  <UserRound size={18} aria-hidden="true" />
                  <input
                    type="text"
                    name="name"
                    autoComplete="name"
                    placeholder="e.g. Alex Morgan"
                    minLength={2}
                    maxLength={60}
                    value={name}
                    onChange={(event) => setName(event.target.value)}
                    required
                  />
                </div>
              </label>
            )}

            <label className="auth-field">
              <span>Email address</span>
              <div className="auth-input-wrap">
                <Mail size={18} aria-hidden="true" />
                <input
                  type="email"
                  name="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>
            </label>

            <label className="auth-field">
              <span>Password</span>
              <div className="auth-input-wrap">
                <LockKeyhole size={18} aria-hidden="true" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  autoComplete={isRegistering ? 'new-password' : 'current-password'}
                  placeholder={isRegistering ? 'At least 8 characters' : 'Enter your password'}
                  minLength={isRegistering ? 8 : undefined}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
                <button
                  className="auth-password-toggle"
                  type="button"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPassword((visible) => !visible)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            {!isRegistering && (
              <div className="auth-form-options">
                <span className="auth-secure-note"><LockKeyhole size={13} /> Secure sign in</span>
              </div>
            )}

            {error && <div className="auth-error" role="alert">{error}</div>}

            <button className="auth-submit" type="submit" disabled={submitting}>
              <span>{submitting ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}</span>
              {!submitting && <ArrowRight size={18} />}
            </button>
          </form>

          <p className="auth-switch-prompt">
            {isRegistering ? 'Already have an account?' : 'New to Nourish?'}{' '}
            <button
              type="button"
              onClick={() => switchMode(isRegistering ? 'login' : 'register')}
            >
              {isRegistering ? 'Sign in' : 'Create an account'}
            </button>
          </p>

          <p className="auth-footnote">Nourish well. Feel well.</p>
        </div>
      </section>
    </main>
  )
}

export default Login
