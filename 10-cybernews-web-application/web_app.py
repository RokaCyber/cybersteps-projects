# RokaCyber
# CyberNews
from __future__ import annotations

import os
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable, Iterable
from dotenv import load_dotenv

load_dotenv()

import requests
from flask import (
    Flask,
    Response,
    abort,
    g,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SQLITE_DB_PATH = os.path.join(DATA_DIR, "cybernews.db")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "your_api_key_here")
SESSION_COOKIE_NAME = "cybernews_session"

ALLOWED_CATEGORIES: list[str] = [
    "Vulnerabilities",
    "Malware",
    "Cloud Security",
    "Phishing",
    "Threat Intel",
]

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", secrets.token_hex(32))

# In-memory server-side session store:
# { session_token: { "username": str, "role": str, "display_name": str, "login_time": str } }
ACTIVE_SESSIONS: dict[str, dict[str, str]] = {}

# Demo users with salted Werkzeug password hashes
USERS: dict[str, dict[str, str]] = {
    "alice": {
        "password_hash": generate_password_hash("alice123"),
        "role": "user",
        "display_name": "Alice Mercer",
    },
    "bob": {
        "password_hash": generate_password_hash("bob123"),
        "role": "admin",
        "display_name": "Bob Vance",
    },
}

# Independent API Bearer tokens for the Intelligence Division feed
ACTIVE_TOKENS: dict[str, str] = {
    "tok_admin_999": "admin",
    "tok_analyst_111": "analyst",
}

STATIC_FALLBACK_HEADLINES: list[dict[str, str]] = [
    {
        "title": "CISA Issues Emergency Directive on Edge Router Zero-Day Exploitation",
        "source": "CISA Advisories",
        "url": "https://www.cisa.gov/news-events/cybersecurity-advisories",
    },
    {
        "title": "Critical OpenSSL Buffer Overflow Patched Across Major Linux Distributions",
        "source": "The Hacker News",
        "url": "https://thehackernews.com/",
    },
    {
        "title": "Cloud IAM Misconfigurations Remain Top Initial Access Vector in 2026 Report",
        "source": "BleepingComputer",
        "url": "https://www.bleepingcomputer.com/",
    },
    {
        "title": "Phishing Kits Adopt Adversary-in-the-Middle Proxy Techniques to Bypass MFA",
        "source": "Krebs on Security",
        "url": "https://krebsonsecurity.com/",
    },
    {
        "title": "Ransomware Operators Shift Toward Data-Only Extortion Against Healthcare Networks",
        "source": "Dark Reading",
        "url": "https://www.darkreading.com/",
    },
]

SEED_ARTICLES: list[dict[str, Any]] = [
    {
        "title": "Critical RCE Vulnerability Disclosed in Enterprise VPN Gateway (CVE-2026-4102)",
        "category": "Vulnerabilities",
        "source": "CISA Advisories",
        "summary": "Unauthenticated remote code execution flaw affects SSL-VPN appliances; emergency patches released.",
        "content": (
            "Security researchers and national CERT teams have issued an urgent advisory regarding CVE-2026-4102, "
            "a critical heap-based buffer overflow in widely deployed enterprise SSL-VPN gateways. Successful "
            "exploitation allows an unauthenticated attacker to execute arbitrary code with root privileges. "
            "Administrators are urged to apply vendor hotfixes immediately, audit external management interfaces, "
            "and inspect authentication logs for anomalous outbound connections."
        ),
        "published_date": "2026-12-15",
        "featured": 1,
        "created_by": "bob",
    },
    {
        "title": "Nightshade Loader Evolves With Living-off-the-Land Memory Injection",
        "category": "Malware",
        "source": "BleepingComputer",
        "summary": "A modular malware loader bypasses endpoint behavioral rules by abusing signed administrative binaries.",
        "content": (
            "Threat analysts tracking the Nightshade malware family observed a new variant leveraging signed "
            "Windows diagnostic utilities to sideload encrypted payloads directly into memory. By avoiding "
            "disk writes during second-stage execution, the loader reduces detection rates on legacy antivirus "
            "engines. Defenders should enforce application allowlisting and monitor anomalous parent-child "
            "process trees spawning from administrative tools."
        ),
        "published_date": "2026-12-14",
        "featured": 1,
        "created_by": "bob",
    },
    {
        "title": "Multi-Cloud Kubernetes Clusters Targeted via Exposed Metadata Endpoints",
        "category": "Cloud Security",
        "source": "Dark Reading",
        "summary": "Automated scanners are harvesting temporary IAM credentials from misconfigured container pods.",
        "content": (
            "Cloud incident response teams report an uptick in automated attacks targeting misconfigured "
            "Kubernetes ingress controllers that proxy requests to cloud instance metadata services (IMDSv1). "
            "Once attackers obtain short-lived role tokens, they pivot to object storage buckets and container "
            "registries. Enforcing IMDSv2 hop limits, workload identity federation, and strict network policies "
            "eliminates this attack path."
        ),
        "published_date": "2026-12-13",
        "featured": 0,
        "created_by": "alice",
    },
    {
        "title": "AiTM Phishing Campaign Impersonates Corporate SSO Portals to Hijack Session Cookies",
        "category": "Phishing",
        "source": "Krebs on Security",
        "summary": "Attackers use reverse-proxy phishing pages to capture valid FIDO-adjacent fallback tokens.",
        "content": (
            "An ongoing credential harvesting campaign is targeting finance and engineering staff with tailored "
            "SSO renewal notices. Instead of harvesting passwords alone, the adversary-in-the-middle (AiTM) "
            "infrastructure relays live login flows and captures authenticated session cookies. Organizations "
            "can mitigate token replay by migrating to phishing-resistant FIDO2 WebAuthn passkeys and binding "
            "sessions to managed device certificates."
        ),
        "published_date": "2026-12-11",
        "featured": 0,
        "created_by": "alice",
    },
    {
        "title": "APT41-Linked Infrastructure Shifts to Compromised SOHO Routers for Relay Mesh",
        "category": "Threat Intel",
        "source": "The Hacker News",
        "summary": "State-sponsored intrusion sets increasingly route C2 traffic through residential edge devices.",
        "content": (
            "Threat intelligence telemetry reveals that several espionage groups have retired commercial VPS "
            "nodes in favor of an operational relay box (ORB) network built from end-of-life consumer routers. "
            "Because traffic originates from domestic ISP ranges, reputation-based IP blocklists struggle to "
            "flag malicious C2 beacons. Security teams should prioritize behavior-based egress inspection "
            "and TLS fingerprint correlation."
        ),
        "published_date": "2026-12-10",
        "featured": 1,
        "created_by": "bob",
    },
    {
        "title": "Supply-Chain Package Typosquatting Targets Python Data Science Workflows",
        "category": "Malware",
        "source": "The Hacker News",
        "summary": "Malicious wheel archives exfiltrated CI/CD environment secrets during setup execution.",
        "content": (
            "Package registry moderators removed a cluster of typosquatted Python libraries mimicking popular "
            "telemetry SDKs. The packages executed obfuscated setup hooks that collected cloud tokens and SSH "
            "keys during automated build pipelines. Engineering teams should pin dependency hashes, deploy "
            "private package mirrors, and restrict outbound egress from CI runners."
        ),
        "published_date": "2026-12-08",
        "featured": 0,
        "created_by": "alice",
    },
]


class DatabaseSession:
    """Thin database wrapper supporting local SQLite by default and PostgreSQL via DATABASE_URL."""

    def __init__(self, conn: Any, dialect: str) -> None:
        self.conn = conn
        self.dialect = dialect

    def _adapt_query(self, query: str) -> str:
        if self.dialect == "postgres":
            return query.replace("?", "%s")
        return query

    def execute(self, query: str, params: Iterable[Any] = ()) -> Any:
        adapted = self._adapt_query(query)
        param_tuple = tuple(params)
        if self.dialect == "postgres":
            cur = self.conn.cursor()
            cur.execute(adapted, param_tuple)
            return cur
        return self.conn.execute(adapted, param_tuple)

    def fetchone(self, query: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
        cur = self.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self, query: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        cur = self.execute(query, params)
        rows = cur.fetchall()
        return [dict(row) for row in rows]

    def insert_article(
        self,
        title: str,
        category: str,
        source: str,
        summary: str,
        content: str,
        published_date: str,
        featured: int,
        created_by: str,
    ) -> int:
        if self.dialect == "postgres":
            row = self.fetchone(
                """
                INSERT INTO articles
                    (title, category, source, summary, content, published_date, featured, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id
                """,
                (title, category, source, summary, content, published_date, featured, created_by),
            )
            return int(row["id"]) if row else 0

        cur = self.execute(
            """
            INSERT INTO articles
                (title, category, source, summary, content, published_date, featured, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, category, source, summary, content, published_date, featured, created_by),
        )
        return int(cur.lastrowid)

    def commit(self) -> None:
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()


def _create_db_session() -> DatabaseSession:
    """Create a SQLite connection locally or a PostgreSQL connection if DATABASE_URL is configured."""
    if DATABASE_URL.startswith(("postgres://", "postgresql://")):
        try:
            import psycopg
            from psycopg.rows import dict_row

            pg_conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
            return DatabaseSession(pg_conn, dialect="postgres")
        except ImportError:
            import psycopg2
            from psycopg2.extras import RealDictCursor

            pg_conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
            return DatabaseSession(pg_conn, dialect="postgres")

    os.makedirs(DATA_DIR, exist_ok=True)
    sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_conn.execute("PRAGMA foreign_keys = ON;")
    return DatabaseSession(sqlite_conn, dialect="sqlite")


def get_db() -> DatabaseSession:
    """Return a request-scoped database wrapper."""
    if "db" not in g:
        g.db = _create_db_session()
    return g.db


@app.teardown_appcontext
def close_db(exception: BaseException | None = None) -> None:
    """Close the request-scoped database connection at teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Initialize schema in SQLite (or PostgreSQL) and seed cybersecurity articles on first run."""
    db = _create_db_session()
    try:
        if db.dialect == "postgres":
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    id SERIAL PRIMARY KEY,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    content TEXT NOT NULL,
                    published_date TEXT NOT NULL,
                    featured INTEGER NOT NULL DEFAULT 0,
                    created_by TEXT NOT NULL
                )
                """
            )
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS bookmarks (
                    id SERIAL PRIMARY KEY,
                    username TEXT NOT NULL,
                    article_id INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    UNIQUE(username, article_id)
                )
                """
            )
        else:
            db.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    content TEXT NOT NULL,
                    published_date TEXT NOT NULL,
                    featured INTEGER NOT NULL DEFAULT 0,
                    created_by TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS bookmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    article_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(username, article_id),
                    FOREIGN KEY(article_id) REFERENCES articles(id) ON DELETE CASCADE
                );
                """
            )

        count_row = db.fetchone("SELECT COUNT(*) AS total FROM articles")
        existing_count = int(count_row["total"]) if count_row else 0
        if existing_count == 0:
            for item in SEED_ARTICLES:
                db.insert_article(
                    title=item["title"],
                    category=item["category"],
                    source=item["source"],
                    summary=item["summary"],
                    content=item["content"],
                    published_date=item["published_date"],
                    featured=int(item["featured"]),
                    created_by=item["created_by"],
                )
        db.commit()
    finally:
        db.close()


def is_https_request() -> bool:
    """Detect whether the incoming request arrived over HTTPS directly or behind a proxy."""
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
    return request.is_secure or forwarded_proto == "https"


def get_current_session() -> dict[str, str] | None:
    """Retrieve the active server-side session from the session cookie."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None
    session_data = ACTIVE_SESSIONS.get(token)
    if not session_data:
        return None
    return session_data


def is_safe_redirect_url(target: str | None) -> bool:
    """Allow only relative internal redirect paths to prevent open redirects."""
    if not target:
        return False
    return target.startswith("/") and not target.startswith("//")


def login_required(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """Require a valid server-side session token."""

    @wraps(view_func)
    def wrapped_view(*args: Any, **kwargs: Any) -> Any:
        session_data = get_current_session()
        if session_data is None:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("login", next=request.path))
        g.current_user = session_data
        return view_func(*args, **kwargs)

    return wrapped_view


def role_required(required_role: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Require both an active session and a matching user role."""

    def decorator(view_func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(view_func)
        @login_required
        def wrapped_view(*args: Any, **kwargs: Any) -> Any:
            session_data = getattr(g, "current_user", None)
            if not session_data or session_data.get("role") != required_role:
                return make_response(render_template("403.html"), 403)
            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


@app.context_processor
def inject_template_globals() -> dict[str, Any]:
    """Expose current user session and category list to every Jinja template."""
    return {
        "current_user": get_current_session(),
        "categories": ALLOWED_CATEGORIES,
    }


@app.route("/")
def home() -> str:
    """Render the CyberNews home portal with featured briefings."""
    db = get_db()
    featured_articles = db.fetchall(
        """
        SELECT id, title, category, source, summary, published_date, featured
        FROM articles
        WHERE featured = 1
        ORDER BY published_date DESC, id DESC
        LIMIT 3
        """
    )
    count_row = db.fetchone("SELECT COUNT(*) AS total FROM articles")
    total_articles = int(count_row["total"]) if count_row else 0
    return render_template(
        "index.html",
        featured_articles=featured_articles,
        total_articles=total_articles,
    )


@app.route("/login", methods=["GET", "POST"])
def login() -> Any:
    """Authenticate user credentials and issue a server-backed HttpOnly session cookie."""
    existing_session = get_current_session()
    if request.method == "GET" and existing_session is not None:
        if existing_session["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("user_dashboard"))

    error_message: str | None = None
    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        user_record = USERS.get(username)
        if user_record and check_password_hash(user_record["password_hash"], password):
            session_token = secrets.token_urlsafe(32)
            ACTIVE_SESSIONS[session_token] = {
                "username": username,
                "role": user_record["role"],
                "display_name": user_record["display_name"],
                "login_time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            }

            if is_safe_redirect_url(next_url):
                target_url = next_url
            elif user_record["role"] == "admin":
                target_url = url_for("admin_dashboard")
            else:
                target_url = url_for("user_dashboard")

            response = make_response(redirect(target_url))
            response.set_cookie(
                SESSION_COOKIE_NAME,
                session_token,
                httponly=True,
                samesite="Lax",
                secure=is_https_request(),
                max_age=60 * 60 * 8,
            )
            return response

        error_message = "Invalid username or password. Please try again."

    return render_template("login.html", error=error_message, next_url=next_url)


@app.route("/logout", methods=["GET", "POST"])
def logout() -> Response:
    """Invalidate the server-side session token and remove the browser cookie."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        ACTIVE_SESSIONS.pop(token, None)
    response = make_response(redirect(url_for("login")))
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


@app.route("/news")
@login_required
def news() -> str:
    """Render the authenticated CyberNews dashboard with filters, bookmarks, and live feed."""
    db = get_db()
    selected_category = request.args.get("category", "All").strip()
    selected_source = request.args.get("source", "All").strip()
    search_query = request.args.get("q", "").strip()

    sql = """
        SELECT id, title, category, source, summary, content, published_date, featured, created_by
        FROM articles
        WHERE 1=1
    """
    params: list[Any] = []

    if selected_category and selected_category != "All":
        sql += " AND category = ?"
        params.append(selected_category)

    if selected_source and selected_source != "All":
        sql += " AND source = ?"
        params.append(selected_source)

    if search_query:
        like_pattern = f"%{search_query}%"
        sql += " AND (title LIKE ? OR summary LIKE ? OR source LIKE ? OR category LIKE ?)"
        params.extend([like_pattern, like_pattern, like_pattern, like_pattern])

    sql += " ORDER BY featured DESC, published_date DESC, id DESC"
    articles = db.fetchall(sql, params)

    featured_articles = db.fetchall(
        """
        SELECT id, title, category, source, summary, published_date
        FROM articles
        WHERE featured = 1
        ORDER BY published_date DESC, id DESC
        LIMIT 3
        """
    )

    source_rows = db.fetchall("SELECT DISTINCT source FROM articles ORDER BY source ASC")
    sources = [row["source"] for row in source_rows]

    username = g.current_user["username"]
    bookmarked_rows = db.fetchall(
        "SELECT article_id FROM bookmarks WHERE username = ?",
        (username,),
    )
    bookmarked_ids = {int(row["article_id"]) for row in bookmarked_rows}

    return render_template(
        "news.html",
        articles=articles,
        featured_articles=featured_articles,
        sources=sources,
        selected_category=selected_category,
        selected_source=selected_source,
        search_query=search_query,
        bookmarked_ids=bookmarked_ids,
    )


@app.route("/article/<int:article_id>")
def article_detail(article_id: int) -> str:
    """Render a full individual cybersecurity article page with bookmark status."""
    db = get_db()
    article = db.fetchone(
        """
        SELECT id, title, category, source, summary, content, published_date, featured, created_by
        FROM articles
        WHERE id = ?
        """,
        (article_id,),
    )

    if article is None:
        abort(404)

    session_data = get_current_session()
    is_bookmarked = False
    if session_data is not None:
        bookmark = db.fetchone(
            "SELECT id FROM bookmarks WHERE username = ? AND article_id = ?",
            (session_data["username"], article_id),
        )
        is_bookmarked = bookmark is not None

    related_articles = db.fetchall(
        """
        SELECT id, title, category, source, published_date
        FROM articles
        WHERE category = ? AND id != ?
        ORDER BY published_date DESC, id DESC
        LIMIT 3
        """,
        (article["category"], article_id),
    )

    return render_template(
        "article_detail.html",
        article=article,
        is_bookmarked=is_bookmarked,
        related_articles=related_articles,
    )


@app.route("/article/<int:article_id>/bookmark", methods=["POST"])
@login_required
def toggle_bookmark(article_id: int) -> Any:
    """Toggle a bookmark on an article for the currently logged-in user."""
    db = get_db()
    article = db.fetchone("SELECT id FROM articles WHERE id = ?", (article_id,))
    if article is None:
        abort(404)

    username = g.current_user["username"]
    existing = db.fetchone(
        "SELECT id FROM bookmarks WHERE username = ? AND article_id = ?",
        (username, article_id),
    )

    if existing:
        db.execute("DELETE FROM bookmarks WHERE id = ?", (existing["id"],))
        bookmarked = False
    else:
        db.execute(
            "INSERT INTO bookmarks (username, article_id, created_at) VALUES (?, ?, ?)",
            (
                username,
                article_id,
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            ),
        )
        bookmarked = True
    db.commit()

    if request.headers.get("X-Requested-With") == "fetch" or request.is_json:
        return jsonify({"article_id": article_id, "bookmarked": bookmarked})

    next_target = request.form.get("next")
    if is_safe_redirect_url(next_target):
        return redirect(next_target)
    return redirect(url_for("article_detail", article_id=article_id))


@app.route("/articles/new", methods=["GET", "POST"])
@login_required
def create_article() -> Any:
    """Validate and insert a new cybersecurity article into the database."""
    if request.method == "GET":
        return redirect(url_for("user_dashboard") + "#add-article")

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    source = request.form.get("source", "").strip()
    summary = request.form.get("summary", "").strip()
    content = request.form.get("content", "").strip()
    published_date = (
        request.form.get("published_date", "").strip()
        or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    )
    featured_raw = request.form.get("featured", "")
    featured = 1 if (featured_raw == "on" and g.current_user["role"] == "admin") else 0

    errors: list[str] = []
    if len(title) < 5:
        errors.append("Title must be at least 5 characters.")
    if category not in ALLOWED_CATEGORIES:
        errors.append("Please choose a valid cybersecurity category.")
    if len(source) < 2:
        errors.append("Source name is required.")
    if len(summary) < 10:
        errors.append("Summary must be at least 10 characters.")
    if len(content) < 20:
        errors.append("Full article content must be at least 20 characters.")

    try:
        datetime.strptime(published_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Published date must use YYYY-MM-DD format.")

    if errors:
        redirect_target = request.form.get("origin", "dashboard")
        error_msg = " ".join(errors)
        if redirect_target == "admin" and g.current_user["role"] == "admin":
            return redirect(url_for("admin_dashboard", article_error=error_msg))
        return redirect(url_for("user_dashboard", article_error=error_msg))

    db = get_db()
    new_article_id = db.insert_article(
        title=title,
        category=category,
        source=source,
        summary=summary,
        content=content,
        published_date=published_date,
        featured=featured,
        created_by=g.current_user["username"],
    )
    db.commit()
    return redirect(url_for("article_detail", article_id=new_article_id))


@app.route("/admin/articles/<int:article_id>/delete", methods=["POST"])
@role_required("admin")
def delete_article(article_id: int) -> Response:
    """Allow admins to remove an article from the database."""
    db = get_db()
    db.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    db.commit()
    return redirect(url_for("admin_dashboard", status="Article deleted."))


@app.route("/admin/articles/<int:article_id>/toggle-featured", methods=["POST"])
@role_required("admin")
def toggle_featured_article(article_id: int) -> Response:
    """Allow admins to toggle an article's featured status."""
    db = get_db()
    article = db.fetchone("SELECT featured FROM articles WHERE id = ?", (article_id,))
    if article is not None:
        new_featured = 0 if article["featured"] else 1
        db.execute("UPDATE articles SET featured = ? WHERE id = ?", (new_featured, article_id))
        db.commit()
    return redirect(url_for("admin_dashboard", status="Featured status updated."))


@app.route("/dashboard")
@login_required
def user_dashboard() -> str:
    """Render the authenticated analyst/user dashboard with bookmarks and article publishing."""
    db = get_db()
    username = g.current_user["username"]

    bookmarked_articles = db.fetchall(
        """
        SELECT a.id, a.title, a.category, a.source, a.summary, a.published_date, b.created_at AS bookmarked_at
        FROM bookmarks b
        JOIN articles a ON a.id = b.article_id
        WHERE b.username = ?
        ORDER BY b.id DESC
        """,
        (username,),
    )

    user_articles = db.fetchall(
        """
        SELECT id, title, category, source, published_date, featured
        FROM articles
        WHERE created_by = ?
        ORDER BY id DESC
        """,
        (username,),
    )

    return render_template(
        "user_dashboard.html",
        user=g.current_user,
        bookmarked_articles=bookmarked_articles,
        user_articles=user_articles,
        article_error=request.args.get("article_error"),
        today_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )


@app.route("/admin")
@role_required("admin")
def admin_dashboard() -> str:
    """Render the Admin Control Center protected by RBAC (@role_required('admin'))."""
    db = get_db()
    all_articles = db.fetchall(
        """
        SELECT id, title, category, source, published_date, featured, created_by
        FROM articles
        ORDER BY id DESC
        """
    )

    recent_messages = db.fetchall(
        """
        SELECT id, name, email, message, created_at
        FROM messages
        ORDER BY id DESC
        LIMIT 15
        """
    )

    bookmark_row = db.fetchone("SELECT COUNT(*) AS total FROM bookmarks")
    total_bookmarks = int(bookmark_row["total"]) if bookmark_row else 0

    return render_template(
        "admin_dashboard.html",
        user=g.current_user,
        all_articles=all_articles,
        recent_messages=recent_messages,
        active_session_count=len(ACTIVE_SESSIONS),
        active_sessions=list(ACTIVE_SESSIONS.values()),
        total_bookmarks=total_bookmarks,
        article_error=request.args.get("article_error"),
        status_message=request.args.get("status"),
        today_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )


@app.route("/intelligence")
@login_required
def intelligence() -> str:
    """Render the Intelligence Division console."""
    return render_template("intelligence.html")


@app.route("/api/news")
def api_news() -> Response:
    """Return static fallback cybersecurity headlines JSON."""
    return jsonify(
        {
            "source": "static_fallback",
            "articles": STATIC_FALLBACK_HEADLINES,
        }
    )


@app.route("/api/live-news")
def api_live_news() -> tuple[Response, int] | Response:
    """Query NewsAPI for live English cybersecurity headlines with graceful error handling."""
    if not NEWS_API_KEY or NEWS_API_KEY == "your_api_key_here":
        return (
            jsonify(
                {
                    "error": "News unavailable right now. Please try again later.",
                    "reason": "NEWS_API_KEY is not configured.",
                }
            ),
            503,
        )

    endpoint = "https://newsapi.org/v2/everything"
    params = {
        "q": "cybersecurity",
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 8,
        "apiKey": NEWS_API_KEY,
    }

    try:
        api_response = requests.get(endpoint, params=params, timeout=6)
        api_response.raise_for_status()
        payload = api_response.json()
        raw_articles = payload.get("articles", [])
        formatted: list[dict[str, str]] = []
        for item in raw_articles:
            title = (item.get("title") or "").strip()
            url = (item.get("url") or "").strip()
            source_name = ((item.get("source") or {}).get("name") or "Unknown Source").strip()
            if title and title != "[Removed]" and url:
                formatted.append(
                    {
                        "title": title,
                        "source": source_name,
                        "url": url,
                    }
                )
        if not formatted:
            return (
                jsonify({"error": "News unavailable right now. Please try again later."}),
                502,
            )
        return jsonify({"source": "newsapi_live", "articles": formatted})
    except (requests.RequestException, ValueError):
        return (
            jsonify({"error": "News unavailable right now. Please try again later."}),
            502,
        )


@app.route("/api/intelligence-feed")
def api_intelligence_feed() -> tuple[Response, int] | Response:
    """Validate Bearer token independently of browser session and return role-based intel."""
    auth_header = request.headers.get("Authorization", "").strip()
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "Access Denied: Missing or malformed Bearer token."}), 401

    token = auth_header[len("Bearer ") :].strip()
    token_role = ACTIVE_TOKENS.get(token)
    if not token_role:
        return jsonify({"error": "Access Denied: Invalid or revoked API token."}), 403

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    if token_role == "admin":
        reports = [
            {
                "id": "INTEL-ADM-901",
                "classification": "TOP SECRET // ADMIN CLEARANCE",
                "title": "State-Sponsored Infrastructure Probe Detected Across EU Energy Grid",
                "summary": "Correlated BGP hijack attempts and ICS/SCADA enumeration originating from relay cluster AS-49811.",
                "indicator": "198.51.100.44 | SHA256: 9f84c2...e10a",
                "timestamp": timestamp,
            },
            {
                "id": "INTEL-ADM-902",
                "classification": "EXECUTIVE BRIEF // ZERO-DAY",
                "title": "Pre-Disclosure Advisory: Hypervisor Escape Proof-of-Concept Circulating",
                "summary": "Private threat actor forums trading exploit chain targeting unpatched virtualization management daemons.",
                "indicator": "CVE-2026-PENDING | Vendor patch ETA 18h",
                "timestamp": timestamp,
            },
        ]
    else:
        reports = [
            {
                "id": "INTEL-ANL-204",
                "classification": "TLP:AMBER // ANALYST FEED",
                "title": "Credential Stuffing Wave Targeting Financial SaaS Tenants",
                "summary": "Distributed residential proxy burst observed using leaked third-party password pairs.",
                "indicator": "ASN-24940 | Rate: 1,400 req/min",
                "timestamp": timestamp,
            },
            {
                "id": "INTEL-ANL-205",
                "classification": "TLP:GREEN // MALWARE TELEMETRY",
                "title": "New Macro-Free Invoice Phishing Lures Distributing Infostealer",
                "summary": "SVG attachments redirect victims to spoofed document portals hosting ZIP payloads.",
                "indicator": "invoice-portal-verify[.]example | T1566.002",
                "timestamp": timestamp,
            },
        ]

    return jsonify({"role": token_role, "reports": reports})


@app.route("/cookie_check")
def cookie_check() -> str:
    """Inspect active browser-visible cookies vs server-side HttpOnly session status."""
    has_server_session = get_current_session() is not None
    return render_template("cookie_check.html", has_server_session=has_server_session)


@app.route("/contact")
def contact() -> str:
    """Render the CyberNews contact and tip submission form."""
    return render_template("contact_form.html", error=None)


@app.route("/submit-message", methods=["POST"])
def submit_message() -> Any:
    """Validate contact form submission, persist in messages table, and render confirmation."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()

    if not name or "@" not in email or len(message) < 5:
        return (
            render_template(
                "contact_form.html",
                error="Please provide your name, a valid email address, and a message (at least 5 characters).",
            ),
            400,
        )

    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    db = get_db()
    db.execute(
        "INSERT INTO messages (name, email, message, created_at) VALUES (?, ?, ?, ?)",
        (name, email, message, created_at),
    )
    db.commit()

    return render_template(
        "confirmation.html",
        name=name,
        email=email,
        message=message,
        created_at=created_at,
    )


@app.errorhandler(403)
def forbidden_error(error: Exception) -> tuple[str, int]:
    """Render custom 403 Unauthorized page."""
    return render_template("403.html"), 403


init_db()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)