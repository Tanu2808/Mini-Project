/**
 * api.js — Shared Fetch API utility with JWT injection
 * All pages should include this file before their own scripts.
 */

const API_BASE = 'http://localhost:8080';

// ===== Token Helpers =====
function getToken() {
    return localStorage.getItem('jwt_token');
}
function saveAuth(data) {
    localStorage.setItem('jwt_token', data.token);
    localStorage.setItem('user_id', data.userId);
    localStorage.setItem('user_email', data.email);
    localStorage.setItem('user_name', data.fullName);
    localStorage.setItem('user_domain', data.domain || '');
    localStorage.setItem('onboarding_complete', data.onboardingComplete ? 'true' : 'false');
}
function clearAuth() {
    ['jwt_token','user_id','user_email','user_name','user_domain','onboarding_complete'].forEach(k => localStorage.removeItem(k));
}
function isLoggedIn() {
    return !!getToken();
}
function getUserId() { return localStorage.getItem('user_id'); }
function getUserName() { return localStorage.getItem('user_name'); }
function getUserDomain() { return localStorage.getItem('user_domain'); }
function isOnboardingComplete() { return localStorage.getItem('onboarding_complete') === 'true'; }

// ===== Redirect Guards =====
function requireAuth() {
    if (!isLoggedIn()) { window.location.href = 'login.html'; return false; }
    return true;
}
function requireOnboarding() {
    if (!isLoggedIn()) { window.location.href = 'login.html'; return false; }
    if (!isOnboardingComplete()) { window.location.href = 'onboarding.html'; return false; }
    return true;
}
function redirectIfLoggedIn() {
    if (isLoggedIn()) {
        window.location.href = isOnboardingComplete() ? 'dashboard.html' : 'onboarding.html';
    }
}

// ===== Core Fetch Wrapper =====
async function authFetch(path, options = {}) {
    const token = getToken();
    const headers = {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        ...(options.headers || {})
    };
    const response = await fetch(API_BASE + path, { ...options, headers });
    if (response.status === 401) {
        clearAuth();
        window.location.href = 'login.html';
        throw new Error('Session expired');
    }
    if (!response.ok) {
        let errMsg = `HTTP ${response.status}`;
        try { const body = await response.json(); errMsg = body.error || errMsg; } catch(e) {}
        throw new Error(errMsg);
    }
    const text = await response.text();
    return text ? JSON.parse(text) : {};
}

// ===== API Endpoints =====
const api = {
    // Auth
    register: (data) => authFetch('/api/auth/register', { method: 'POST', body: JSON.stringify(data) }),
    login: (data) => authFetch('/api/auth/login', { method: 'POST', body: JSON.stringify(data) }),

    // User
    getProfile: () => authFetch('/api/users/me'),
    updateSkills: (skills) => authFetch('/api/users/me/skills', { method: 'PUT', body: JSON.stringify({ skills }) }),

    // Onboarding
    submitQuiz: (answers) => authFetch('/api/onboarding/quiz', { method: 'POST', body: JSON.stringify(answers) }),

    // Recommendations
    getRecommendations: () => authFetch('/api/recommendations'),
    refreshRecommendations: () => authFetch('/api/recommendations/refresh', { method: 'POST' }),
    explainRecommendation: (jobId) => authFetch(`/api/recommendations/${jobId}/explain`),

    // SGI
    getSgiForJob: (jobId) => authFetch(`/api/sgi/${jobId}`),
    getSkillGap: () => authFetch('/api/skills/gap'),

    // Jobs
    getJobs: (domain) => authFetch('/api/jobs' + (domain ? `?domain=${encodeURIComponent(domain)}` : '')),
    getJob: (id) => authFetch(`/api/jobs/${id}`),

    // Career Paths
    getCareerPaths: () => authFetch('/api/career-paths'),
    getCareerPath: (id) => authFetch(`/api/career-paths/${id}`),

    // Courses
    getCourseRecommendations: () => authFetch('/api/courses/recommendations'),
    getAllCourses: (domain) => authFetch('/api/courses' + (domain ? `?domain=${encodeURIComponent(domain)}` : '')),

    // Skill Extract
    extractSkills: (text) => authFetch('/api/skills/extract', { method: 'POST', body: JSON.stringify({ text }) })
};

// ===== UI Helpers =====
function showAlert(id, message, type = 'error') {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = `alert alert-${type} show`;
    el.textContent = message;
    if (type === 'success') setTimeout(() => el.classList.remove('show'), 4000);
}
function hideAlert(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('show');
}
function setLoading(btnId, loading, text = 'Loading...') {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.disabled = loading;
    btn.innerHTML = loading ? `<span class="loading-spinner"></span> ${text}` : btn.dataset.originalText || btn.textContent;
    if (!loading && !btn.dataset.originalText) btn.dataset.originalText = btn.textContent;
}
function formatSgi(score) {
    const pct = Math.round((1 - score) * 100);
    const cls = pct >= 70 ? 'sgi-good' : pct >= 40 ? 'sgi-medium' : 'sgi-poor';
    return { pct, cls };
}
function logout() {
    clearAuth();
    window.location.href = 'login.html';
}

// Attach logout to all logout buttons
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-logout]').forEach(btn => {
        btn.addEventListener('click', logout);
    });
});
