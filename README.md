# StudyTrack — Personal Study Planner & Progress Tracker

StudyTrack is a Flask + MongoDB web app that helps students create study schedules, set daily goals, log study sessions, and track progress with streaks and completion charts.

## Tech Stack
- Python
- Flask
- MongoDB
- HTML/CSS
- JavaScript
- Chart.js
- bcrypt password hashing

## Features
- User registration and login
- Secure password hashing using bcrypt
- Create study topics and daily goals
- Log completed study sessions with time tracking
- Dashboard with completion percentage, total study time, streak count
- Weekly progress chart using Chart.js
- REST API endpoint for dashboard analytics

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/taqiuddinghori-rgb/StudyTrack.git
cd studytrack
```

### 2. Create virtual environment
```bash
python -m venv venv
```

Windows:
```bash
venv\Scripts\activate
```

Mac/Linux:
```bash
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create `.env`
Create a `.env` file in the root folder:

```env
MONGO_URI=mongodb://localhost:27017/studytrack
SECRET_KEY=your_secret_key_here
```

### 5. Run MongoDB locally
Make sure MongoDB is running on your system.

### 6. Run the app
```bash
python app.py
```

Open:
```text
http://127.0.0.1:5000
```

## Project Structure
```text
StudyTrack/
│── app.py
│── requirements.txt
│── .env.example
│── README.md
│── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── add_session.html
│── static/
│   ├── css/style.css
│   └── js/dashboard.js
```
