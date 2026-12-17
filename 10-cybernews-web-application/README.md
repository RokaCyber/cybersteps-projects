# CyberNews — Cybersecurity News & Intelligence Portal

CyberNews is a web application built with **Python (Flask)**, **HTML5**, **CSS3**, and **JavaScript** for reading and publishing cybersecurity briefings, managing bookmarks, aggregating headlines, and querying a token-protected threat intelligence feed.

## AI Prototype Note
No external visual website builder with automatic live preview was used for this project; initial code generation was carried out directly via prompts in Google AI Studio to produce the Flask backend, stylesheet, and HTML templates, followed by local testing and refinement. Inspired by the practical web concepts explored in the course's **CyberShop** project (separating page views and JSON APIs, inspecting HTTP/cookies/DevTools, and handling API fallbacks), CyberNews adapts those patterns to a cybersecurity news and threat intelligence portal.

## Key Features
* **Authentication & Role-Based Access Control (RBAC):** Credential login with salted password hashing (`werkzeug.security`), server-side session tokens stored in `HttpOnly` and `SameSite=Lax` cookies, protected routes, and a custom `403` Forbidden page on unauthorized access to restricted areas such as `/admin`.
* **News Feed, Filtering & Article Details:** Keyword search, category and source filtering, dedicated article detail views (`/article/<id>`), and bookmarking (saving/removing articles).
* **Content Publishing & Contact Form:** Validated form for publishing new articles and a contact/tip submission form persisted to the database.
* **External Headlines & Intelligence Division:** News endpoints with automatic fallback (`/api/news` and `/api/live-news`) and an `/intelligence` view that queries `/api/intelligence-feed` using a Bearer token (`Authorization: Bearer ...`) to return role-scoped reports.

## Technologies & Architecture
* **Backend:** Flask handling HTML page routes, session/role checks, and JSON API endpoints.
* **Database:** Database layer defaulting to local **SQLite** (`data/cybernews.db`) with tables for `articles`, `messages`, and `bookmarks`, and ready for **PostgreSQL** (such as Supabase) via the `DATABASE_URL` environment variable.
* **Frontend:** Jinja2 templates extending a base layout (`index.html`), a responsive high-contrast stylesheet (`static/style.css`), and vanilla JavaScript for client-side filtering and asynchronous `fetch` requests.

## Future Improvements
* **User Registration & Database-Backed Accounts:** Add user registration with input validation and store accounts and password hashes in the database rather than relying solely on predefined demo users.
* **Persistent Sessions & Token Lifecycle:** Move active sessions and Bearer tokens to persistent storage with expiration, rotation, and revocation controls.
* **Modular Codebase & TLS / DevTools Inspection:** Split routes, JSON APIs, database helpers, and seed logic into dedicated modules, and document TLS/HTTPS testing alongside guided browser DevTools checks (Network, Cookies, Console).
* **Cloud Deployment & Automated Testing:** Connect a hosted PostgreSQL database (such as Supabase) for persistent cloud storage, add automated tests for routes and RBAC, and enforce explicit CSRF protection on `POST` forms.