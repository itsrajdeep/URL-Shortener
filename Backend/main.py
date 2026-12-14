import logging
import os
import random
import string
import time
import uuid

import psycopg
import redis
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import (  #Pydantic helps FastAPI understand and validate the incoming data.
    BaseModel,
    HttpUrl,
)

app = FastAPI() #creates the application

#CORS
default_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://url-shortener-chi-neon.vercel.app",
]
extra_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[*default_origins, *extra_origins],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

URL_CACHE_ENABLED = (
    os.getenv("URL_CACHE_ENABLED", "true").lower() == "true"
)

#Pydantic check
class URLRequest(BaseModel):
    url: HttpUrl #A request to /shorten should contain a field called url, and it should be a valid url.

#Postgres Connection
conn = psycopg.connect(
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    dbname=os.getenv("DB_NAME", "urlshortener"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "postgres"),
)
cur = conn.cursor()


def record_click(code:str):
    try:
        cur.execute(
            '''
            Insert into clicks (short_code) values (%s)
            ''',
            (code,)
        )
        conn.commit()
    except psycopg.Error:
        conn.rollback()
        logger.exception("Failed to record click for %s",code)


#Redis Connection
r = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
)

#rate-limit Dependency
Rate_Limit=10
WINDOW=60

def rate_limit(request:Request):
    ip=request.client.host
    key=f"rate_limit:{ip}"

    now = int(time.time()*1000)
    window_ms = WINDOW * 1000
    cutoff = now - window_ms

    try:
        while True:
            with r.pipeline() as pipe :
                try:
                    pipe.watch(key)
                    pipe.zremrangebyscore(key, "-inf", cutoff)
                    count=pipe.zcard(key)
                    if count>=Rate_Limit:
                        pipe.unwatch()
                        raise HTTPException(
                            status_code=429,
                            detail="Too many request"
                        )
                    pipe.multi()
                    pipe.zadd(
                        key,
                        {f"{now}:{uuid.uuid4().hex}": now}
                    )
                    pipe.expire(key,WINDOW)
                    pipe.execute()
                    break
                except redis.WatchError:
                    continue
    except HTTPException:
        raise
    except redis.RedisError:
        logger.exception("Redis rate limiter Failed")
        return


#Base62 Encoder code
characters = string.digits + string.ascii_lowercase + string.ascii_uppercase
def Base62Encode(number: int)->str:
    if number == 0:
        return "0"

    code= ""
    while number>0:
        remainder = number%62
        code = characters[remainder] + code
        number = number//62
    return code

#Code generater
def generate_code():
        code = random.randint(1,62**6-1)#will return a random code
        return Base62Encode(code)



#Shorten
@app.post("/shorten") #when someone sends a post request to this function runs the function defined below
def shorten(
    payload: URLRequest,
    http_request: Request,
    _: None = Depends(rate_limit),
):  #My /shorten API expects a JSON object containing a url string.
    original_url = str(payload.url)
    expires_at = None
    while True :
        short_code = generate_code()
        try:
            cur.execute(
               """
                INSERT INTO urls (short_code, original_url, expires_at)
                VALUES (%s, %s, %s)
                RETURNING short_code
                """,
                (short_code, original_url, expires_at)
            )
            conn.commit()
            break
        except psycopg.errors.UniqueViolation:
            conn.rollback()

    base_url = (
        os.getenv("BASE_URL", "").strip().rstrip("/")
        or str(http_request.base_url).rstrip("/")
    )
    return {
        "code": short_code,
        "short_url": f"{base_url}/{short_code}"
    }


# Redirect
@app.get("/{code}")
def redirect(code: str):
    original_url = None

    # Redis URL cache is optional.
    if URL_CACHE_ENABLED:
        try:
            original_url = r.get(code)

            if original_url:
                logger.info("CACHE HIT: %s", code)

        except redis.RedisError as e:
            logger.error("Redis cache read failed: %s", e)

    # Cache miss, or caching disabled: query PostgreSQL.
    if not original_url:
        cur.execute(
            """
            SELECT original_url
            FROM urls
            WHERE short_code = %s
              AND (
                  expires_at IS NULL
                  OR expires_at > CURRENT_TIMESTAMP
              )
            """,
            (code,)
        )

        row = cur.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="URL not found or expired"
            )

        original_url = row[0]

        # Populate Redis only when caching is enabled.
        if URL_CACHE_ENABLED:
            try:
                r.set(code, original_url, ex=300)
                logger.info("CACHE MISS; URL CACHED: %s", code)
            except redis.RedisError as e:
                logger.error("Redis cache write failed: %s", e)

    record_click(code)

    return RedirectResponse(
        url=original_url,
        status_code=302
    )


# Top 10 most-clicked URLs
@app.get("/stats/top")
def get_top_urls():
    cur.execute(
        """
        SELECT
            u.short_code,
            u.original_url,
            COUNT(c.id) AS total_clicks
        FROM urls AS u
        JOIN clicks AS c
            ON u.short_code = c.short_code
        GROUP BY u.short_code, u.original_url
        ORDER BY total_clicks DESC, u.short_code ASC
        LIMIT 10
        """
    )

    rows = cur.fetchall()

    return [
        {
            "short_code": row[0],
            "original_url": row[1],
            "total_clicks": row[2]
        }
        for row in rows
    ]


# Daily click statistics for a short URL
@app.get("/stats/{code}")
def get_stats(code: str):
    # Check that the short URL exists
    cur.execute(
        "SELECT 1 FROM urls WHERE short_code = %s",
        (code,)
    )

    if cur.fetchone() is None:
        raise HTTPException(
            status_code=404,
            detail="Short URL not found"
        )

    cur.execute(
        """
        SELECT
            clicked_at::date AS day,
            COUNT(*) AS clicks
        FROM clicks
        WHERE short_code = %s
        GROUP BY clicked_at::date
        ORDER BY day
        """,
        (code,)
    )

    rows = cur.fetchall()

    return [
        {
            "date": str(row[0]),
            "clicks": row[1]
        }
        for row in rows
    ]