"""Security headers shared by every transport."""
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
                    "Content-Security-Policy": CSP, "Permissions-Policy": "camera=(), microphone=(), geolocation=()"}

from app.config import CORS_ORIGINS

def cors_headers(origin: str = "") -> dict:
    """CORS lets the web page live on another host (for example a static site) and call this API. No cookies are used."""
    allowed = [o.strip() for o in CORS_ORIGINS.split(",") if o.strip()]
    if "*" in allowed: allow = "*"
    elif origin and origin in allowed: allow = origin
    else: return {}
    return {"Access-Control-Allow-Origin": allow, "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, X-Filename", "Access-Control-Max-Age": "86400", "Vary": "Origin"}
