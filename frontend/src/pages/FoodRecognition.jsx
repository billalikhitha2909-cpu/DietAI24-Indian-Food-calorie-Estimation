import { useState } from 'react'
import { Upload, Image, Sparkles, X } from 'lucide-react'
import {
  predictFood,
  calculateNutrition,
  addFoodToLog,
} from '../services/api'

function FoodRecognition() {
  const [image, setImage] = useState(null)
  const [preview, setPreview] = useState(null)
  const [result, setResult] = useState(null)
  const [selectedFood, setSelectedFood] = useState(null)
  const [quantity, setQuantity] = useState(1)
  const [nutrition, setNutrition] = useState(null)

  const [mealType, setMealType] = useState('breakfast')
  const [saving, setSaving] = useState(false)
  const [logMessage, setLogMessage] = useState('')

  const [loading, setLoading] = useState(false)
  const [calculating, setCalculating] = useState(false)
  const [error, setError] = useState('')

  function handleImageChange(event) {
    const file = event.target.files[0]

    if (file) {
      if (preview) URL.revokeObjectURL(preview)

      setImage(file)
      setPreview(URL.createObjectURL(file))
      setResult(null)
      setSelectedFood(null)
      setNutrition(null)
      setLogMessage('')
      setError('')
    }
  }

  function removeImage() {
    if (preview) URL.revokeObjectURL(preview)

    setImage(null)
    setPreview(null)
    setResult(null)
    setSelectedFood(null)
    setNutrition(null)
    setLogMessage('')
    setError('')
  }

  async function handleRecognition() {
    if (!image) return

    setLoading(true)
    setError('')
    setResult(null)
    setSelectedFood(null)
    setNutrition(null)
    setLogMessage('')

    try {
      const data = await predictFood(image)
      setResult(data)

      if (data.is_food && data.top3.length > 0) {
        setSelectedFood(data.top3[0])
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleCalculation() {
    if (!selectedFood) return

    setCalculating(true)
    setError('')
    setNutrition(null)
    setLogMessage('')

    try {
      const data = await calculateNutrition(
        selectedFood.food_id,
        Number(quantity)
      )

      setNutrition(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setCalculating(false)
    }
  }

  async function handleAddToLog() {
    if (!selectedFood || !nutrition) return

    setSaving(true)
    setError('')
    setLogMessage('')

    try {
      const data = await addFoodToLog(
        selectedFood.food_id,
        Number(quantity),
        mealType
      )

      setLogMessage(
        `Successfully added ${selectedFood.name} to your ${mealType} log! Today's calories: ${data.today.consumed} kcal`
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="dashboard">
      <div className="page-heading">
        <div>
          <h1>Food Recognition</h1>
          <p>Upload a food image and let AI identify your meal.</p>
        </div>
      </div>

      <div className="recognition-card">
        <div className="recognition-header">
          <Sparkles size={24} />
          <h2>AI Food Recognition</h2>
        </div>

        <p className="recognition-description">
          Upload a clear picture of your food.
          Our AI model will identify the food and suggest its nutritional information.
        </p>

        {!preview ? (
          <label className="upload-area">
            <Upload size={42} />
            <h3>Upload Your Food Image</h3>
            <p>Drag and drop or click to browse</p>
            <span>JPG, PNG or WEBP · Maximum 8 MB</span>

            <input
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleImageChange}
              hidden
            />
          </label>
        ) : (
          <div className="preview-container">
            <img src={preview} alt="Selected food" />

            <button
              className="remove-image"
              onClick={removeImage}
              aria-label="Remove image"
            >
              <X size={18} />
            </button>

            <p>{image?.name}</p>
          </div>
        )}

        {image && (
          <button
            className="primary-button recognize-button"
            onClick={handleRecognition}
            disabled={loading}
          >
            <Sparkles size={18} />
            {loading ? 'Recognizing...' : 'Recognize Food'}
          </button>
        )}

        {error && (
          <p className="recognition-error">{error}</p>
        )}

        {result && (
          <div className="recognition-results">
            <h2>Recognition Results</h2>

            <p>
              Food detected:{' '}
              <strong>{result.is_food ? 'Yes' : 'No'}</strong>
            </p>

            <p>
              Food probability:{' '}
              <strong>
                {(result.food_probability * 100).toFixed(2)}%
              </strong>
            </p>

            {result.is_food && result.top3.length > 0 && (
              <>
                <h3>Select Your Food</h3>

                {result.top3.map((food, index) => (
                  <button
                    type="button"
                    className={`prediction-item ${
                      selectedFood?.food_id === food.food_id
                        ? 'selected-prediction'
                        : ''
                    }`}
                    key={food.food_id}
                    onClick={() => {
                      setSelectedFood(food)
                      setNutrition(null)
                      setLogMessage('')
                    }}
                  >
                    <span>
                      {index + 1}. {food.name}
                    </span>

                    <strong>
                      {(food.confidence * 100).toFixed(2)}%
                    </strong>
                  </button>
                ))}

                <div className="portion-section">
                  <h3>Portion Size</h3>

                  <label htmlFor="quantity">
                    Number of servings
                  </label>

                  <input
                    id="quantity"
                    type="number"
                    min="0.25"
                    max="20"
                    step="0.25"
                    value={quantity}
                    onChange={(event) => {
                      setQuantity(event.target.value)
                      setNutrition(null)
                      setLogMessage('')
                    }}
                  />

                  <button
                    className="primary-button"
                    onClick={handleCalculation}
                    disabled={
                      calculating ||
                      !selectedFood ||
                      Number(quantity) < 0.25 ||
                      Number(quantity) > 20
                    }
                  >
                    {calculating
                      ? 'Calculating...'
                      : 'Calculate Nutrition'}
                  </button>
                </div>
              </>
            )}

            <p>Processing time: {result.seconds} seconds</p>
          </div>
        )}

        {nutrition && (
          <div className="nutrition-results">
            <h2>Nutrition Information</h2>

            <h3>{nutrition.food.name}</h3>

            <p>Portion: {nutrition.quantity} servings</p>
            <p>Weight: {nutrition.grams} g</p>

            <div className="nutrition-grid">
              <div>
                <span>Calories</span>
                <strong>{nutrition.calories} kcal</strong>
              </div>

              <div>
                <span>Protein</span>
                <strong>{nutrition.protein} g</strong>
              </div>

              <div>
                <span>Carbohydrates</span>
                <strong>{nutrition.carbs} g</strong>
              </div>

              <div>
                <span>Fat</span>
                <strong>{nutrition.fat} g</strong>
              </div>

              <div>
                <span>Fiber</span>
                <strong>{nutrition.fiber} g</strong>
              </div>
            </div>

            <div className="meal-log-section">
              <h3>Add to Food Log</h3>

              <label htmlFor="mealType">
                Select Meal
              </label>

              <select
                id="mealType"
                value={mealType}
                onChange={(event) => {
                  setMealType(event.target.value)
                  setLogMessage('')
                }}
              >
                <option value="breakfast">Breakfast</option>
                <option value="lunch">Lunch</option>
                <option value="dinner">Dinner</option>
                <option value="snack">Snack</option>
              </select>

              <button
                className="primary-button"
                onClick={handleAddToLog}
                disabled={saving}
              >
                {saving ? 'Saving...' : 'Add to Food Log'}
              </button>

              {logMessage && (
                <p className="log-success">
                  {logMessage}
                </p>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="recognition-tip">
        <Image size={22} />

        <div>
          <h3>Tips for better recognition</h3>
          <p>
            Use good lighting, capture the entire food item
            and avoid blurry images.
          </p>
        </div>
      </div>
    </div>
  )
}

export default FoodRecognition