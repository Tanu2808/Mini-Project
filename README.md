# 🎯 CareerGuide — AI-Powered Career Guidance System

> AI-driven skill gap analysis, job matching, and career path guidance using Spring Boot, Flask, and Vanilla JavaScript.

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
Frontend (Vanilla JS/HTML/CSS)  ──→  Spring Boot (port 8080)  ──→  Flask AI Service (port 5000)
                                              │                             │
                                              ↓                             ↓
                                       H2 / MySQL DB              TF-IDF models + O*NET JSON
```

**Frontend**: Vanilla HTML5 + CSS3 + JavaScript (no framework, 9 pages)  
**Backend**: Spring Boot 3.2.4, Java 17, Spring Security (JWT), JPA  
**AI Service**: Flask 3.x + scikit-learn (TF-IDF + NearestNeighbors CF) + spaCy  
**Database**: H2 in-memory (local dev) / MySQL 8.0 (Docker)  
**Containerisation**: Docker Compose (4 services: mysql, ai-service, backend, frontend-nginx)

---

## What Was Added / Fixed

### Gaps Filled (Paper–Code Alignment)
| # | Paper Claim | Implementation |
|---|---|---|
| 1 | Course entity/recommendations | `Course` entity, `CourseService`, `CourseController` seeded with 19 courses |
| 2 | spaCy NER skill extraction | spaCy NER + pattern matching against ontology in `/extract-skills` |
| 3 | TF-IDF from real job descriptions | `data_pipeline.py` builds `TfidfVectorizer(max_features=5000)` from LinkedIn CSV |
| 4 | Hybrid = cosine SGI + CF | `NearestNeighbors(k=10, metric='cosine')` on `user_profiles.json`; `0.6×cosine + 0.4×CF` |
| 5 | O*NET skills ontology | `build_onet_ontology.py` reads O*NET 28.0 Skills.txt |
| 6 | Evaluation metrics | `evaluate.py` computes P@5, R@5, MAP, SGI MAE, Cold-start P@5 |
| 7 | Docker Compose (4 services) | `docker-compose.yml` + Dockerfiles for ai-service and backend |
| 8 | User interaction logging | `UserInteraction` entity, `POST /api/interactions`, async SGI refresh |
| 9 | Frontend framework | Vanilla JS (no React migration — paper updated to reflect actual stack) |

### Already Working
- ✅ JWT register/login, BCrypt, stateless auth
- ✅ Onboarding quiz → skill vector → recommendations
- ✅ SGI computation (cosine SGI via Flask `/analyze-gap`)
- ✅ Career path stepper
- ✅ 30 jobs + 60+ skills across 5 domains (seeded)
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
# Open directly in browser:
open frontend/index.html

# OR serve with a simple HTTP server (avoids CORS for file://)
cd frontend && python -m http.server 5500
# → open http://localhost:5500/index.html
```

---

## 🐳 Docker Compose (All 4 Services)

```bash
# Build and start all services
docker-compose up --build

# Access:
#   Frontend  → http://localhost:3000
#   Backend   → http://localhost:8080
#   AI Service→ http://localhost:5000/health

# After startup, run the data pipeline inside the container:
docker-compose exec ai-service python data_pipeline.py --input data/ --output data/
```

> **First run note**: MySQL takes ~30 s to initialise. The backend will retry automatically.

### Optional environment overrides (`.env` file at repo root)
```env
MYSQL_ROOT_PASSWORD=mysecretpw
APP_JWT_SECRET=yourbase64secret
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

## 🔬 Running Experiments

These steps reproduce the evaluation metrics reported in the paper.

### Step 1 — Download Real Data (required for paper-replicable metrics)

| Dataset | Source | Save as |
|---|---|---|
| LinkedIn Job Postings 2024 | [Kaggle — arshkon/linkedin-job-postings](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings) | `ai-service/data/linkedin_jobs.csv` |
| O*NET 28.0 Skills DB | [onetcenter.org/database.html](https://www.onetcenter.org/database.html) → Skills.txt | `ai-service/data/onet_skills.csv` |

> If these files are absent the pipeline runs with **synthetic fallback data** and prints a clear warning.  
> Metrics on synthetic data will **not** match paper claims.

### Step 2 — Build the O*NET Ontology (optional, replaces skills_ontology.json)
```bash
cd ai-service
source venv/bin/activate
python build_onet_ontology.py --skills data/Skills.txt --output skills_ontology.json
```

### Step 3 — Run the Data Pipeline
```bash
cd "Mini Project"   # repo root
python ai-service/data_pipeline.py --input ai-service/data/ --output ai-service/data/
# Produces:
#   ai-service/data/processed_jobs.json    (TF-IDF weighted job records)
#   ai-service/data/user_profiles.json     (500 synthetic profiles + Jaccard ground truth)
#   ai-service/models/tfidf_vectorizer.pkl (fitted TF-IDF vectorizer)
```

### Step 4 — Start Flask Service
```bash
cd ai-service && source venv/bin/activate && python app.py
```

### Step 5 — Run Evaluation
```bash
python ai-service/evaluate.py
# Prints Precision@5, Recall@5, MAP, SGI MAE, Cold-start P@5
# Saves: ai-service/data/evaluation_results.json
#         ai-service/data/eval_chart.png
```

> To reproduce paper metrics, real LinkedIn + O*NET data must be used (Step 1).
> Run `python ai-service/evaluate.py` to see the actual measured values.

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
| `recommendations` | Computed recommendations — sgi_score, cf_score, hybrid_score, matched/missing skills |
| `user_interactions` | VIEW / APPLY / COMPLETE_COURSE events (drives async SGI refresh) |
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
├── docker-compose.yml              # 4-service Docker Compose
├── nginx.conf                      # Nginx reverse-proxy config
├── frontend/                       # Vanilla HTML5 + CSS3 + JavaScript
│   ├── index.html                  # Landing page
│   ├── login.html / register.html
│   ├── onboarding.html             # Skill assessment
│   ├── dashboard.html              # Main dashboard
│   ├── recommendations.html        # Hybrid job recommendations
│   ├── courses.html
│   ├── skill-gap.html
│   ├── career-path.html
│   ├── profile.html
│   ├── api.js                      # Shared API utility (JWT inject)
│   └── style.css
│
├── backend/                        # Spring Boot 3.2.4 / Java 17
│   ├── Dockerfile                  # Multi-stage Maven → JRE image
│   ├── pom.xml
│   └── src/main/java/com/careerguide/
│       ├── CareerGuidanceApplication.java
│       ├── DataLoader.java
│       ├── config/
│       │   ├── AppConfig.java          # RestTemplate + @EnableAsync
│       │   ├── SecurityConfig.java     # JWT + CORS
│       │   └── GlobalExceptionHandler.java
│       ├── controller/
│       │   ├── AuthController.java
│       │   ├── UserController.java
│       │   ├── OnboardingController.java
│       │   ├── SgiController.java
│       │   ├── RecommendationController.java  # +POST /api/interactions
│       │   ├── JobController.java
│       │   ├── CareerPathController.java
│       │   └── CourseController.java
│       ├── entity/
│       │   ├── User, Skill, Job, Course, CareerPath
│       │   ├── UserSkill, Recommendation    # +cfScore, hybridScore
│       │   └── UserInteraction              # VIEW/APPLY/COMPLETE_COURSE
│       ├── service/
│       │   ├── SgiService.java              # +async SGI recomputation
│       │   ├── RecommendationService.java   # +hybrid_score parsing
│       │   └── ...
│       ├── dto/ApiDtos.java                 # +InteractionRequest/Response
│       └── resources/
│           ├── application.properties       # H2 / local dev
│           └── application-docker.properties # MySQL / Docker
│
└── ai-service/                     # Flask 3.x / Python 3.11
    ├── Dockerfile                  # Python slim + gunicorn
    ├── app.py                      # /analyze-gap /recommend /health (TF-IDF + CF)
    ├── data_pipeline.py            # TF-IDF builder + synthetic user profiles
    ├── evaluate.py                 # P@5, R@5, MAP, SGI MAE evaluation
    ├── build_onet_ontology.py      # O*NET 28.0 ontology builder
    ├── requirements.txt
    ├── skills_ontology.json        # Legacy fallback knowledge base
    ├── data/                       # Pipeline outputs (gitignored large files)
    │   ├── processed_jobs.json
    │   ├── user_profiles.json
    │   ├── evaluation_results.json
    │   └── eval_chart.png
    └── models/
        └── tfidf_vectorizer.pkl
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
| POST | `/analyze-gap` | `{user_skills, job_requirements, job_id?}` | `{sgi_score, matched_skills, missing_skills_ranked, confidence_score}` |
| POST | `/recommend` | `{user_id, user_skills, all_jobs?}` | `{recommendations: [{job_id, sgi_score, cf_score, hybrid_score, explanation, similar_user_count, ...}]}` |
| GET  | `/health` | — | `{status, tfidf_loaded, profiles_loaded, cf_enabled, model_version}` |

### Interactions (Task 4)
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/interactions` | Log VIEW / APPLY / COMPLETE_COURSE; triggers async SGI refresh on course completion |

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
