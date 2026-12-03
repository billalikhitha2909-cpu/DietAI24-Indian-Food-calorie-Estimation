import { useEffect, useState } from 'react'
import {
  CalendarDays,
  Pencil,
  Trash2,
  Utensils,
  X,
  RefreshCw,
} from 'lucide-react'

import {
  getFoodHistory,
  updateFoodLog,
  deleteFoodLog,
} from '../services/api'

function getLocalDate(date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')

  return `${year}-${month}-${day}`
}

function History() {
  const today = getLocalDate(new Date())

  const previousWeek = new Date()
  previousWeek.setDate(previousWeek.getDate() - 6)

  const [startDate, setStartDate] = useState(
    getLocalDate(previousWeek)
  )

  const [endDate, setEndDate] = useState(today)
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [editingLog, setEditingLog] = useState(null)
  const [quantity, setQuantity] = useState(1)
  const [mealType, setMealType] = useState('breakfast')
  const [saving, setSaving] = useState(false)

  async function loadHistory() {
    setLoading(true)
    setError('')

    try {
      const data = await getFoodHistory(startDate, endDate)
      setLogs(data.logs || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadHistory()
  }, [])

  function handleEdit(log) {
    setEditingLog(log)
    setQuantity(log.quantity)
    setMealType(log.meal_type)
    setError('')
  }

  async function handleUpdate(event) {
    event.preventDefault()

    if (!editingLog) return

    if (
      Number(quantity) < 0.25 ||
      Number(quantity) > 20
    ) {
      setError('Quantity must be between 0.25 and 20 servings.')
      return
    }

    setSaving(true)
    setError('')

    try {
      await updateFoodLog(
        editingLog.id,
        Number(quantity),
        mealType
      )

      setEditingLog(null)
      await loadHistory()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(logId) {
    const confirmed = window.confirm(
      'Are you sure you want to delete this food entry?'
    )

    if (!confirmed) return

    setError('')

    try {
      await deleteFoodLog(logId)
      await loadHistory()
    } catch (err) {
      setError(err.message)
    }
  }

  const formatNumber = (value) =>
    Number(value ?? 0).toLocaleString('en-IN', {
      maximumFractionDigits: 1,
    })

  return (
    <div className="dashboard">

      <div className="page-heading">
        <div>
          <h1>Food History</h1>
          <p>View and manage your previously logged meals.</p>
        </div>

        <button
          className="primary-button"
          onClick={loadHistory}
          disabled={loading}
        >
          <RefreshCw size={18} />
          Refresh
        </button>
      </div>

      {/* Date filters */}
      <section className="history-filter">
        <h2>
          <CalendarDays size={21} />
          Filter Food History
        </h2>

        <div className="history-date-fields">
          <div>
            <label htmlFor="startDate">From</label>

            <input
              id="startDate"
              type="date"
              value={startDate}
              max={endDate}
              onChange={(event) => setStartDate(event.target.value)}
            />
          </div>

          <div>
            <label htmlFor="endDate">To</label>

            <input
              id="endDate"
              type="date"
              value={endDate}
              min={startDate}
              max={today}
              onChange={(event) => setEndDate(event.target.value)}
            />
          </div>

          <button
            className="primary-button"
            onClick={loadHistory}
            disabled={loading}
          >
            Apply Filter
          </button>
        </div>
      </section>

      {error && (
        <p className="recognition-error">{error}</p>
      )}

      {/* Food history entries */}
      <section className="dashboard-section">
        <h2>Logged Meals</h2>

        {loading ? (
          <p>Loading food history...</p>
        ) : logs.length === 0 ? (
          <div className="meal-placeholder">
            <Utensils size={32} />
            <p>No food entries found for this date range.</p>
          </div>
        ) : (
          <div className="history-list">

            {logs.map((log) => (
              <div className="history-card" key={log.id}>

                <div className="history-card-header">
                  <div>
                    <h3>{log.food}</h3>

                    <p>
                      {log.meal_type.charAt(0).toUpperCase() +
                        log.meal_type.slice(1)}
                      {' · '}
                      {log.log_date}
                    </p>
                  </div>

                  <div className="history-actions">
                    <button
                      type="button"
                      className="history-edit-button"
                      onClick={() => handleEdit(log)}
                      aria-label="Edit food entry"
                    >
                      <Pencil size={18} />
                    </button>

                    <button
                      type="button"
                      className="history-delete-button"
                      onClick={() => handleDelete(log.id)}
                      aria-label="Delete food entry"
                    >
                      <Trash2 size={18} />
                    </button>
                  </div>
                </div>

                <div className="history-nutrition">
                  <div>
                    <span>Calories</span>
                    <strong>{formatNumber(log.calories)} kcal</strong>
                  </div>

                  <div>
                    <span>Protein</span>
                    <strong>{formatNumber(log.protein)} g</strong>
                  </div>

                  <div>
                    <span>Carbs</span>
                    <strong>{formatNumber(log.carbs)} g</strong>
                  </div>

                  <div>
                    <span>Fat</span>
                    <strong>{formatNumber(log.fat)} g</strong>
                  </div>

                  <div>
                    <span>Fiber</span>
                    <strong>{formatNumber(log.fiber)} g</strong>
                  </div>
                </div>

                <p className="history-portion">
                  Portion: {formatNumber(log.quantity)} servings
                  {' · '}
                  {formatNumber(log.grams)} g
                </p>

              </div>
            ))}

          </div>
        )}
      </section>

      {/* Edit meal dialog */}
      {editingLog && (
        <div className="history-modal-overlay">
          <div className="history-modal">

            <div className="history-modal-header">
              <h2>Edit Food Entry</h2>

              <button
                type="button"
                onClick={() => setEditingLog(null)}
                aria-label="Close edit dialog"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleUpdate}>

              <p>
                Food: <strong>{editingLog.food}</strong>
              </p>

              <label htmlFor="editQuantity">
                Number of servings
              </label>

              <input
                id="editQuantity"
                type="number"
                min="0.25"
                max="20"
                step="0.25"
                value={quantity}
                onChange={(event) => setQuantity(event.target.value)}
                required
              />

              <label htmlFor="editMealType">
                Meal type
              </label>

              <select
                id="editMealType"
                value={mealType}
                onChange={(event) => setMealType(event.target.value)}
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="dinner">Dinner</option>
                <option value="snack">Snack</option>
              </select>

              <div className="history-modal-actions">
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => setEditingLog(null)}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="primary-button"
                  disabled={saving}
                >
                  {saving ? 'Saving...' : 'Save Changes'}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}

    </div>
  )
}

export default History