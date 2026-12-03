const API_BASE_URL = 'http://localhost:8081/api'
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
export async function calculateNutrition(foodId, quantity) {
  const response = await fetch(`${API_BASE_URL}/calculate`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      food_id: foodId,
      quantity: quantity,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Nutrition calculation failed')
  }

  return data
}
export async function addFoodToLog(foodId, quantity, mealType) {
  const response = await fetch(`${API_BASE_URL}/food-log`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      food_id: foodId,
      quantity: Number(quantity),
      meal_type: mealType,
    }),
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to add food to log')
  }

  return data
}export async function getDashboardData() {
  const response = await fetch(`${API_BASE_URL}/dashboard`, {
    method: 'GET',
    credentials: 'include',
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.error || 'Failed to load dashboard')
  }

  return data
}export async function getFoodHistory(startDate, endDate) {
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
}// ================================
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