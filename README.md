# Job Skill Development & Career Guidance System

A research-grade full-stack web application for AI-powered job recommendation and skill gap analysis using the **Skill Gap Index (SGI)** formula.

---

## 🏗️ Architecture

```
/backend       → Spring Boot 3.x (Java 17) — REST APIs + JWT Auth
/ai-service    → Python Flask — SGI Analysis + ML Recommendation Engine
/frontend      → Vanilla HTML/CSS/JS — 8 pages, no frameworks
```

---

## ✅ Prerequisites

| Tool       | Version  |
|------------|----------|
| Java JDK   | 17+      |
| Maven      | 3.8+     |
| Python     | 3.10+    |
| MySQL      | 8.0+     |

---

## 🚀 Quick Start

### 1. Database Setup

```sql
CREATE DATABASE IF NOT EXISTS careerguide;
```

Update DB credentials in `backend/src/main/resources/application.properties`:
```properties
spring.datasource.username=root
spring.datasource.password=root
```

### 2. Run the AI Microservice (Port 5000)

```bash
cd ai-service
pip install -r requirements.txt
python -m spacy download en_core_web_sm    # optional, for /extract-skills
python app.py
```

### 3. Run the Spring Boot Backend (Port 8080)

```bash
cd backend
mvn spring-boot:run
```

On first run, the `DataLoader` seeds the database with:
- **200+ skills** across 5 domains
- **30 job listings** (6 per domain)
- **5 career paths** (1 per domain)
- **1 test user** (see credentials below)

### 4. Open the Frontend

```
Open frontend/index.html in your browser
```

> **For CORS to work**: open the file directly or serve via a simple HTTP server:
> ```bash
> cd frontend && python -m http.server 3000
> # Then open: http://localhost:3000
> ```

---

## 🔑 Test Credentials

| Field    | Value             |
|----------|-------------------|
| Email    | test@niet.co.in   |
| Password | Test@1234         |
| Domain   | Information Technology |

---

## 📡 API Reference

### Auth Endpoints

#### `POST /api/auth/register`
```json
// Request
{ "fullName": "Jane Doe", "email": "jane@example.com", "password": "Pass@1234", "domain": "Information Technology" }
// Response
{ "token": "eyJ...", "userId": "uuid", "email": "...", "fullName": "...", "domain": "...", "onboardingComplete": false }
```

#### `POST /api/auth/login`
```json
// Request
{ "email": "test@niet.co.in", "password": "Test@1234" }
// Response
{ "token": "eyJ...", "userId": "uuid", "email": "...", "onboardingComplete": true }
```

---

### User Endpoints *(JWT required)*

#### `GET /api/users/me`
Returns current user profile with skill list.

#### `PUT /api/users/me/skills`
```json
// Request
{ "skills": [{ "skillName": "Python", "proficiencyWeight": 0.85 }] }
```

---

### Onboarding

#### `POST /api/onboarding/quiz`
```json
// Request
[{ "skillName": "Python", "proficiency": 8 }, { "skillName": "SQL", "proficiency": 7 }]
// Response
{ "message": "Onboarding complete. Recommendations generated." }
```

---

### Recommendations

#### `GET /api/recommendations`
Returns top 5 job recommendations with SGI scores, matched and missing skills, explanation.

#### `POST /api/recommendations/refresh`
Recomputes recommendations by calling the Flask AI service.

#### `GET /api/recommendations/{jobId}/explain`
```json
// Response example
{
  "jobTitle": "Senior Java Developer",
  "sgiScore": 0.312,
  "confidenceScore": 0.625,
  "matchedSkills": ["Java", "Spring Boot", "SQL"],
  "missingSkills": [{ "name": "Docker", "importance": 0.6 }],
  "explanation": "You are 68.8% ready for this role. You have: Java, Spring Boot, SQL. You need to learn: Docker, Kubernetes."
}
```

---

### SGI & Skill Gap

#### `GET /api/sgi/{jobId}`
```json
// Response
{ "jobId": "...", "jobTitle": "...", "sgiScore": 0.312, "readinessPercent": 68.8, "matchedSkills": [...], "missingSkills": [...] }
```

#### `GET /api/skills/gap`
Returns Recommended Skill List (RSL) — missing skills ranked by cross-job importance.

---

### Jobs

#### `GET /api/jobs?domain=Information Technology`
Returns all jobs, optionally filtered by domain.

#### `GET /api/jobs/{id}`
Returns job detail with required skills.

---

### Career Paths

#### `GET /api/career-paths`
Returns career paths relevant to user's domain.

#### `GET /api/career-paths/{id}`
Returns ordered skill sequence for a specific career path.

---

## 🧮 SGI Formula

```
SGI(u,r) = 1 − cosine_similarity(Sᵤ, Sᵣ)
         = 1 − (Sᵤ · Sᵣ) / (‖Sᵤ‖ × ‖Sᵣ‖)
```

- **SGI = 0** → Perfect match (all skills covered at full proficiency)
- **SGI = 1** → No match
- Each vector dimension = a skill; value = proficiency (user) or importance (job)

### Hybrid Scoring
```
final_score = 0.7 × content_score + 0.3 × collaborative_score
```
Collaborative score = average SGI of similar users (cosine similarity > 0.8 to current user).

---

## 📁 Project Structure

```
/backend/src/main/java/com/careerguide/
  CareerGuidanceApplication.java
  DataLoader.java                   ← Seeds DB on startup
  entity/                           ← JPA entities (User, Job, Skill, etc.)
  repository/                       ← Spring Data JPA repositories
  service/                          ← Business logic
  controller/                       ← REST controllers
  security/                         ← JWT utilities & filter
  config/                           ← Security, CORS, RestTemplate
  dto/                              ← DTOs (ApiDtos.java)

/ai-service/
  app.py                            ← Flask AI service
  skills_ontology.json              ← 200+ skills across 5 domains
  requirements.txt

/frontend/
  index.html                        ← Auth redirect
  login.html / register.html        ← Auth pages
  onboarding.html                   ← 20-question skill quiz
  dashboard.html                    ← Readiness score + top 3 jobs
  recommendations.html              ← Top 5 jobs with explain modal
  skill-gap.html                    ← CSS bar chart + RSL
  career-path.html                  ← Domain stepper
  style.css                         ← Shared dark theme
  api.js                            ← Fetch utility with JWT
```

---

## 🔒 Security Notes

- All `/api/**` endpoints (except `/api/auth/**`) require `Authorization: Bearer <token>`
- JWT expiry: **24 hours**
- Passwords hashed with **BCrypt** (never stored plain text)
- CORS configured for `localhost:3000` and `file://` origins
