from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import uuid
import asyncio
import logging
import bcrypt
import jwt
import resend
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = "HS256"
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '').strip()
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
LEAD_NOTIFICATION_EMAIL = os.environ.get('LEAD_NOTIFICATION_EMAIL', '')

if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("fynfit")


# ---------------------------------------------------------------------------
# Quiz Definition (16 questions, 4 categories)
# ---------------------------------------------------------------------------
QUIZ_QUESTIONS: List[Dict[str, Any]] = [
    # Savings
    {"id": "s1", "category": "savings", "question": "What percentage of your monthly income do you save?",
     "options": [
         {"id": "a", "label": "Less than 5%", "score": 1},
         {"id": "b", "label": "5% – 15%", "score": 3},
         {"id": "c", "label": "15% – 25%", "score": 6},
         {"id": "d", "label": "More than 25%", "score": 8},
     ]},
    {"id": "s2", "category": "savings", "question": "How many months of expenses can your emergency fund cover?",
     "options": [
         {"id": "a", "label": "I don’t have one", "score": 1},
         {"id": "b", "label": "Less than 3 months", "score": 3},
         {"id": "c", "label": "3 – 6 months", "score": 6},
         {"id": "d", "label": "More than 6 months", "score": 8},
     ]},
    {"id": "s3", "category": "savings", "question": "How often do you review your budget?",
     "options": [
         {"id": "a", "label": "Never", "score": 1},
         {"id": "b", "label": "Once a year", "score": 3},
         {"id": "c", "label": "Quarterly", "score": 6},
         {"id": "d", "label": "Monthly", "score": 8},
     ]},
    {"id": "s4", "category": "savings", "question": "How do you track your expenses?",
     "options": [
         {"id": "a", "label": "I don’t track them", "score": 1},
         {"id": "b", "label": "Roughly in my head", "score": 3},
         {"id": "c", "label": "In a spreadsheet", "score": 6},
         {"id": "d", "label": "Through a dedicated app", "score": 8},
     ]},
    # Money Behaviour
    {"id": "b1", "category": "behaviour", "question": "Do you carry credit card balances month to month?",
     "options": [
         {"id": "a", "label": "Almost always", "score": 1},
         {"id": "b", "label": "Often", "score": 3},
         {"id": "c", "label": "Sometimes", "score": 5},
         {"id": "d", "label": "Never – I pay in full", "score": 8},
     ]},
    {"id": "b2", "category": "behaviour", "question": "Which best describes how you feel about money decisions?",
     "options": [
         {"id": "a", "label": "Anxious or avoidant", "score": 1},
         {"id": "b", "label": "Often confused", "score": 3},
         {"id": "c", "label": "Mostly confident", "score": 6},
         {"id": "d", "label": "Fully in control", "score": 8},
     ]},
    {"id": "b3", "category": "behaviour", "question": "How often do you make impulse purchases worth more than 5% of your monthly income?",
     "options": [
         {"id": "a", "label": "Weekly", "score": 1},
         {"id": "b", "label": "Monthly", "score": 3},
         {"id": "c", "label": "Rarely", "score": 6},
         {"id": "d", "label": "Almost never", "score": 8},
     ]},
    {"id": "b4", "category": "behaviour", "question": "Do you openly discuss finances with your family or partner?",
     "options": [
         {"id": "a", "label": "I avoid it", "score": 1},
         {"id": "b", "label": "Occasionally", "score": 3},
         {"id": "c", "label": "Often", "score": 6},
         {"id": "d", "label": "Always – we plan together", "score": 8},
     ]},
    # Investments
    {"id": "i1", "category": "investments", "question": "Which best describes your investment portfolio?",
     "options": [
         {"id": "a", "label": "I don’t invest", "score": 1},
         {"id": "b", "label": "Only a savings account / FD", "score": 3},
         {"id": "c", "label": "Mutual funds or stocks", "score": 6},
         {"id": "d", "label": "Diversified across asset classes", "score": 8},
     ]},
    {"id": "i2", "category": "investments", "question": "What percentage of your income do you invest monthly?",
     "options": [
         {"id": "a", "label": "0%", "score": 1},
         {"id": "b", "label": "Less than 10%", "score": 3},
         {"id": "c", "label": "10% – 20%", "score": 6},
         {"id": "d", "label": "More than 20%", "score": 8},
     ]},
    {"id": "i3", "category": "investments", "question": "What is your typical investment time horizon?",
     "options": [
         {"id": "a", "label": "Less than a year", "score": 1},
         {"id": "b", "label": "1 – 3 years", "score": 3},
         {"id": "c", "label": "3 – 7 years", "score": 6},
         {"id": "d", "label": "7+ years", "score": 8},
     ]},
    {"id": "i4", "category": "investments", "question": "How do you typically react to a 20% market drop?",
     "options": [
         {"id": "a", "label": "Sell immediately", "score": 1},
         {"id": "b", "label": "Worry and lose sleep", "score": 3},
         {"id": "c", "label": "Hold and stay the course", "score": 6},
         {"id": "d", "label": "Buy more at lower prices", "score": 8},
     ]},
    # Insurance
    {"id": "n1", "category": "insurance", "question": "What is your health insurance coverage like?",
     "options": [
         {"id": "a", "label": "No coverage", "score": 1},
         {"id": "b", "label": "Employer-provided only", "score": 3},
         {"id": "c", "label": "Individual policy", "score": 6},
         {"id": "d", "label": "Family floater + top-up", "score": 8},
     ]},
    {"id": "n2", "category": "insurance", "question": "How much term life insurance do you have?",
     "options": [
         {"id": "a", "label": "None", "score": 1},
         {"id": "b", "label": "Less than 5× annual income", "score": 3},
         {"id": "c", "label": "5× – 10× annual income", "score": 6},
         {"id": "d", "label": "More than 10× annual income", "score": 8},
     ]},
    {"id": "n3", "category": "insurance", "question": "Have you set up a will and nominee documentation?",
     "options": [
         {"id": "a", "label": "No, not started", "score": 1},
         {"id": "b", "label": "Started but incomplete", "score": 3},
         {"id": "c", "label": "Mostly done", "score": 6},
         {"id": "d", "label": "Fully documented and updated", "score": 8},
     ]},
    {"id": "n4", "category": "insurance", "question": "How often do you review your insurance coverage?",
     "options": [
         {"id": "a", "label": "Never", "score": 1},
         {"id": "b", "label": "Set it years ago", "score": 3},
         {"id": "c", "label": "Yearly", "score": 6},
         {"id": "d", "label": "Yearly + after life changes", "score": 8},
     ]},
]

CATEGORY_META = {
    "savings": {"label": "Savings", "max_per_q": 8},
    "behaviour": {"label": "Money Behaviour", "max_per_q": 8},
    "investments": {"label": "Investments", "max_per_q": 8},
    "insurance": {"label": "Insurance", "max_per_q": 8},
}

CATEGORY_TIPS = {
    "savings": {
        "low": "Start tiny — automate a 5% transfer to a separate savings account on payday. Build an emergency fund of 3 months’ expenses before anything else.",
        "mid": "You’re saving, but room to grow. Try the 50-30-20 rule and push your emergency fund to 6 months.",
        "high": "Excellent savings habit. Next step: move idle cash into higher-yield instruments without compromising liquidity.",
    },
    "behaviour": {
        "low": "Your money mindset is holding you back. Spend 10 minutes weekly reviewing transactions — awareness is the first compounding habit.",
        "mid": "Good awareness. Reduce impulse buys with a 48-hour rule on any purchase above 5% of monthly income.",
        "high": "Strong financial behaviour. Mentor someone else — teaching solidifies the discipline.",
    },
    "investments": {
        "low": "Investing earlier matters more than investing perfectly. Begin a small monthly SIP in a diversified index fund.",
        "mid": "You’ve started — now diversify. Mix equity, debt, and a small alternative allocation matched to your time horizon.",
        "high": "You invest with discipline. Audit fees annually and rebalance to your target asset allocation.",
    },
    "insurance": {
        "low": "Without insurance, one event can erase years of savings. Prioritise term life (10× income) and a health policy this month.",
        "mid": "Coverage exists but check the gaps — riders, top-ups, and nominee details.",
        "high": "Well protected. Re-evaluate after major life events: marriage, child, home, business.",
    },
}


def compute_results(answers: List[Dict[str, str]]) -> Dict[str, Any]:
    """answers: [{question_id, option_id}]"""
    by_cat: Dict[str, Dict[str, int]] = {c: {"score": 0, "max": 0, "n": 0} for c in CATEGORY_META}
    answer_map = {a["question_id"]: a["option_id"] for a in answers}

    for q in QUIZ_QUESTIONS:
        cat = q["category"]
        by_cat[cat]["n"] += 1
        by_cat[cat]["max"] += CATEGORY_META[cat]["max_per_q"]
        chosen = answer_map.get(q["id"])
        if chosen is None:
            continue
        opt = next((o for o in q["options"] if o["id"] == chosen), None)
        if opt:
            by_cat[cat]["score"] += opt["score"]

    categories = []
    overall_score_sum = 0
    overall_max_sum = 0
    for cat, meta in CATEGORY_META.items():
        c = by_cat[cat]
        pct = round((c["score"] / c["max"]) * 100) if c["max"] else 0
        tier = "low" if pct < 40 else ("mid" if pct < 75 else "high")
        categories.append({
            "id": cat,
            "label": meta["label"],
            "score": c["score"],
            "max": c["max"],
            "percent": pct,
            "tier": tier,
            "tip": CATEGORY_TIPS[cat][tier],
        })
        overall_score_sum += c["score"]
        overall_max_sum += c["max"]

    overall_percent = round((overall_score_sum / overall_max_sum) * 100) if overall_max_sum else 0
    if overall_percent < 40:
        verdict = "Financially Fragile"
        verdict_message = "Your financial fitness needs attention. The good news: small, consistent steps create massive change."
    elif overall_percent < 60:
        verdict = "Getting in Shape"
        verdict_message = "You’ve started moving in the right direction. Focus on weak categories to level up fast."
    elif overall_percent < 80:
        verdict = "Financially Fit"
        verdict_message = "Solid foundations across the board. Optimise the last 20% to compound your wealth."
    else:
        verdict = "Peak Financial Fitness"
        verdict_message = "Exceptional discipline. You’re in the top tier — focus on legacy planning and impact."

    return {
        "overall_percent": overall_percent,
        "verdict": verdict,
        "verdict_message": verdict_message,
        "categories": categories,
    }


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id, "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


async def get_current_admin(request: Request) -> Dict[str, Any]:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password_hash": 0})
        if not user or user.get("role") != "admin":
            raise HTTPException(status_code=401, detail="Not authorized")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ---------------------------------------------------------------------------
# Email helper
# ---------------------------------------------------------------------------
async def send_lead_notification(lead: Dict[str, Any], result: Dict[str, Any]) -> None:
    if not RESEND_API_KEY or not LEAD_NOTIFICATION_EMAIL:
        logger.warning("Resend not configured — skipping lead notification email")
        return
    cats_html = "".join(
        f"<tr><td style='padding:6px 12px;border-bottom:1px solid #eee;'>{c['label']}</td>"
        f"<td style='padding:6px 12px;border-bottom:1px solid #eee;text-align:right;'><b>{c['percent']}%</b></td></tr>"
        for c in result["categories"]
    )
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:560px;margin:0 auto;color:#1A3626;">
      <h2 style="color:#1A3626;">New FynFit Lead</h2>
      <p><b>{lead['name']}</b> just completed the Financial Fitness Quiz.</p>
      <table style="width:100%;border-collapse:collapse;background:#F9F8F6;border-radius:8px;overflow:hidden;">
        <tr><td style="padding:8px 12px;">Email</td><td style="padding:8px 12px;text-align:right;">{lead['email']}</td></tr>
        <tr><td style="padding:8px 12px;">Phone</td><td style="padding:8px 12px;text-align:right;">{lead.get('phone','—')}</td></tr>
        <tr><td style="padding:8px 12px;">Overall Score</td><td style="padding:8px 12px;text-align:right;"><b>{result['overall_percent']}/100</b></td></tr>
        <tr><td style="padding:8px 12px;">Verdict</td><td style="padding:8px 12px;text-align:right;">{result['verdict']}</td></tr>
      </table>
      <h3 style="margin-top:24px;">Category Breakdown</h3>
      <table style="width:100%;border-collapse:collapse;">{cats_html}</table>
    </div>
    """
    params = {
        "from": SENDER_EMAIL,
        "to": [LEAD_NOTIFICATION_EMAIL],
        "subject": f"FynFit Lead: {lead['name']} scored {result['overall_percent']}/100",
        "html": html,
    }
    try:
        await asyncio.to_thread(resend.Emails.send, params)
        logger.info("Lead notification email sent")
    except Exception as e:
        logger.error(f"Failed to send lead notification: {e}")


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AnswerItem(BaseModel):
    question_id: str
    option_id: str


class LeadSubmission(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=30)
    answers: List[AnswerItem]


# ---------------------------------------------------------------------------
# App + Router
# ---------------------------------------------------------------------------
app = FastAPI()
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "FynFit API"}


@api_router.get("/quiz/questions")
async def get_questions():
    # Strip scores from public payload
    public = []
    for q in QUIZ_QUESTIONS:
        public.append({
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "options": [{"id": o["id"], "label": o["label"]} for o in q["options"]],
        })
    return {
        "questions": public,
        "categories": [{"id": k, "label": v["label"]} for k, v in CATEGORY_META.items()],
    }


@api_router.post("/leads")
async def submit_lead(payload: LeadSubmission):
    result = compute_results([a.model_dump() for a in payload.answers])

    lead_id = str(uuid.uuid4())
    doc = {
        "id": lead_id,
        "name": payload.name.strip(),
        "email": payload.email.lower().strip(),
        "phone": (payload.phone or "").strip(),
        "answers": [a.model_dump() for a in payload.answers],
        "result": result,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.leads.insert_one(doc)
    # Don't await: fire and forget email
    asyncio.create_task(send_lead_notification(doc, result))

    return {
        "result_id": lead_id,
        "result": result,
        "name": doc["name"],
    }


@api_router.get("/results/{result_id}")
async def get_result(result_id: str):
    doc = await db.leads.find_one({"id": result_id}, {"_id": 0, "answers": 0, "email": 0, "phone": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Result not found")
    return {
        "result_id": doc["id"],
        "name": doc["name"],
        "result": doc["result"],
        "created_at": doc["created_at"],
    }


# Auth
@api_router.post("/auth/login")
async def login(payload: LoginRequest, response: Response):
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user["id"], user["email"])
    response.set_cookie(
        key="access_token", value=token, httponly=True, secure=False,
        samesite="lax", max_age=43200, path="/",
    )
    return {"id": user["id"], "email": user["email"], "name": user.get("name"), "role": user.get("role"), "token": token}


@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"ok": True}


@api_router.get("/auth/me")
async def me(user: Dict[str, Any] = Depends(get_current_admin)):
    return user


# Admin
@api_router.get("/admin/leads")
async def list_leads(_: Dict[str, Any] = Depends(get_current_admin)):
    cursor = db.leads.find({}, {"_id": 0, "answers": 0}).sort("created_at", -1).limit(500)
    leads = await cursor.to_list(500)
    return {"leads": leads, "total": len(leads)}


@api_router.get("/admin/stats")
async def stats(_: Dict[str, Any] = Depends(get_current_admin)):
    total = await db.leads.count_documents({})
    pipeline = [{"$group": {"_id": None, "avg": {"$avg": "$result.overall_percent"}}}]
    avg = 0
    async for d in db.leads.aggregate(pipeline):
        avg = round(d.get("avg") or 0)
    return {"total_leads": total, "avg_score": avg}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    # Seed admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@fynfit.com").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "FynFit@2025")
    existing = await db.users.find_one({"email": admin_email})
    if existing is None:
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": admin_email,
            "password_hash": hash_password(admin_password),
            "name": "Admin",
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info(f"Seeded admin: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}},
        )
        logger.info(f"Updated admin password for: {admin_email}")
    await db.users.create_index("email", unique=True)
    await db.leads.create_index("created_at")


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
