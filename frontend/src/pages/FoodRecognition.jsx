import { useEffect, useRef, useState } from 'react'
import { Image, Search, Sparkles, Upload, X } from 'lucide-react'
import {
  addFoodsToLog,
  analyzeFood,
  calculateNutritionBatch,
  searchFoods,
} from '../services/api'

const isValidWeight = (value) => Number.isFinite(Number(value)) && Number(value) >= 1 && Number(value) <= 3000

function FoodRecognition() {
  const [image, setImage] = useState(null)
  const [preview, setPreview] = useState(null)
  const [activeScreen, setActiveScreen] = useState('recognition')
  const [result, setResult] = useState(null)
  const [portions, setPortions] = useState([])
  const [calculations, setCalculations] = useState({})
  const [calculationPending, setCalculationPending] = useState(false)
  const [calculationError, setCalculationError] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [mealType, setMealType] = useState('breakfast')
  const [logMessage, setLogMessage] = useState('')
  const [searchOpen, setSearchOpen] = useState({})
  const [searchQueries, setSearchQueries] = useState({})
  const [searchResults, setSearchResults] = useState({})
  const [searchMessages, setSearchMessages] = useState({})
  const [searching, setSearching] = useState({})
  const calculationRun = useRef(0)

  useEffect(() => {
    const run = ++calculationRun.current
    const eligible = portions.filter((item) => item.included && item.food_id && isValidWeight(item.grams))

    setCalculationError('')
    if (!eligible.length) {
      setCalculations({})
      setCalculationPending(false)
      return undefined
    }

    setCalculationPending(true)
    const timer = window.setTimeout(async () => {
      try {
        const response = await calculateNutritionBatch(
          eligible.map((item) => ({ food_id: item.food_id, grams: Number(item.grams) })),
        )
        if (calculationRun.current !== run) return
        setCalculations(Object.fromEntries(
          eligible.map((item, index) => [item.key, response.items[index]]),
        ))
        setCalculationPending(false)
      } catch (err) {
        if (calculationRun.current !== run) return
        setCalculations({})
        setCalculationError(err.message)
        setCalculationPending(false)
      }
    }, 220)

    return () => {
      window.clearTimeout(timer)
      if (calculationRun.current === run) calculationRun.current += 1
    }
  }, [portions])

  function resetResults() {
    setResult(null)
    setPortions([])
    setCalculations({})
    setCalculationError('')
    setError('')
    setLogMessage('')
    setSearchOpen({})
    setSearchQueries({})
    setSearchResults({})
    setSearchMessages({})
  }

  function handleImageChange(event) {
    const file = event.target.files?.[0]
    if (file) {
      if (preview) URL.revokeObjectURL(preview)
      setImage(file)
      setPreview(URL.createObjectURL(file))
      setActiveScreen('recognition')
      resetResults()
    }
    event.target.value = ''
  }

  function removeImage() {
    if (preview) URL.revokeObjectURL(preview)
    setImage(null)
    setPreview(null)
    setActiveScreen('recognition')
    resetResults()
  }

  async function handleRecognition() {
    if (!image) return
    setLoading(true)
    setActiveScreen('estimate')
    resetResults()
    try {
      const data = await analyzeFood(image)
      if (!data.success) throw new Error(data.error || 'Food recognition could not be completed.')
      setResult(data)
      setPortions((data.items || []).map((food, index) => ({
        key: `${index}-${food.name}`,
        name: food.name,
        description: food.description || '',
        role: food.role || 'other',
        identityConfidence: Number(food.confidence) || 0,
        count: food.count,
        countUncertain: Boolean(food.count_uncertain),
        countConfidence: food.count_confidence || null,
        countSource: 'ai',
        estimatedWeightPerItem: food.estimated_weight_per_item_g,
        weightConfidence: food.weight_confidence || 'low',
        weightNote: food.weight_note || '',
        grams: food.estimated_total_weight_g == null ? '' : String(food.estimated_total_weight_g),
        weightSource: food.estimated_total_weight_g == null ? 'manual' : 'ai',
        food_id: food.database_match_id ?? null,
        food_name: food.database_match_name || food.name,
        catalogNutrition: food.database_food ? {
          calories: food.database_food.calories_per_100g,
          protein: food.database_food.protein_per_100g,
          carbs: food.database_food.carbs_per_100g,
          fat: food.database_food.fat_per_100g,
          fiber: food.database_food.fiber_per_100g,
        } : null,
        included: true,
      })))
      if (!data.items?.length && !data.has_unidentified_foods) {
        setError('No food items were confidently identified. Try a clearer image or choose a food manually.')
      }
    } catch (err) {
      setError(err.message || 'Food recognition failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  function updatePortion(key, changes) {
    setPortions((current) => current.map((item) => item.key === key ? { ...item, ...changes } : item))
    setLogMessage('')
  }

  async function handleFoodSearch(event, item) {
    event.preventDefault()
    const query = (searchQueries[item.key] || '').trim()
    if (!query) return
    setSearching((current) => ({ ...current, [item.key]: true }))
    setSearchMessages((current) => ({ ...current, [item.key]: '' }))
    try {
      const foods = await searchFoods(query)
      setSearchResults((current) => ({ ...current, [item.key]: foods }))
      setSearchMessages((current) => ({
        ...current,
        [item.key]: foods.length ? '' : 'No matching food found. Try another catalog search or adjust the name.',
      }))
    } catch (err) {
      setSearchMessages((current) => ({ ...current, [item.key]: err.message }))
    } finally {
      setSearching((current) => ({ ...current, [item.key]: false }))
    }
  }

  async function handleSave() {
    const included = portions.filter((item) => item.included)
    if (!included.length || included.some((item) => !item.food_id || !isValidWeight(item.grams) || !calculations[item.key])) return
    setSaving(true)
    setError('')
    setLogMessage('')
    try {
      const response = await addFoodsToLog(
        included.map((item) => ({ food_id: item.food_id, grams: Number(item.grams) })),
        mealType,
      )
      setLogMessage(`Saved ${response.log_ids.length} food ${response.log_ids.length === 1 ? 'item' : 'items'} to ${mealType}. Today's total: ${response.today.consumed} kcal.`)
    } catch (err) {
      setError(err.message || 'Unable to save these foods.')
    } finally {
      setSaving(false)
    }
  }

  const includedPortions = portions.filter((item) => item.included)
  const readyToSave = includedPortions.length > 0
    && includedPortions.every((item) => item.food_id && isValidWeight(item.grams) && calculations[item.key])
  const totals = includedPortions.reduce((sum, item) => {
    const nutrition = calculations[item.key]
    if (!nutrition) return sum
    for (const nutrient of ['calories', 'protein', 'carbs', 'fat', 'fiber']) sum[nutrient] += Number(nutrition[nutrient] || 0)
    return sum
  }, { calories: 0, protein: 0, carbs: 0, fat: 0, fiber: 0 })
  const hasCalculatedTotals = includedPortions.some((item) => calculations[item.key])
  const allIncludedCalculated = includedPortions.every((item) => calculations[item.key])

  return (
    <div className="dashboard">
      <div className="page-heading">
        <div>
          <h1>Food Recognition</h1>
          <p>Recognize your meal, then review the portion estimates.</p>
        </div>
      </div>

      <div className="recognition-card">
        <div className="recognition-header">
          <Sparkles size={24} />
          <h2>AI Food Recognition</h2>
        </div>
        <p className="recognition-description">
          Upload a clear meal photo. You’ll review the food and portion estimates on the next step.
        </p>

        <div className="recognition-stepper" aria-label="Recognition steps">
          <div className={activeScreen === 'recognition' ? 'recognition-step active' : 'recognition-step complete'}>
            <span>{activeScreen === 'recognition' ? '1' : '✓'}</span><div><small>STEP ONE</small><strong>Meal photo</strong></div>
          </div>
          <div className={`recognition-step-line ${activeScreen === 'estimate' ? 'complete' : ''}`} />
          <div className={activeScreen === 'estimate' ? 'recognition-step active' : 'recognition-step'}>
            <span>2</span><div><small>STEP TWO</small><strong>Review estimate</strong></div>
          </div>
        </div>

        {activeScreen === 'recognition' && (
          <div className={`recognition-entry-layout ${preview ? 'has-preview' : ''}`}>
            {preview ? (
              <div className="recognition-photo-stage">
                <div className="recognition-photo-frame">
                  <img src={preview} alt="Selected meal for recognition" />
                  <button className="remove-image" type="button" onClick={removeImage} aria-label="Remove image"><X size={18} /></button>
                </div>
                <div className="recognition-photo-caption">
                  <div><span>READY TO ANALYZE</span><strong>{image?.name || 'Meal photo'}</strong></div>
                  <button type="button" className="text-button" onClick={() => document.getElementById('meal-image-input')?.click()}>Change photo</button>
                </div>
                <input id="meal-image-input" type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageChange} hidden />
              </div>
            ) : (
              <label className="upload-area recognition-upload-area">
                <span className="upload-icon-wrap"><Upload size={28} /></span>
                <h3>Add a meal photo</h3>
                <p>Choose a clear image showing the whole plate.</p>
                <span>JPG, PNG or WEBP · Maximum 8 MB</span>
                <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImageChange} hidden />
              </label>
            )}

            <div className="recognition-entry-panel">
              <span className="portion-kicker">YOUR MEAL, AT A GLANCE</span>
              <h3>Ready when you are</h3>
              <p>We’ll identify visible foods and estimate portions from the photo. You can review and adjust everything before saving.</p>
              <div className="recognition-promise-list">
                <span><i>01</i>Separate foods are listed individually</span>
                <span><i>02</i>Counts appear only for countable pieces</span>
                <span><i>03</i>Nutrition is looked up from your food catalog</span>
              </div>
              <button className="primary-button recognize-button" type="button" onClick={handleRecognition} disabled={!image || loading}>
                <Sparkles size={18} />Recognize food
              </button>
              {!image && <small className="recognition-action-hint">Add a meal photo to continue.</small>}
              <small className="recognition-action-hint">Image-based weights are estimates, not measurements.</small>
            </div>
          </div>
        )}

        {activeScreen === 'estimate' && (
          <>
            <div className="estimate-page-toolbar">
              <button type="button" className="text-button" onClick={() => { setActiveScreen('recognition'); setError('') }}>← Back to meal photo</button>
              <span>{image?.name || 'Meal image'}</span>
            </div>
            {loading && (
              <div className="estimate-loading-panel" role="status">
                <img src={preview} alt="Meal being analyzed" />
                <span className="estimate-loading-mark"><Sparkles size={20} /></span>
                <div><strong>Reading your meal…</strong><p>Identifying visible foods and estimating portions.</p></div>
              </div>
            )}
            {error && !result && <div className="recognition-error estimate-error" role="alert"><img src={preview} alt="Selected meal" /><div><strong>We couldn’t complete recognition</strong><p>{error}</p><button type="button" className="text-button" onClick={handleRecognition}>Try again</button></div></div>}
            {error && result && <p className="recognition-error" role="alert">{error}</p>}
            {result && (
              <>
            <div className="portion-workspace">
              <div className="portion-image-card">
                <img src={preview} alt="Uploaded meal" />
                <button className="remove-image" type="button" onClick={removeImage} aria-label="Remove image"><X size={18} /></button>
                <div className="portion-image-caption">
                  <span>UPLOADED MEAL</span>
                  <strong>{image?.name || 'Meal image'}</strong>
                </div>
              </div>

              <section className="portion-section" aria-labelledby="recognized-food-heading">
                <div className="portion-heading">
                  <div>
                    <span className="portion-kicker">PORTION ESTIMATE</span>
                    <h3 id="recognized-food-heading">Recognized food items</h3>
                  </div>
                  <span className="portion-food">{portions.length} {portions.length === 1 ? 'item' : 'items'}</span>
                </div>
                <p className="estimate-disclaimer">AI-estimated portions — please verify the quantities. A 2D photo cannot measure exact weight.</p>

                {!portions.length && (
                  <div className="unknown-food-notice" role="status">
                    {result.has_unidentified_foods
                      ? 'Some visible food could not be identified reliably. No name or nutrition was invented.'
                      : 'No food items were confidently identified in this image.'}
                  </div>
                )}

                {portions.map((item, index) => {
                  const nutrition = calculations[item.key] || null
                  const showSearch = Boolean(searchOpen[item.key]) || !item.food_id
                  return (
                    <article className="estimated-food-card" key={item.key}>
                      <div className="estimated-food-title">
                        <div>
                          <span className="portion-kicker">FOOD {index + 1} · {item.role}</span>
                          <h4>{item.name}</h4>
                          {item.description && <p>{item.description}</p>}
                        </div>
                        <label className="food-include-toggle">
                          <input type="checkbox" checked={item.included} onChange={(event) => updatePortion(item.key, { included: event.target.checked })} />
                          Include
                        </label>
                      </div>

                      {item.count != null ? (
                        <>
                          <div className="estimate-edit-row">
                            <label htmlFor={`count-${index}`}>Visible count{item.countUncertain ? ' · uncertain' : ''}</label>
                            <input
                              id={`count-${index}`}
                              type="number"
                              min="1"
                              max="100"
                              step="1"
                              value={item.count}
                              onChange={(event) => {
                                const typedValue = event.target.value === '' ? '' : Number(event.target.value)
                                const value = Number.isInteger(typedValue) && typedValue >= 1 && typedValue <= 100 ? typedValue : ''
                                const total = Number.isInteger(value) && value >= 1 && item.estimatedWeightPerItem
                                  ? String(value * item.estimatedWeightPerItem)
                                  : item.grams
                                updatePortion(item.key, { count: value, countSource: 'manual', countUncertain: false, grams: total, weightSource: 'adjusted' })
                              }}
                            />
                            <span>pieces</span>
                          </div>
                          <p className="portion-hint">{item.countSource === 'manual' ? 'Count entered by you.' : `Count confidence: ${item.countUncertain ? 'low · please verify' : (item.countConfidence || 'low')}.`}</p>
                        </>
                      ) : <p className="portion-hint">{item.countUncertain ? 'Visible piece count is uncertain; enter a weight manually.' : 'Individual piece counting does not apply to this portion.'}</p>}

                      <div className="estimate-edit-row">
                        <label htmlFor={`weight-${index}`}>Total estimated weight</label>
                        <input
                          id={`weight-${index}`}
                          type="number"
                          min="1"
                          max="3000"
                          step="1"
                          placeholder="Enter weight if estimate is unavailable"
                          value={item.grams}
                          onChange={(event) => updatePortion(item.key, { grams: event.target.value, weightSource: 'manual' })}
                        />
                        <span>g</span>
                      </div>
                      <p className="weight-estimate-note">
                        {item.weightSource === 'manual' ? 'Weight entered by you.' : item.weightSource === 'adjusted' ? 'AI estimate adjusted by your count.' : 'AI-estimated weight.'}
                        {' '}Estimation confidence: <strong>{item.weightConfidence}</strong>.
                        {item.weightNote ? ` ${item.weightNote}` : ''}
                      </p>

                      <div className="food-match-row">
                        <div>
                          <span className="portion-kicker">NUTRITION CATALOG</span>
                          <strong>{item.food_id ? item.food_name : 'Nutrition information unavailable'}</strong>
                          <small>Food identity confidence: {Math.round(item.identityConfidence * 100)}%</small>
                        </div>
                        <button type="button" className="text-button" onClick={() => setSearchOpen((current) => ({ ...current, [item.key]: !current[item.key] }))}>
                          {showSearch ? 'Hide search' : 'Choose catalog match'}
                        </button>
                      </div>

                      {showSearch && (
                        <form className="manual-food-search" onSubmit={(event) => handleFoodSearch(event, item)}>
                          <label htmlFor={`food-search-${index}`}>Find the closest food in the nutrition catalog</label>
                          <div>
                            <input
                              id={`food-search-${index}`}
                              value={searchQueries[item.key] || ''}
                              onChange={(event) => setSearchQueries((current) => ({ ...current, [item.key]: event.target.value }))}
                              placeholder={`Search for ${item.name}`}
                            />
                            <button type="submit" className="primary-button" disabled={searching[item.key] || !(searchQueries[item.key] || '').trim()}>
                              <Search size={15} />{searching[item.key] ? 'Searching…' : 'Search'}
                            </button>
                          </div>
                          {searchMessages[item.key] && <p>{searchMessages[item.key]}</p>}
                          {searchResults[item.key]?.length > 0 && (
                            <ul>{searchResults[item.key].map((food) => (
                              <li key={food.id}><button type="button" onClick={() => {
                                updatePortion(item.key, {
                                  food_id: food.id,
                                  food_name: food.name,
                                  catalogNutrition: {
                                    calories: food.calories_per_100g,
                                    protein: food.protein_per_100g,
                                    carbs: food.carbs_per_100g,
                                    fat: food.fat_per_100g,
                                    fiber: food.fiber_per_100g,
                                  },
                                  included: true,
                                })
                                setSearchOpen((current) => ({ ...current, [item.key]: false }))
                              }}>{food.name}</button></li>
                            ))}</ul>
                          )}
                        </form>
                      )}

                      {item.included && (
                        nutrition ? (
                          <div className="item-nutrition-preview">
                            <div><span>Calories</span><strong>{nutrition.calories} kcal</strong></div>
                            <div><span>Protein</span><strong>{nutrition.protein} g</strong></div>
                            <div><span>Carbs</span><strong>{nutrition.carbs} g</strong></div>
                            <div><span>Fat</span><strong>{nutrition.fat} g</strong></div>
                            <div><span>Fibre</span><strong>{nutrition.fiber} g</strong></div>
                          </div>
                        ) : !item.food_id ? (
                          <p className="unknown-food-notice">Choose a suitable catalog record to calculate nutrition. No values are generated for unmatched foods.</p>
                        ) : !isValidWeight(item.grams) ? (
                          <>
                            {item.catalogNutrition && (
                              <div className="catalog-nutrition-preview">
                                <div className="catalog-nutrition-heading">
                                  <strong>Catalog nutrition</strong>
                                  <span>per 100 g</span>
                                </div>
                                <div className="item-nutrition-preview">
                                  <div><span>Calories</span><strong>{item.catalogNutrition.calories == null ? '—' : `${Number(item.catalogNutrition.calories).toFixed(0)} kcal`}</strong></div>
                                  <div><span>Protein</span><strong>{item.catalogNutrition.protein == null ? '—' : `${Number(item.catalogNutrition.protein).toFixed(1)} g`}</strong></div>
                                  <div><span>Carbs</span><strong>{item.catalogNutrition.carbs == null ? '—' : `${Number(item.catalogNutrition.carbs).toFixed(1)} g`}</strong></div>
                                  <div><span>Fat</span><strong>{item.catalogNutrition.fat == null ? '—' : `${Number(item.catalogNutrition.fat).toFixed(1)} g`}</strong></div>
                                  <div><span>Fibre</span><strong>{item.catalogNutrition.fiber == null ? '—' : `${Number(item.catalogNutrition.fiber).toFixed(1)} g`}</strong></div>
                                </div>
                              </div>
                            )}
                            <p className="portion-hint">Enter a valid weight from 1 to 3000 g to calculate nutrition for this portion.</p>
                          </>
                        ) : calculationPending ? (
                          <p className="portion-hint">Recalculating nutrition from SQLite…</p>
                        ) : null
                      )}
                    </article>
                  )
                })}

                {calculationError && <p className="recognition-error" role="alert">{calculationError}</p>}

                {includedPortions.length > 0 && (
                  <div className="combined-nutrition">
                    <h4>Combined nutrition for included foods</h4>
                    {calculationPending ? (
                      <p className="portion-hint">Calculating from the selected catalog records…</p>
                    ) : hasCalculatedTotals ? (
                      <>
                        <p className="portion-hint">{allIncludedCalculated ? 'Calculated from your selected foods and weights.' : 'Current subtotal. Foods without a catalog match or valid weight are not included yet.'}</p>
                        <div className="item-nutrition-preview">
                          <div><span>Calories</span><strong>{totals.calories.toFixed(0)} kcal</strong></div>
                          <div><span>Protein</span><strong>{totals.protein.toFixed(1)} g</strong></div>
                          <div><span>Carbs</span><strong>{totals.carbs.toFixed(1)} g</strong></div>
                          <div><span>Fat</span><strong>{totals.fat.toFixed(1)} g</strong></div>
                          <div><span>Fibre</span><strong>{totals.fiber.toFixed(1)} g</strong></div>
                        </div>
                      </>
                    ) : (
                      <p className="portion-hint">The foods match catalog records, but no portion weights were returned for this image. Enter grams for an included food to calculate nutrition; the catalog values per 100 g are shown on each matched item.</p>
                    )}
                  </div>
                )}

                <div className="meal-log-section">
                  <h3>Review and save</h3>
                  <p className="portion-hint">Check each included food and its estimated weight before saving the log.</p>
                  <label htmlFor="mealType">Meal</label>
                  <select id="mealType" value={mealType} onChange={(event) => { setMealType(event.target.value); setLogMessage('') }}>
                    <option value="breakfast">Breakfast</option>
                    <option value="lunch">Lunch</option>
                    <option value="dinner">Dinner</option>
                    <option value="snack">Snack</option>
                  </select>
                  <button type="button" className="primary-button" onClick={handleSave} disabled={saving || calculationPending || !readyToSave}>
                    {saving ? 'Saving…' : `Save ${includedPortions.length || ''} included food${includedPortions.length === 1 ? '' : 's'} to log`}
                  </button>
                  {!readyToSave && includedPortions.length > 0 && <p className="portion-hint">Match each included food and enter a valid weight before saving.</p>}
                  {logMessage && <p className="log-success" role="status">{logMessage}</p>}
                </div>
              </section>
            </div>

            <button type="button" className="text-button recognition-retry" onClick={() => { resetResults(); setActiveScreen('recognition') }}>
              Choose a different meal photo
            </button>
              </>
            )}
          </>
        )}
      </div>

      <div className="recognition-tip">
        <Image size={22} />
        <div>
          <h3>Tips for better estimates</h3>
          <p>Use good lighting and show the full portion. Portion weights from a 2D image are estimates; use a scale or enter the weight for better accuracy.</p>
        </div>
      </div>
    </div>
  )
}

export default FoodRecognition
