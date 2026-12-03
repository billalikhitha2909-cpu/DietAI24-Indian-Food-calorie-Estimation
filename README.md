# AI-Based Indian Food Calorie Counter

An AI-powered food recognition and calorie tracking application designed primarily for Indian foods.

Users can upload a food image, allow the AI model to identify the food, select the correct food suggestion, specify the portion size, and calculate its nutritional values.

The application tracks daily food consumption and displays calorie and nutrient information through an interactive dashboard.

**The application runs on an ordinary laptop using CPU inference. A dedicated GPU is not required.**

> **Academic demonstration:** Calorie and nutrient values are approximate estimates based on typical food compositions and portion sizes. They are not medical or dietary advice.

---

## 1. Key Features

### AI Food Recognition
- Upload a food image for AI-based food identification.
- Uses pretrained CLIP ViT-B/32 for zero-shot food classification.
- Displays the top 3 predicted food suggestions.
- Shows food confidence information.
- Allows users to select the correct food.

### Nutrition Calculation
- Calculates calories, protein, carbohydrates, fat and fiber.
- Supports portion-based and gram-based calculations.
- Uses nutritional information stored in the food database.
- Calculates nutrition according to the selected portion size.

### Food Logging
- Add recognized foods to the food log.
- Select meal types:
  - Breakfast
  - Lunch
  - Dinner
  - Snack
- Save food quantities and nutritional information.
- Edit or delete existing food entries.

### Dashboard
- Displays daily calorie consumption.
- Shows the daily calorie goal and remaining calories.
- Displays protein, carbohydrates, fat and fiber.
- Provides meal-wise calorie breakdown.
- Shows recent food entries.

### Food History
- View previously logged meals.
- Filter food logs by date.
- Edit food quantities and meal types.
- Delete food log entries.

### User Profile
- View and update personal information.
- Update the daily calorie goal.
- Manage profile information.

---

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js |
| Frontend build tool | Vite |
| Programming language | JavaScript |
| UI styling | CSS |
| Icons | Lucide React |
| Backend | Python, FastAPI |
| API communication | REST API |
| AI model | CLIP ViT-B/32 |
| Deep learning framework | PyTorch |
| Database | SQLite |
| Authentication | JWT-based authentication |
| Image processing | Pillow |
| API documentation | Swagger UI |

---

## 3. AI Model

The application uses the pretrained CLIP ViT-B/32 model for zero-shot food recognition.

CLIP compares image representations with food descriptions to identify likely food categories.

**AI recognition workflow:**

1. User uploads a food image.
2. Backend validates and processes the image.
3. The CLIP model analyzes the image.
4. The model generates food predictions.
5. The top 3 suggestions are returned to the frontend.
6. User confirms the food.
7. The application calculates its nutritional values.

The model runs on the CPU, so a dedicated GPU is not required.

The first application startup may require downloading the pretrained model. Once downloaded and cached, subsequent startups can use the local model.

---

## 4. System Requirements

| Requirement | Recommended |
|---|---|
| Python | 3.11 or newer |
| Node.js | Compatible with Vite |
| npm | Installed with Node.js |
| RAM | 8 GB |
| GPU | Not required |
| Database | SQLite |
| Internet | Required for initial installation and model download |

---

## 5. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/billalikhitha2909-cpu/DietAI24-Indian-Food-calorie-Estimation.git
```

Navigate into the project directory:

```bash
cd DietAI24-Indian-Food-calorie-Estimation
```

### Step 2: Create a Python Virtual Environment

```powershell
python -m venv .venv
```

Activate the environment:

```powershell
.venv\Scripts\activate
```

If PowerShell blocks script execution, use:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Alternatively, use the virtual environment's Python executable directly.

### Step 3: Install Backend Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Install Frontend Dependencies

Open a terminal in the project directory and run:

```powershell
cd frontend
npm install
```

Return to the project root when finished:

```powershell
cd ..
```

---

## 6. Running the Application

The application has two separate components: FastAPI backend and React frontend.

Both must be running.

### Terminal 1: Start FastAPI Backend

From the project root:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8081
```

Backend URL:

```text
http://localhost:8081
```

Swagger API documentation:

```text
http://localhost:8081/docs
```

The backend initializes the AI classifier during application startup.

### Terminal 2: Start React Frontend

Open another terminal:

```powershell
cd frontend
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

Open the frontend in your browser and register or log in to use the application.

---

## 7. Backend API Endpoints

The FastAPI backend exposes REST API endpoints for authentication, food recognition, nutrition calculation, food logging, history and user management.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a new user |
| POST | `/api/auth/login` | Authenticate user |
| GET | `/api/auth/me` | Get current user |
| POST | `/api/auth/logout` | Log out |
| POST | `/api/predict` | Recognize food using AI |
| POST | `/api/calculate` | Calculate food nutrition |
| POST | `/api/food-log` | Add food to daily log |
| GET | `/api/dashboard` | Retrieve dashboard data |
| GET | `/api/history` | Retrieve food history |
| PUT | `/api/food-log/{log_id}` | Update a food log |
| DELETE | `/api/food-log/{log_id}` | Delete a food log |
| PUT | `/api/user/goal` | Update daily calorie goal |
| PUT | `/api/user/profile` | Update user profile |

Interactive API documentation is available at:

`http://localhost:8081/docs`

---

## 8. Project Structure

```text
DietAI24-FINAL/
│
├── backend/
│   └── app/
│       ├── core/
│       │   └── config.py
│       │
│       ├── database/
│       │   ├── connection.py
│       │   └── repository.py
│       │
│       ├── routes/
│       │   ├── auth.py
│       │   ├── foods.py
│       │   ├── predict.py
│       │   ├── calculation.py
│       │   ├── food_logs.py
│       │   ├── food_log_manage.py
│       │   ├── dashboard.py
│       │   ├── history.py
│       │   └── user.py
│       │
│       ├── schemas/
│       ├── services/
│       │   ├── auth.py
│       │   ├── classifier_manager.py
│       │   └── image_processor.py
│       │
│       └── main.py
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       │   ├── Navbar.jsx
│       │   ├── Sidebar.jsx
│       │   └── StatCard.jsx
│       │
│       ├── pages/
│       │   ├── Dashboard.jsx
│       │   ├── FoodRecognition.jsx
│       │   ├── History.jsx
│       │   └── Profile.jsx
│       │
│       ├── services/
│       │   └── api.js
│       │
│       ├── App.jsx
│       ├── App.css
│       └── main.jsx
│
├── database/
├── instance/
├── models/
├── routes/
├── services/
├── static/
├── templates/
├── tests/
│
├── app.py
├── config.py
├── requirements.txt
├── pytest.ini
├── README.md
└── LICENSE
```

**Note:** The repository also retains files from the earlier Flask implementation. The current React interface communicates with the FastAPI backend.

---

## 9. Database

The application uses SQLite for persistent storage.

The database stores information such as:

- User accounts
- Food information
- Nutritional values
- Food log entries
- Daily calorie goals

Database location:

```text
instance/food_calorie.db
```

The database and user-uploaded files are excluded from GitHub to protect local application data.

---

## 10. Testing

The backend includes automated tests.

Run the test suite from the project root:

```powershell
python -m pytest
```

---

## 11. Important Notes

- The application supports CPU-based AI inference.
- A dedicated GPU is not required.
- The AI model is downloaded and cached locally.
- The SQLite database is maintained locally.
- The frontend and backend must both be running.
- Authentication uses HTTP cookies, so frontend API requests include credentials.
- Nutritional values are estimates and may differ depending on ingredients, preparation methods and portion sizes.

---

## 12. Future Enhancements

- Improve food recognition accuracy.
- Expand the Indian food database.
- Add whole-plate multi-food recognition.
- Improve nutritional analysis.
- Add more dashboard visualizations.
- Improve mobile responsiveness.
- Add downloadable nutrition reports.

---

## 13. License

This project is available under the MIT License.

---

**Developed as an academic project: AI-Based Indian Food Calorie Counter.**
