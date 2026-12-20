"""Central settings. Everything can be overridden with environment variables."""
import os

VERSION = "1.2.0"
# Vercel serverless functions accept request bodies up to 4.5 MB, so uploads are capped at 4 MB everywhere.
MAX_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", 4 * 1024 * 1024))
RATE_LIMIT = int(os.environ.get("RATE_LIMIT", 30))        # analyses per IP per window
RATE_WINDOW = int(os.environ.get("RATE_WINDOW", 60))      # seconds
MIN_WORDS = 50
MIN_JOB_WORDS = 30
TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"      # behind a proxy (Vercel, nginx, a load balancer): use X-Forwarded-For for the client IP
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")          # "*" or a comma-separated list of allowed origins
