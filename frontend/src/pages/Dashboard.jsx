import { useEffect, useState } from 'react'
import {
  Flame,
  Beef,
  Wheat,
  Droplets,
  Plus,
  Camera,
  Utensils,
  RefreshCw,
} from 'lucide-react'

import StatCard from '../components/StatCard'
import { getDashboardData } from '../services/api'

function Dashboard() {
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadDashboard() {
    setLoading(true)
    setError('')

    try {
      const data = await getDashboardData()
      setDashboard(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  const consumed = dashboard?.consumed ?? 0
  const goal = dashboard?.goal ?? 0
  const remaining = dashboard?.remaining ?? 0
  const percent = dashboard?.percent_of_goal ?? 0
  const totals = dashboard?.totals ?? {}
  const mealTotals = dashboard?.by_meal_type ?? {}

  const formatNumber = (value) =>
    Number(value ?? 0).toLocaleString('en-IN')

  const macroBreakdown = [
    { key: 'protein', label: 'Protein', grams: Math.max(0, Number(totals.protein) || 0), kcalPerGram: 4, color: '#4f8055' },
    { key: 'carbs', label: 'Carbohydrates', grams: Math.max(0, Number(totals.carbs) || 0), kcalPerGram: 4, color: '#dfa84d' },
    { key: 'fat', label: 'Fat', grams: Math.max(0, Number(totals.fat) || 0), kcalPerGram: 9, color: '#bd7861' },
  ].map((macro) => ({ ...macro, calories: macro.grams * macro.kcalPerGram }))
  const macroCalories = macroBreakdown.reduce((sum, macro) => sum + macro.calories, 0)
  const ringCircumference = 2 * Math.PI * 47
  let ringOffset = 0
  const macroSegments = macroBreakdown.map((macro) => {
    const length = macroCalories > 0 ? (macro.calories / macroCalories) * ringCircumference : 0
    const segment = { ...macro, length, offset: ringOffset }
    ringOffset += length
    return segment
  })

  if (loading) {
    return (
      <div className="dashboard">
        <h2>Loading your dashboard...</h2>
      </div>
    )
  }

  if (error) {
    return (
      <div className="dashboard">
        <h1>Dashboard</h1>
        <p className="recognition-error">{error}</p>

        <button
          className="primary-button"
          onClick={loadDashboard}
        >
          <RefreshCw size={18} />
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="dashboard">

      <div className="page-heading">
        <div>
          <h1>Dashboard</h1>
          <p>Track your nutrition and achieve your health goals.</p>
        </div>

        <button
          className="primary-button"
          onClick={loadDashboard}
        >
          <RefreshCw size={18} />
          Refresh
        </button>
      </div>

      {/* Daily calorie summary */}
      <section className="calorie-section">
        <div className="calorie-info">
          <p className="section-label">
            DAILY CALORIE INTAKE
          </p>

          <h2>
            {formatNumber(consumed)}
            <span> / {formatNumber(goal)} kcal</span>
          </h2>

          <div className="progress-bar">
            <div
              className="progress-fill"
              style={{
                width: `${Math.min(percent, 100)}%`,
              }}
            />
          </div>

          <p className="remaining-text">
            {remaining >= 0
              ? `${formatNumber(remaining)} kcal remaining for today`
              : `${formatNumber(Math.abs(remaining))} kcal over your daily goal`}
          </p>
        </div>

        <div className="calorie-icon">
          <Flame size={42} />
        </div>
      </section>

      {/* Nutrition cards */}
      <section className="stats-grid">

        <StatCard
          title="Calories"
          value={formatNumber(consumed)}
          unit="kcal"
          icon={<Flame size={22} />}
          color="#fff0dc"
          subtitle="Daily energy intake"
        />

        <StatCard
          title="Protein"
          value={formatNumber(totals.protein)}
          unit="g"
          icon={<Beef size={22} />}
          color="#e6f5e9"
          subtitle="Protein consumed"
        />

        <StatCard
          title="Carbohydrates"
          value={formatNumber(totals.carbs)}
          unit="g"
          icon={<Wheat size={22} />}
          color="#fff4dc"
          subtitle="Carbs consumed"
        />

        <StatCard
          title="Fat"
          value={formatNumber(totals.fat)}
          unit="g"
          icon={<Droplets size={22} />}
          color="#e8efff"
          subtitle="Fat consumed"
        />

      </section>

      <div className="dashboard-insights-grid">
        <section className="dashboard-section macro-nutrition-card" aria-labelledby="macro-chart-heading">
          <h2 id="macro-chart-heading">Nutrient energy split</h2>
          <p className="macro-chart-caption">How protein, carbohydrates and fat contribute to today’s energy.</p>

          <div className="macro-chart-content">
            <div className="macro-donut-wrap">
              <svg className="macro-donut" viewBox="0 0 120 120" role="img" aria-labelledby="macro-chart-title macro-chart-description">
                <title id="macro-chart-title">Today's nutrient energy split</title>
                <desc id="macro-chart-description">
                  {macroCalories > 0
                    ? macroBreakdown.map((macro) => `${macro.label}: ${Math.round(macro.calories / macroCalories * 100)} percent`).join(', ')
                    : 'No nutrient totals recorded yet.'}
                </desc>
                <circle className="macro-donut-track" cx="60" cy="60" r="47" />
                {macroSegments.map((macro) => macro.length > 0 && (
                  <circle
                    key={macro.key}
                    className="macro-donut-segment"
                    cx="60"
                    cy="60"
                    r="47"
                    stroke={macro.color}
                    strokeDasharray={`${macro.length} ${ringCircumference}`}
                    strokeDashoffset={-macro.offset}
                  />
                ))}
              </svg>
              <div className="macro-donut-center">
                <strong>{formatNumber(Math.round(macroCalories))}</strong>
                <span>macro kcal</span>
              </div>
            </div>

            <div className="macro-legend">
              {macroBreakdown.map((macro) => {
                const share = macroCalories > 0 ? Math.round((macro.calories / macroCalories) * 100) : 0
                return (
                  <div className="macro-legend-item" key={macro.key}>
                    <span className="macro-legend-swatch" style={{ backgroundColor: macro.color }} />
                    <span className="macro-legend-copy">
                      <strong>{macro.label}</strong>
                      <small>{formatNumber(macro.grams)} g · {share}%</small>
                    </span>
                  </div>
                )
              })}
            </div>
          </div>

          <p className="macro-chart-note">
            Estimated from logged macros using 4 kcal/g for protein and carbohydrates, and 9 kcal/g for fat.
          </p>
          {macroCalories === 0 && <p className="macro-chart-empty">Log a meal to see your nutrient breakdown.</p>}
        </section>

        <section className="dashboard-section meal-breakdown-section">
          <h2>Calories by Meal</h2>

          <div className="meal-breakdown-grid">
            {['breakfast', 'lunch', 'dinner', 'snack'].map((meal) => (
              <div className="meal-breakdown-card" key={meal}>
                <h3>
                  {meal.charAt(0).toUpperCase() + meal.slice(1)}
                </h3>

                <strong>
                  {formatNumber(mealTotals[meal])} kcal
                </strong>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Quick actions */}
      <section className="dashboard-section">
        <h2>Quick Actions</h2>

        <div className="quick-actions">

          <button
            className="action-card"
            onClick={() => {
              window.location.href = '/food-recognition'
            }}
          >
            <Camera size={28} />
            <div>
              <h3>Recognize Food</h3>
              <p>Upload a food image using AI.</p>
            </div>
          </button>

          <button
            className="action-card"
            onClick={loadDashboard}
          >
            <Utensils size={28} />
            <div>
              <h3>Refresh Food Log</h3>
              <p>Update your daily nutrition totals.</p>
            </div>
          </button>

        </div>
      </section>

      {/* Recent meals */}
      <section className="dashboard-section">
        <h2>Recent Meals</h2>

        <div className="recent-meals">
          {dashboard.meals?.length > 0 ? (
            dashboard.meals.map((meal) => (
              <div className="recent-meal-item" key={meal.id}>
                <div>
                  <h3>{meal.food}</h3>
                  <p>
                    {meal.meal_type.charAt(0).toUpperCase() +
                      meal.meal_type.slice(1)}
                    {' · '}
                    {meal.grams} g
                  </p>
                </div>

                <strong>
                  {formatNumber(meal.calories)} kcal
                </strong>
              </div>
            ))
          ) : (
            <div className="meal-placeholder">
              <Utensils size={30} />
              <p>Your recent meals will appear here.</p>
            </div>
          )}
        </div>
      </section>

    </div>
  )
}

export default Dashboard
