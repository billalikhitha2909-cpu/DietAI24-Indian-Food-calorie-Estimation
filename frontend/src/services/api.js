const API_ORIGIN = import.meta.env.VITE_API_ORIGIN || 'http://localhost:8081'
const API_BASE_URL = `${API_ORIGIN.replace(/\/$/, '')}/api`

function getApiError(data, fallback) {
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => (typeof item === 'string' ? item : item.msg || 'Invalid information'))
      .join(', ')
  }
  return data.detail || data.error || fallback
}

// ================================
// AUTHENTICATION
// ================================

export async function loginUser(email, password) {
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: email.trim(), password }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(getApiError(data, 'Unable to sign in'))
  }

  return data.user
}

export async function registerUser(name, email, password) {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name: name.trim(), email: email.trim(), password }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(getApiError(data, 'Unable to create your account'))
  }

  return data
}

export async function logoutUser() {
  const response = await fetch(`${API_BASE_URL}/auth/logout`, {
    method: 'POST',
    credentials: 'include',
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(getApiError(data, 'Unable to sign out'))
  }

  return data
}

// ================================
// FOOD RECOGNITION (CLIP)
// ================================

export async function predictFood(image) {
  const formData = new FormData()
  formData.append('file', image)

  const response = await fetch(`${API_BASE_URL}/predict`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Food recognition failed')
  }

  return data
}

// ================================
// GEMINI FOOD RECOGNITION
// ================================

export async function analyzeFood(image) {
  const formData = new FormData()
  formData.append('file', image)

  const response = await fetch(`${API_BASE_URL}/food/analyze`, {
    method: 'POST',
    credentials: 'include',
    body: formData,
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(
      data.detail || data.error || 'Food analysis failed'
    )
  }

  return data
}

// ================================
// NUTRITION CALCULATION
// ================================

export async function calculateNutrition(foodId, quantity, grams) {
  const response = await fetch(`${API_BASE_URL}/calculate`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      food_id: foodId,
      ...(grams ? { grams: Number(grams) } : { quantity: Number(quantity) }),
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Nutrition calculation failed')
  }

  return data
}

export async function calculateNutritionBatch(items) {
  const response = await fetch(`${API_BASE_URL}/calculate/batch`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ items }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || 'Nutrition calculation failed')
  return data
}

export async function searchFoods(query) {
  const params = new URLSearchParams({ q: query.trim() })
  const response = await fetch(`${API_BASE_URL}/foods?${params}`, {
    method: 'GET',
    credentials: 'include',
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || 'Food search failed')
  return data.foods || []
}

// ================================
// FOOD LOGGING
// ================================

export async function addFoodToLog(foodId, quantity, mealType, grams) {
  const response = await fetch(`${API_BASE_URL}/food-log`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      food_id: foodId,
      ...(grams ? { grams: Number(grams) } : { quantity: Number(quantity) }),
      meal_type: mealType,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to add food to log')
  }

  return data
}

export async function addFoodsToLog(items, mealType) {
  const response = await fetch(`${API_BASE_URL}/food-log/batch`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ meal_type: mealType, items }),
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || 'Failed to add foods to log')
  return data
}

// ================================
// DASHBOARD
// ================================

export async function getDashboardData() {
  const response = await fetch(`${API_BASE_URL}/dashboard`, {
    method: 'GET',
    credentials: 'include',
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to load dashboard')
  }

  return data
}

// ================================
// FOOD HISTORY
// ================================

export async function getFoodHistory(startDate, endDate) {
  const params = new URLSearchParams()

  if (startDate) params.append('from', startDate)
  if (endDate) params.append('to', endDate)

  const response = await fetch(
    `${API_BASE_URL}/history?${params.toString()}`,
    {
      method: 'GET',
      credentials: 'include',
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to load food history')
  }

  return data
}

// ================================
// UPDATE FOOD LOG
// ================================

export async function updateFoodLog(logId, quantity, mealType) {
  const response = await fetch(
    `${API_BASE_URL}/food-log/${logId}`,
    {
      method: 'PUT',
      credentials: 'include',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        quantity: Number(quantity),
        meal_type: mealType,
      }),
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to update food log')
  }

  return data
}

// ================================
// DELETE FOOD LOG
// ================================

export async function deleteFoodLog(logId) {
  const response = await fetch(
    `${API_BASE_URL}/food-log/${logId}`,
    {
      method: 'DELETE',
      credentials: 'include',
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to delete food log')
  }

  return data
}

// ================================
// USER PROFILE
// ================================

export async function getUserProfile() {
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    method: 'GET',
    credentials: 'include',
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || data.error || 'Failed to load profile')
  }

  return data
}

export async function updateUserProfile(name, dailyCalorieGoal) {
  const response = await fetch(`${API_BASE_URL}/user/profile`, {
    method: 'PUT',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      name: name.trim(),
      daily_calorie_goal: Number(dailyCalorieGoal),
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || data.error || 'Failed to update profile')
  }

  return data
}
