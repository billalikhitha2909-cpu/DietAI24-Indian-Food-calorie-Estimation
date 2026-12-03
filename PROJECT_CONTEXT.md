# PROJECT_CONTEXT.md — Calorie Counter

> **Project:** AI Food Calorie Counter Using Food Images  
> **Project name:** Calorie Counter  
> **Current architecture:** React + FastAPI + SQLite + CLIP  
> **Last updated:** 3 December 2026  
>
> This document is the handover reference for continuing development of the Calorie Counter project. It records the current architecture, implemented functionality, setup instructions, verified behavior, and remaining work.
>
> **Important:** Do not assume that a feature is fully verified just because its code exists. Testing status is explicitly identified below.

---

# 1. Project Overview

Calorie Counter is an AI-powered food calorie tracking application.

Users can upload food images, allow an AI model to recognize food items, calculate nutritional values based on portion size, and record meals.

The application also provides a dashboard, food history, and profile management.

### Main objectives

- Recognize food items using AI.
- Display predicted food suggestions.
- Calculate calories and macronutrients.
- Allow users to specify food quantities.
- Record meals by meal type.
- Track daily calorie consumption.
- View previous food logs.
- Edit and delete food entries.
- Manage personal profile and daily calorie goals.

---

# 2. Technology Stack

## Frontend

- React
- Vite
- JavaScript
- React Router DOM
- Lucide React icons
- CSS

## Backend

- Python
- FastAPI
- Uvicorn
- SQLite
- Python standard library `sqlite3`
- JWT-based authentication
- Werkzeug password hashing
- Pydantic / FastAPI request validation

## AI / Machine Learning

- PyTorch
- Hugging Face Transformers
- CLIP model: `openai/clip-vit-base-patch32`
- CPU-based inference

The application uses CLIP for zero-shot food classification. It does not currently train or fine-tune the model.

## Database

- SQLite
- Existing nutrition database contains 73 food entries.
- Existing database location: `instance/food_calorie.db`.

---

# 3. Project Structure

The project has a separate frontend and backend.

```text
DietAI24-FINAL/
│
├── backend/
│   └── app/
│       ├── main.py
│       │
│       ├── core/
│       │
│       ├── database/
│       │   ├── connection.py
│       │   └── repository.py
│       │
│       ├── routes/
│       │   ├── auth.py
│       │   ├── foods.py
│       │   ├── calculation.py
│       │   ├── food_logs.py
│       │   ├── food_log_manage.py
│       │   ├── history.py
│       │   ├── dashboard.py
│       │   ├── user.py
│       │   └── predict.py
│       │
│       └── services/
│           └── auth.py
│
├── frontend/
│   ├── src/
│   │   ├── services/
│   │   │   └── api.js
│   │   │
│   │   ├── components/
│   │   │
│   │   ├── pages/
│   │   │   ├── FoodRecognition.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── History.jsx
│   │   │   └── Profile.jsx
│   │   │
│   │   ├── App.jsx
│   │   └── ...
│   │
│   ├── package.json
│   └── ...
│
├── instance/
│   └── food_calorie.db
│
├── models/
│   └── Cached model files
│
└── PROJECT_CONTEXT.md
```

This is a representative structure. Check the actual repository before creating, renaming, or deleting files.

---

# 4. Application Setup

## Requirements

- Python
- Node.js and npm
- Windows PowerShell
- Internet connection for installing dependencies and downloading the model if it is not cached.

The development environment previously used:

- Node.js 24.15.0
- npm 11.12.1
- Python 3.13

## Start the Backend

Open PowerShell in the project root:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081
```

Backend address:

```text
http://localhost:8081
```

Swagger API documentation:

```text
http://localhost:8081/docs
```

**Important:** Port 8081 is being used because attempts to use ports 8000 and 8080 encountered Windows `WinError 10013`.

## Start the Frontend

Open another PowerShell terminal:

```powershell
cd frontend
npm run dev
```

Frontend address:

```text
http://localhost:5173
```

Keep both development servers running while using the application.

---

# 5. Backend API Configuration

The frontend API configuration is located at:

```text
frontend/src/services/api.js
```

Current API base URL:

```javascript
const API_BASE_URL = 'http://localhost:8081/api';
```

The frontend uses cookie-based authentication requests with:

```javascript
credentials: 'include'
```

The backend CORS configuration allows:

```text
http://localhost:5173
```

Credentials are enabled.

**Important:** Use `localhost` consistently in the frontend and browser. Mixing `localhost` and `127.0.0.1` caused authentication problems during earlier testing.

---

# 6. Implemented Backend Functionality

## 6.1 Authentication

Authentication functionality is handled through the authentication routes and service.

The backend includes:

- User authentication.
- Password hashing.
- JWT-based authentication.
- Current-user authentication dependency.
- User-specific data access.

The exact registration, login, and logout request schemas should be checked in the current authentication route before making changes.

## 6.2 AI Food Recognition

Endpoint:

```http
POST /api/predict
```

Request:

- Multipart form data.
- Image field name: `file`.
- Requires authentication.

The prediction response includes:

- Success status.
- User ID.
- Filename.
- Food classification status.
- Food probability.
- Confidence level.
- Top-three predictions.
- Food IDs.
- Food names.
- Prediction confidence.
- Suggested food information.
- Prediction execution time.

The classifier is loaded during application startup through the FastAPI lifespan process.

The model runs on the CPU.

**Previously verified:** The classifier manager imported successfully, and food recognition was tested successfully. One recorded prediction took approximately 0.675 seconds.

## 6.3 Nutrition Calculation

Endpoint:

```http
POST /api/calculate
```

The calculation endpoint accepts:

- Food ID.
- Quantity or grams.

Exactly one portion input must be provided.

Validation limits:

| Input | Minimum | Maximum |
|---|---:|---:|
| Quantity | 0.25 servings | 20 servings |
| Grams | 1 g | 3000 g |

The backend calculates nutritional values using the selected food's database information.

Returned nutritional information includes:

- Calories
- Protein
- Carbohydrates
- Fat
- Fiber

## 6.4 Food Logging

Endpoint:

```http
POST /api/food-log
```

The endpoint accepts:

- Food ID.
- Meal type.
- Quantity or grams.
- Optional prediction ID.

Supported meal types:

```text
breakfast
lunch
dinner
snack
```

The backend recalculates nutritional values before saving the food log.

This prevents the frontend from being the trusted source of nutritional calculations.

## 6.5 Dashboard

Endpoint:

```http
GET /api/dashboard
```

The dashboard provides:

- Daily calorie consumption.
- Remaining calories.
- Daily calorie goal.
- Percentage of calorie goal consumed.
- Protein consumption.
- Carbohydrate consumption.
- Fat consumption.
- Meal-wise calorie breakdown.
- Last seven days of calorie information.
- Recent food entries.
- Energy distribution.

The endpoint supports an optional date parameter.

**Previously verified:** The React dashboard successfully displayed calorie totals, remaining calories, macronutrients, meal breakdown, and recent meals.

## 6.6 Food History

Endpoint:

```http
GET /api/history?from=YYYY-MM-DD&to=YYYY-MM-DD
```

Features:

- Retrieve food logs within a date range.
- Default range: last seven days.
- Maximum range: 31 days.
- View previous meals.
- Filter by dates.

The React History page includes date filters and controls for editing and deleting food entries.

## 6.7 Edit and Delete Food Logs

Update:

```http
PUT /api/food-log/{log_id}
```

Delete:

```http
DELETE /api/food-log/{log_id}
```

The backend verifies that users can only manage their own food entries.

The update operation supports changes to quantity and meal type.

## 6.8 User Profile

Retrieve profile:

```http
GET /api/auth/me
```

Update profile:

```http
PUT /api/user/profile
```

Update calorie goal:

```http
PUT /api/user/goal
```

Profile functionality includes:

- Display name.
- Email.
- Daily calorie goal.
- Edit profile information.
- Update calorie goal.
- Save changes.

Daily calorie goal validation:

```text
Minimum: 800 kcal
Maximum: 5000 kcal
```

**Previously verified:** The profile update endpoint appeared in Swagger and successfully updated profile information.

A test update changed the account name to `Test Profile` and the calorie goal to `2200`. Check whether these values should be restored to the user's intended settings.

---

# 7. Frontend Pages

## 7.1 Food Recognition

File:

```text
frontend/src/pages/FoodRecognition.jsx
```

Features:

- Upload food image.
- Preview selected image.
- Recognize food using AI.
- Display top-three predictions.
- Select food.
- Enter quantity.
- Calculate nutrition.
- Select meal type.
- Add food to food log.

**Previously verified:** Image recognition and nutrition calculation were tested successfully.

## 7.2 Dashboard

File:

```text
frontend/src/pages/Dashboard.jsx
```

Features:

- Daily calorie summary.
- Calorie goal progress.
- Remaining calories.
- Macronutrient information.
- Meal breakdown.
- Recent food logs.
- Quick actions.
- Dashboard refresh.

**Previously verified:** Dashboard information loaded successfully from the backend.

## 7.3 History

File:

```text
frontend/src/pages/History.jsx
```

Features:

- Date filtering.
- Food log listing.
- Edit food entries.
- Delete food entries.
- Refresh history.

**Testing status:** Implementation exists. Complete end-to-end testing is still required.

## 7.4 Profile

File:

```text
frontend/src/pages/Profile.jsx
```

Features:

- Retrieve user profile.
- Display name and email.
- Display calorie goal.
- Edit name.
- Edit calorie goal.
- Validate input.
- Save changes.
- Display success and error messages.

**Previously verified:** Profile page and CSS were added, and the user approved the appearance. The frontend save operation still needs explicit end-to-end verification.

---

# 8. Frontend API Service

File:

```text
frontend/src/services/api.js
```

The API service contains the following functions:

```javascript
predictFood()
calculateNutrition()
addFoodToLog()
getDashboardData()
getFoodHistory()
updateFoodLog()
deleteFoodLog()
getUserProfile()
updateUserProfile()
```

These functions connect the React frontend to the FastAPI backend.

When adding new frontend functionality, prefer using this API service rather than writing separate fetch requests throughout components.

---

# 9. Database and AI Model Preservation

Existing important resources:

```text
instance/food_calorie.db
models/
```

The database contains an existing nutrition dataset with 73 food entries.

The cached CLIP model occupies approximately 605 MB.

### Critical instructions

Do not:

- Delete the existing SQLite database.
- Recreate the database unnecessarily.
- Delete the cached model.
- Replace the nutrition dataset without checking existing records.
- Run destructive database migrations without a backup.
- Commit private database contents or model weights to Git.

Before database schema modifications, create a backup.

---

# 10. Hardware and Performance

Previously reported development hardware:

- 8 GB RAM.
- Intel Core i5 processor.
- No dedicated GPU.
- CPU-based model inference.

The application should be developed and tested with these resource limitations in mind.

Avoid unnecessarily loading multiple copies of the CLIP model.

---

# 11. Testing Status

The following items have been tested during development:

| Feature | Status |
|---|---|
| Backend startup | Previously verified |
| Classifier manager import | Verified |
| AI food recognition | Previously verified |
| Nutrition calculation | Previously verified |
| Food logging | Previously verified |
| Dashboard API and frontend | Previously verified |
| Profile API update | Previously verified |
| Profile frontend appearance | Reviewed |
| History frontend | Needs end-to-end testing |
| History edit operation | Needs end-to-end testing |
| History delete operation | Needs end-to-end testing |
| Profile frontend save | Needs end-to-end testing |
| Complete authentication flow | Re-test |
| Full regression test suite | Current result not established |

Do not report a test count until the current test suite has actually been executed.

---

# 12. Git and GitHub Status

The current working folder previously did not contain a `.git` directory.

A separate repository URL was identified in an earlier Flask project handover:

```text
https://github.com/rolenson26/Calorie-Counter
```

However, it has not yet been established that this repository is the correct remote for the current React + FastAPI project.

### Before connecting GitHub

1. Verify that the remote repository exists and is accessible.
2. Confirm that it is the intended Calorie Counter repository.
3. Inspect the current project folder.
4. Check `.gitignore`.
5. Ensure databases, model weights, virtual environments, credentials, and generated files are excluded.
6. Only then initialize or connect Git.

Never overwrite an existing repository or push unrelated project files without confirmation.

---

# 13. Remaining Work

## High Priority

- Test the complete registration and login flow.
- Verify profile updates from the React frontend.
- Test history date filters.
- Test editing food logs.
- Test deleting food logs.
- Verify that all API endpoints enforce user ownership.
- Run the complete backend test suite.
- Test the complete frontend-to-backend workflow.

## Medium Priority

- Improve frontend validation and error handling.
- Review responsive design for mobile devices.
- Verify dashboard calculations against database records.
- Check navigation between all pages.
- Review API response consistency.
- Review security and authentication behavior.

## Documentation

Prepare academic project documentation:

- Abstract.
- Introduction.
- Problem statement.
- Objectives.
- Existing system.
- Proposed system.
- System architecture.
- Technology stack.
- Module descriptions.
- Database design.
- UML diagrams.
- Data flow diagram.
- Testing documentation.
- Screenshots.
- Results.
- Conclusion.
- Future enhancements.

---

# 14. Development Rules for Future Changes

When continuing this project:

1. Preserve the existing React + FastAPI architecture.
2. Do not revert to Flask unless explicitly requested.
3. Use the project name **Calorie Counter**.
4. Preserve existing database records.
5. Preserve the cached CLIP model.
6. Avoid unnecessary changes to working functionality.
7. Validate calculations on the backend.
8. Maintain user-specific data isolation.
9. Keep frontend API calls in the API service where practical.
10. Test each feature after modifying it.
11. Provide complete replacement files when a full-file replacement is necessary.
12. Give beginner-friendly Windows PowerShell instructions.
13. Make changes incrementally and verify each step before moving forward.
14. Clearly distinguish verified features from untested implementations.

---

# 15. Current Development Configuration

| Component | Configuration |
|---|---|
| Project | Calorie Counter |
| Frontend | React + Vite |
| Frontend port | 5173 |
| Backend | FastAPI |
| Backend port | 8081 |
| Database | SQLite |
| AI model | CLIP ViT-B/32 |
| Model execution | CPU |
| API documentation | `/docs` |
| Frontend API base | `http://localhost:8081/api` |
| Frontend URL | `http://localhost:5173` |
| Database path | `instance/food_calorie.db` |

---

**End of Project Context**
