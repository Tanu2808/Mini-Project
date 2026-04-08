# 🎯 CareerGuide — AI-Powered Career Guidance System

> AI-driven skill gap analysis, job matching, and career path guidance using Spring Boot, Flask, and vanilla JavaScript.

---

## 📋 Table of Contents

- [System Architecture](#architecture)
- [What Was Added / Fixed](#gap-summary)
- [Setup & Installation](#setup)
- [Running the System](#running)
- [Environment Variables](#environment)
- [Database Setup](#database)
- [Project Structure](#structure)
- [API Reference](#api)
- [Sample Credentials](#credentials)

---

## System Architecture

```
Frontend (HTML/CSS/JS)  ──→  Spring Boot (port 8080)  ──→  Flask AI Service (port 5000)
                                        │                           │
                                        ↓                           ↓
                                   MySQL Database           Skills Ontology JSON
```

**Frontend**: Vanilla HTML5 + CSS3 + JavaScript (no framework)  
**Backend**: Spring Boot 3.2.4, Java 17, Spring Security (JWT), JPA  
**AI Service**: Flask 2.x + scikit-learn + spaCy (cosine similarity SGI)  
**Database**: MySQL 8.x

---

## What Was Added / Fixed

### Gaps Filled
| # | What Was Missing | What Was Implemented |
|---|---|---|
| 1 | `Course` entity/recommendations | `Course` entity, `CourseRepository`, `CourseService`, `CourseController` |
| 2 | Course seeding | 19 courses across 5 domains seeded in `DataLoader` |
| 3 | `Medical Writing` skill missing | Added to skill seed data |
| 4 | `profile.html` page | Full profile page with skill table + resume AI extractor |
| 5 | `courses.html` page | Course recommendation page with AI explanations |
| 6 | Skill extraction endpoint | `POST /api/skills/extract` (proxies to Flask) |
| 7 | CORS too restrictive | Updated to `allowedOriginPatterns("*")` for local dev |
| 8 | Nav bar missing links | Added Courses + Profile to all 7 HTML pages |
| 9 | `index.html` was blank | Added landing page with demo credentials |

### Already Working (Validated)
- ✅ JWT register/login, BCrypt, session-less auth
- ✅ Onboarding quiz → skill vector → recommendation generation
- ✅ SGI computation via cosine similarity (Flask)
- ✅ Job recommendations with explanations
- ✅ Skill gap view (RSL ranking)
- ✅ Career path stepper
- ✅ 30 jobs + 60+ skills seeded across 5 domains
- ✅ Test user pre-seeded

---

## Setup & Installation

### Prerequisites
| Tool | Version |
|------|---------|
| Java | 17+ |
| Maven | 3.8+ |
| Python | 3.9+ |
| MySQL | 8.0+ |

### 1. Clone / Open Project
```bash
cd "/home/Tanush/Mini Project"
```

### 2. Database Setup

Start MySQL and create the database:
```sql
CREATE DATABASE IF NOT EXISTS careerguide
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

> The schema is auto-created by Hibernate on first startup (`ddl-auto=update`).

Update credentials in `backend/src/main/resources/application.properties` if needed:
```properties
spring.datasource.username=root
spring.datasource.password=root
```

### 3. Flask AI Service Setup

```bash
cd "ai-service"
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Optional: download spaCy model for better NLP extraction
python -m spacy download en_core_web_sm
```

### 4. Spring Boot Setup

```bash
cd backend
mvn clean install -DskipTests
```

---

## Running

### Terminal 1: Start Flask AI Service
```bash
cd "ai-service"
source venv/bin/activate
python app.py
# Running on http://localhost:5000
```

### Terminal 2: Start Spring Boot Backend
```bash
cd backend
mvn spring-boot:run
# Running on http://localhost:8080
# Database will be seeded automatically on first run
```

### Terminal 3: Open Frontend
```bash
# Simply open frontend/index.html in your browser
# OR serve with a simple HTTP server:
cd frontend
python -m http.server 5500
# Then open http://localhost:5500/index.html
```

---

## Environment Variables

All configured in `backend/src/main/resources/application.properties`:

| Property | Default | Description |
|----------|---------|-------------|
| `spring.datasource.url` | `jdbc:mysql://localhost:3306/careerguide` | MySQL connection URL |
| `spring.datasource.username` | `root` | MySQL username |
| `spring.datasource.password` | `root` | MySQL password |
| `app.jwt.secret` | (embedded) | JWT signing secret — change in production |
| `app.jwt.expiration-ms` | `86400000` | JWT expiry (24h) |
| `app.ai.service.url` | `http://localhost:5000` | Flask AI service base URL |

---

## Database

### Schema (auto-created by Hibernate)

| Table | Description |
|-------|-------------|
| `users` | Registered users — id, email, full_name, domain, onboarding_complete |
| `skills` | Skill master list — id, name, category, domain, description |
| `jobs` | Job listings — id, title, company, domain, required_skills (JSON) |
| `courses` | Course catalog — id, title, provider, domain, level, skills_covered (JSON), url |
| `user_skills` | User ↔ Skill proficiency mapping — user_id, skill_id, proficiency_weight (0.0–1.0) |
| `recommendations` | Computed job recommendations — user_id, job_id, sgi_score, matched/missing skills, explanation |
| `career_paths` | Career path roadmaps — title, domain, skill_sequence (JSON) |

### Seeded Data (auto-loaded on first run)
- **60+ skills** across 5 domains
- **30 jobs** across 5 domains (6 per domain)
- **19 courses** across 5 domains
- **5 career paths**
- **1 test user**: `test@niet.co.in` / `Test@1234`

---

## Project Structure

```
Mini Project/
├── README.md
├── frontend/                   # Vanilla HTML + CSS + JS
│   ├── index.html              # Landing page
│   ├── login.html              # Authentication
│   ├── register.html           # User registration
│   ├── onboarding.html         # Skill assessment quiz
│   ├── dashboard.html          # Main dashboard
│   ├── recommendations.html    # Job recommendations (SGI)
│   ├── courses.html            # Course recommendations ← NEW
│   ├── skill-gap.html          # Skill gap analysis (RSL)
│   ├── career-path.html        # Career path stepper
│   ├── profile.html            # User profile + resume extractor ← NEW
│   ├── api.js                  # Shared API utility (JWT inject)
│   └── style.css               # Global dark theme stylesheet
│
├── backend/                    # Spring Boot
│   ├── pom.xml
│   └── src/main/java/com/careerguide/
│       ├── CareerGuidanceApplication.java
│       ├── DataLoader.java             # Seeds DB on startup
│       ├── config/
│       │   ├── AppConfig.java          # RestTemplate bean
│       │   ├── SecurityConfig.java     # JWT + CORS config
│       │   └── GlobalExceptionHandler.java
│       ├── controller/
│       │   ├── AuthController.java
│       │   ├── UserController.java     # +/api/skills/extract ← NEW
│       │   ├── OnboardingController.java
│       │   ├── SgiController.java
│       │   ├── RecommendationController.java
│       │   ├── JobController.java
│       │   ├── CareerPathController.java
│       │   └── CourseController.java   ← NEW
│       ├── service/
│       │   ├── AuthService.java
│       │   ├── UserService.java
│       │   ├── OnboardingService.java
│       │   ├── SgiService.java
│       │   ├── RecommendationService.java
│       │   ├── JobService.java
│       │   ├── CareerPathService.java
│       │   ├── CourseService.java      ← NEW
│       │   └── SkillExtractionService.java ← NEW
│       ├── entity/
│       │   ├── User.java, Skill.java, Job.java
│       │   ├── UserSkill.java, Recommendation.java
│       │   ├── CareerPath.java
│       │   └── Course.java             ← NEW
│       ├── repository/        (all JPA repositories)
│       ├── dto/ApiDtos.java   (+CourseRecommendationResponse) ← UPDATED
│       └── security/JwtUtil.java, JwtAuthFilter.java
│
└── ai-service/                 # Flask Python
    ├── app.py                  # /extract-skills, /analyze-gap, /recommend
    ├── requirements.txt
    └── skills_ontology.json    # ~100+ skills knowledge base
```

---

## API Reference

### Authentication
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login, get JWT |

### User & Skills
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/users/me` | Get user profile + skills |
| PUT | `/api/users/me/skills` | Update user's skills |
| POST | `/api/skills/extract` | Extract skills from text via AI |

### Onboarding
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/onboarding/quiz` | Submit skill assessment, generates first recommendations |

### Recommendations & SGI
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/recommendations` | Get stored job recommendations |
| POST | `/api/recommendations/refresh` | Recompute recommendations via Flask |
| GET | `/api/recommendations/{jobId}/explain` | Get explanation for a job |
| GET | `/api/sgi/{jobId}` | Compute SGI for a specific job |
| GET | `/api/skills/gap` | Get ranked list of missing skills |

### Courses
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/courses` | List all courses (optional `?domain=`) |
| GET | `/api/courses/recommendations` | Get course recommendations for current user |

### Jobs & Career Paths
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/jobs` | List all jobs (optional `?domain=`) |
| GET | `/api/jobs/{id}` | Get job by ID |
| GET | `/api/career-paths` | Get career paths (filtered to user's domain) |
| GET | `/api/career-paths/{id}` | Get specific career path |

### Flask AI Endpoints (port 5000)
| Method | Path | Input | Output |
|--------|------|-------|--------|
| POST | `/extract-skills` | `{text}` | `{skills_found: [{name, category, domain, confidence}]}` |
| POST | `/analyze-gap` | `{user_skills, job_requirements}` | `{sgi_score, matched_skills, missing_skills_ranked}` |
| POST | `/recommend` | `{user_id, user_skills, all_jobs, all_users}` | `{recommendations: [{job_id, sgi_score, explanation, ...}]}` |

---

## Sample Credentials

| Field | Value |
|-------|-------|
| Email | `test@niet.co.in` |
| Password | `Test@1234` |
| Domain | Information Technology |
| Skills pre-loaded | Python (80%), Java (70%), SQL (75%), Git (90%), REST APIs (65%), Docker (50%), ML (40%), Spring Boot (60%) |

---

## End-to-End User Flow

```
1. Register → POST /api/auth/register
2. Onboarding Quiz → POST /api/onboarding/quiz (triggers AI recommendation generation)
3. Dashboard → GET /api/recommendations + /api/users/me + /api/skills/gap
4. Job Recommendations → GET /api/recommendations (with explanations)
5. Course Recommendations → GET /api/courses/recommendations
6. Skill Gap → GET /api/skills/gap (ranked missing skills)
7. Career Path → GET /api/career-paths (domain-filtered stepper)
8. Profile → GET /api/users/me + POST /api/skills/extract (resume AI)
```
