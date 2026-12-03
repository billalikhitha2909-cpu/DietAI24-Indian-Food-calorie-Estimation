# PROJECT_STATUS.md — Calorie Counter

Last updated: **2026-12-03**

This is the short project status page. The full architecture, API documentation, database details, development instructions, and roadmap are maintained in [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).

---

## Summary

| Item | Status |
|---|---|
| Overall | Core workflow — photo → AI recognition → food selection → portion → nutrition calculation → food logging → dashboard — implemented |
| Frontend | React + Vite |
| Backend | FastAPI |
| Database | SQLite |
| AI model | CLIP ViT-B/32 |
| AI execution | CPU |
| Automated tests | Current test count not yet established for the React + FastAPI version |
| Manual testing | Core recognition, calculation, logging, and dashboard functionality previously verified |
| Version control | GitHub repository connection for the current project folder needs verification |
| Blockers | No confirmed blocking issue; additional integration testing required |

---

## What Works

| Area | Notes |
|---|---|
| Authentication | Backend authentication and user-specific data handling implemented |
| AI recognition | Image upload and food classification using CLIP ViT-B/32 |
| AI suggestions | Returns up to three food predictions with confidence information |
| Nutrition calculation | Calculates calories, protein, carbohydrates, fat, and fiber |
| Portion management | Supports quantity and gram-based inputs |
| Food logging | Saves food entries with meal types |
| Dashboard | Displays daily calories, remaining calories, calorie goal, macronutrients, and meal breakdown |
| History | Displays food logs with date filtering |
| Edit food logs | Backend update endpoint implemented |
| Delete food logs | Backend delete endpoint implemented |
| Profile | Retrieves and updates user information and daily calorie goal |
| API documentation | Available through FastAPI Swagger UI |

---

## Frontend Pages

| Page | File | Status |
|---|---|---|
| Food Recognition | `FoodRecognition.jsx` | Implemented and previously tested |
| Dashboard | `Dashboard.jsx` | Implemented and previously tested |
| History | `History.jsx` | Implemented; requires additional end-to-end testing |
| Profile | `Profile.jsx` | Implemented; frontend save operation needs verification |

---

## Backend API

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/predict` | POST | AI food recognition |
| `/api/calculate` | POST | Nutrition calculation |
| `/api/food-log` | POST | Save food entry |
| `/api/dashboard` | GET | Retrieve dashboard information |
| `/api/history` | GET | Retrieve food history |
| `/api/food-log/{log_id}` | PUT | Update food entry |
| `/api/food-log/{log_id}` | DELETE | Delete food entry |
| `/api/auth/me` | GET | Retrieve current user profile |
| `/api/user/profile` | PUT | Update user profile |
| `/api/user/goal` | PUT | Update calorie goal |

Additional authentication and food-management endpoints are available in the backend routes.

---

## Previously Verified Results

### AI Recognition
- Classifier manager imported successfully.
- CLIP model loaded successfully.
- Food image recognition tested.
- One previously recorded CPU prediction took approximately 0.675 seconds.

### Nutrition Calculation
- Food selection and portion calculation tested.
- Both quantity-based and gram-based inputs are supported.

### Dashboard
Previously displayed:
- 504 kcal consumed.
- 2,000 kcal daily goal.
- 1,496 kcal remaining.
- Protein: 13.7 g.
- Carbohydrates: 88.8 g.
- Fat: 9.6 g.
- Breakfast: 504 kcal.
- Recent meal: Plain Dosa, 240 g.

These are historical test values, not current account data.

### Profile
- Profile API appeared in Swagger.
- Profile update endpoint successfully updated test information.
- React profile page and styling were implemented.
- Complete frontend save workflow still requires verification.

---

## Known Limitations and Pending Verification

| Area | Current status |
|---|---|
| Food recognition accuracy | Informal testing performed; no reproducible accuracy benchmark established for the current version |
| Separate food detection | CLIP classifies the complete image; it does not independently locate multiple food items |
| Portion estimation | User enters the portion; AI does not estimate weight |
| Nutrition accuracy | Values are estimates based on the nutrition database |
| History editing | Requires frontend-to-backend testing |
| History deletion | Requires frontend-to-backend testing |
| Profile saving | Requires complete frontend-to-backend testing |
| Authentication | Complete registration, login, logout, and session behavior should be retested |
| Mobile responsiveness | Additional testing required |
| Security | Authentication, authorization, CORS, and input validation should be reviewed |
| GitHub | Correct remote repository for the current project folder has not yet been confirmed |

---

## Development Environment

| Component | Configuration |
|---|---|
| Operating system | Windows |
| Frontend | React + Vite |
| Backend | FastAPI |
| Python | 3.13 |
| Node.js | 24.15.0 |
| npm | 11.12.1 |
| Database | SQLite |
| AI model | openai/clip-vit-base-patch32 |
| Hardware | Intel Core i5, 8 GB RAM |
| GPU | No dedicated GPU |

---

## Run Commands

### 1. Start Backend

Run from the project root:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081
```

Backend:

`http://localhost:8081`

Swagger documentation:

`http://localhost:8081/docs`

### 2. Start Frontend

Open another PowerShell terminal:

```powershell
cd frontend
npm run dev
```

Frontend:

`http://localhost:5173`

### Important Configuration

Frontend API base URL:

```javascript
const API_BASE_URL = 'http://localhost:8081/api';
```

Use `localhost` consistently in the frontend and browser to avoid authentication cookie issues.

---

## Remaining Work

### High Priority
- Test complete registration and login workflows.
- Verify profile changes through the React frontend.
- Test history date filtering.
- Test editing food logs.
- Test deleting food logs.
- Run the current backend test suite.
- Verify user-specific data isolation.
- Test the complete application workflow.

### Medium Priority
- Improve mobile responsiveness.
- Review frontend validation and error messages.
- Verify dashboard calculations against database records.
- Review authentication and API security.
- Verify navigation between all pages.

### Academic Documentation
- Abstract.
- Introduction.
- Problem statement.
- Objectives.
- Existing and proposed systems.
- System architecture.
- UML diagrams.
- Database design.
- Module descriptions.
- Testing documentation.
- Screenshots.
- Results and conclusion.
- Future enhancements.
- Viva preparation.

---

## Important Project Preservation Instructions

The following resources must be preserved:

```text
instance/food_calorie.db
models/
```

- Do not delete or recreate the existing database unnecessarily.
- Do not delete the cached CLIP model.
- Back up the database before schema modifications.
- Do not commit database contents, model weights, credentials, or virtual environments to Git.
- Preserve the existing React + FastAPI architecture.
- Use **Calorie Counter** as the project name.

---

**Current development status:** The main application modules have been implemented. Core AI recognition, nutrition calculation, food logging, and dashboard functionality have previously been verified. The next priority is completing end-to-end testing of History, Profile, and Authentication, followed by a full regression test.
