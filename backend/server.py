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

import events as ev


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
# Sections & Quiz (32 questions, 4 sections × 8)
# ---------------------------------------------------------------------------
SECTIONS = [
    {"id": "habits", "label": "Habits & Discipline",
     "subtitle": "On Habits, Discipline & Being Organised",
     "intro": "How you manage your day-to-day money — spending, planning, bills and documents.",
     "milestone": "Spending Behaviour Mapped"},
    {"id": "preparedness", "label": "Savings & Preparedness",
     "subtitle": "On Savings, Debt & Being Prepared",
     "intro": "Your safety net — emergency funds, debt, insurance, nominees and estate planning.",
     "milestone": "Resilience Layer Calibrated"},
    {"id": "investing", "label": "Investing & Wealth",
     "subtitle": "On Investing, Portfolio & Building Wealth",
     "intro": "How your money is working for you — income sources, goals, portfolio and tax.",
     "milestone": "Wealth Velocity Measured"},
    {"id": "mindset", "label": "Mindset & Wellbeing",
     "subtitle": "On Mindset, Financial Literacy & Well-Being",
     "intro": "How you think and feel about money — knowledge, confidence, risk and growth.",
     "milestone": "Money Psychology Decoded"},
]


def Q(qid, section, text, opts):
    """opts = list of (label, score) tuples"""
    return {
        "id": qid, "section": section, "question": text,
        "options": [{"id": chr(ord("a") + i), "label": lbl, "score": sc} for i, (lbl, sc) in enumerate(opts)],
    }


QUIZ_QUESTIONS: List[Dict[str, Any]] = [
    # ---------- 1. Habits & Discipline ----------
    Q("h1", "habits", "Currently, how are you managing your finances?", [
        ("No one but myself. I consider myself reasonably well-equipped to handle all the aspects of money management.", 5),
        ("My financial advisor — and I trust them completely.", 4),
        ("I leave all money-related matters to my spouse / parents.", 3),
        ("My financial advisor, although I'm uncertain about the advice I get.", 2),
        ("The relationship manager at my bank (do we really have a choice?).", 1),
        ("The investments suggested by my parents / relatives.", 2),
    ]),
    Q("h2", "habits", "How would you describe your spending habits and patterns?", [
        ("I track expenses, prioritize needs over wants, and align my spending with my long-term goals.", 5),
        ("I manage spending reasonably well — aware of where my money goes, with the occasional impulse purchase.", 4),
        ("My spending habits fluctuate — some months disciplined, others I overspend or lose track.", 3),
        ("I frequently overspend or rely on credit. I find it hard to stick to limits or track expenses.", 2),
        ("I rarely track my spending and often realize too late that I've spent more than I should.", 1),
    ]),
    Q("h3", "habits", "How often do you make impulse purchases or spend on things you don't really need?", [
        ("I rarely make impulse purchases. I spend intentionally, aligned with my goals and values.", 5),
        ("I occasionally indulge but stay within budget — never at the cost of savings or goals.", 4),
        ("I give in to impulse spending sometimes and feel a little regret, but it doesn't seriously affect my finances.", 3),
        ("I often spend impulsively (sales, stress) and it sometimes disrupts my savings or monthly plans.", 2),
        ("I regularly make unplanned purchases and often realize later I've overspent or bought things I don't need.", 1),
    ]),
    Q("h4", "habits", "How do you usually plan for and handle large expenses (vacations, major purchases, school fees)?", [
        ("I plan months/years in advance, set aside money specifically, and never let them disrupt my goals or cashflow.", 5),
        ("I usually anticipate them and prepare — sometimes I adjust my monthly budget to accommodate.", 4),
        ("I plan for a few big expenses but not all. If something unexpected pops up I rearrange savings or postpone.", 3),
        ("Large expenses catch me off-guard — I dip into emergency funds, take short-term loans, or rely on credit.", 2),
        ("I rarely plan for big expenses. They cause financial stress and I borrow or scramble last-minute.", 1),
    ]),
    Q("h5", "habits", "How consistent and prompt are you when paying your monthly expenses?", [
        ("I not only pay on time — I rotate them across credit cards to optimize rewards.", 5),
        ("I have auto-debit mandates set up from my bank account.", 4),
        ("I'm mostly punctual but occasionally miss a couple of payments.", 3),
        ("I often miss or delay payments because I forget or don't always have enough funds on time.", 2),
        ("I don't have a system. Bills pile up — I pay only when there's a disconnection or penalty notice.", 1),
    ]),
    Q("h6", "habits", "What are your thoughts and habits when it comes to using credit cards?", [
        ("I use them responsibly — for rewards/convenience — and always pay the full balance on time.", 5),
        ("I use them for regular expenses but track my spending and usually clear dues before interest kicks in.", 4),
        ("I use them occasionally but don't always monitor spending closely. I sometimes pay in parts if cash flow is tight.", 3),
        ("I often rely on credit cards for monthly expenses or emergencies, and I carry a balance more often than I'd like.", 2),
        ("I either avoid them completely (fear of debt) or I've used them carelessly and struggled with repayments.", 1),
    ]),
    Q("h7", "habits", "How much of your monthly income do you save or invest?", [
        ("I'm determined to exit the rat-race ASAP — I prioritize saving and investing over 30%.", 6),
        ("I'm proud to be saving and investing between 20–29%.", 5),
        ("Between 11–19%, depending on the month.", 4),
        ("Less than 10%.", 3),
        ("I don't have a structure — I make ad-hoc savings & investments.", 2),
        ("My current situation leaves very little room to save or invest.", 1),
        ("My expenses are more than my income.", -1),
    ]),
    Q("h8", "habits", "Can your family easily locate and access all your key financial documents if needed?", [
        ("Yes — everything is organized and digitally accessible. My family knows where it is and how to access it.", 5),
        ("Most documents are stored safely and my family knows how to find them, though a few may not be up to date.", 4),
        ("I have my documents but they're scattered. My family might need my help to locate or understand them.", 3),
        ("I have some records but not in any particular order. My family would struggle to find them without me.", 2),
        ("My documents are not organized and my family has no idea where to find them or how to access my accounts.", 1),
    ]),
    # ---------- 2. Savings & Preparedness ----------
    Q("p1", "preparedness", "Do you have an emergency fund to cover at least 9 months of expenses?", [
        ("Covid was a rude awakening — over and above 9 months I'm building a corpus for a side hustle / business.", 6),
        ("Absolutely — I have 9 months of expenses in accessible, low-risk instruments earmarked as emergency funds.", 5),
        ("I have around 6–9 months saved. It gives me good confidence if something unexpected happens.", 4),
        ("I've saved 3–6 months of expenses, but haven't yet built a full emergency fund.", 3),
        ("I have less than 3 months saved. An unexpected job loss or emergency would create stress.", 2),
        ("I have no dedicated emergency savings. I usually depend on loans, credit cards, or family if things go wrong.", 1),
        ("I don't see the need — my parents / inheritance will take care of that.", 0),
        ("I don't believe in keeping money idle — it's all invested (MFs, stocks, crypto, real estate).", 0),
    ]),
    Q("p2", "preparedness", "How effectively do you manage your current loans / EMIs?", [
        ("Not only do I pay on time — I make lump-sum prepayments to close debt as soon as possible.", 5),
        ("I have minimal or no debt. EMIs are well-planned, always paid on time, and comfortably fit my budget.", 4),
        ("I manage EMIs well and pay on time, though I occasionally need to adjust my monthly budget.", 3),
        ("I can handle my debts, but repayments take up a noticeable chunk and sometimes create financial pressure.", 2),
        ("I often struggle to maintain EMI payments — sometimes I need to borrow or rotate funds to meet obligations.", 1),
        ("I frequently miss EMI deadlines, rely heavily on credit, or feel overwhelmed by my current debt levels.", 0),
    ]),
    Q("p3", "preparedness", "Rule of thumb: a working individual needs a life cover of ~120× monthly income. How much life cover do you have?", [
        ("I have a life insurance cover of about 120× my monthly income.", 5),
        ("I have cover but it's only about 50–75% of the ideal requirement.", 4),
        ("I have cover but it's only about 25–50% of the ideal requirement.", 3),
        ("I bought a few policies just for tax-saving. I'm not sure of the actual coverage.", 2),
        ("I have minimal or outdated life insurance — haven't checked if it's enough.", 1),
        ("I don't see the need — I have enough assets to cover the loss of my future income.", 5),
        ("My faith doesn't allow me to have an insurance cover.", 0),
        ("My health condition doesn't allow me to have insurance cover.", 0),
    ]),
    Q("p4", "preparedness", "Rule of thumb: a working individual needs health cover of at least ₹10 lakhs. How much health cover do you have?", [
        ("Minimum ₹5L from my employer plus my own personal health insurance as a backup.", 5),
        ("Minimum ₹5L cover provided by my employer.", 4),
        ("Medical cover between ₹3L–₹5L, offered by my employer.", 3),
        ("Medical cover less than ₹3L.", 2),
        ("Minimal or outdated medical insurance — haven't checked if it's enough.", 1),
        ("I don't see the need — I have enough savings to cover medical expenses up to ₹10 lakhs.", 5),
        ("My faith doesn't allow me to have an insurance cover.", 0),
        ("My health condition doesn't allow me to have insurance cover.", 0),
    ]),
    Q("p5", "preparedness", "Rule of thumb: a critical illness cover of at least ₹25 lakhs is recommended. How much do you have?", [
        ("A cover of ₹50 lakhs and more.", 5),
        ("Cover between ₹15L and ₹25L.", 4),
        ("Cover between ₹10L and ₹15L.", 3),
        ("Some cover but it's provided only by my employer.", 2),
        ("Minimal or outdated critical illness insurance — haven't checked if it's enough.", 1),
        ("I don't see the need — I have enough savings to cover medical expenses up to ₹25 lakhs.", 5),
        ("My faith doesn't allow me to have an insurance cover.", 0),
        ("My health condition doesn't allow me to have insurance cover.", 0),
    ]),
    Q("p6", "preparedness", "Do you have any ongoing loans right now?", [
        ("What loans? I've never had any.", 6),
        ("I had loans but I've cleared them (what a relief!).", 5),
        ("Small / low-impact EMIs that don't strain my monthly cashflow.", 4),
        ("Yes — EMIs are under 30% of my income.", 3),
        ("Yes — EMIs are above 50% of my income (and I feel it).", 2),
        ("Yes — EMIs are above 75% of my income (and it's painful).", 1),
        ("No loans now, but considering one for home/car/education/marriage that will impact cashflow.", 3),
        ("No loans now, but considering one for home/car/education/marriage — it makes better sense to borrow and invest.", 6),
    ]),
    Q("p7", "preparedness", "Do you have nominees added across all your investments & bank accounts?", [
        ("Yes — nominees are added and up to date across everything.", 5),
        ("I have them updated, but a few need to be revised.", 4),
        ("Added on a few but not on all of them.", 3),
        ("I'm not sure — I need to check.", 2),
        ("No — it felt like too much of a hassle.", 1),
        ("No — I don't see the need; I don't have immediate family to nominate.", 5),
    ]),
    Q("p8", "preparedness", "Have you created a will for yourself?", [
        ("Yes — I have a legally valid will outlining how my assets should be distributed. It's updated and my family knows where it is.", 5),
        ("I've created a will, but it may need reviewing or updating.", 4),
        ("I've thought about it and know it's important, but I haven't actually put one in place yet.", 3),
        ("I'm not sure if I need one. Wouldn't updating the nominations serve the purpose?", 2),
        ("I don't have a will or estate plan. If something happened, my family wouldn't know how to manage my assets.", 1),
        ("I don't have financial assets, so I don't have a will.", 3),
    ]),
    # ---------- 3. Investing & Wealth ----------
    Q("i1", "investing", "At this time, how many income sources do you have?", [
        ("Multiple — investments, rentals, dividends, side ventures. Well-planned and steadily growing.", 5),
        ("One or two additional sources, or I'm actively building them.", 4),
        ("I've thought about it but haven't taken concrete steps yet.", 3),
        ("I rely entirely on one source and it often feels like a stretch.", 2),
        ("A single income source with no backup plan in case of job loss or business slowdown.", 1),
        ("I'm living on my pension / retirement income.", 5),
    ]),
    Q("i2", "investing", "How would you describe the current state of your net worth (assets minus liabilities)?", [
        ("Growing steadily each year. I track it regularly and can clearly see progress toward my long-term goals.", 5),
        ("Generally improving, though growth varies year to year depending on income, expenses, or markets.", 4),
        ("Roughly the same — I'm not fully sure, as I don't track it consistently.", 3),
        ("Likely decreased due to debt or expenses. I don't have a clear picture of where I stand.", 2),
        ("I've never really calculated or tracked my net worth. I wouldn't know where to begin.", 1),
    ]),
    Q("i3", "investing", "Do you have clearly defined financial goals with cost and time frames?", [
        ("Yes — well-defined short, medium and long-term goals, each with a cost, timeline, and investment plan.", 5),
        ("Some specific goals with estimated costs or time frames — but not all fully aligned with an investment strategy.", 4),
        ("I know what I want to achieve, but haven't put exact numbers or timelines to those goals.", 3),
        ("I think about my goals occasionally but make decisions based on what's happening in the moment.", 2),
        ("I don't have specific goals or plans. I mostly focus on managing current expenses and saving whatever's left.", 1),
    ]),
    Q("i4", "investing", "Are you on track to achieve your retirement or financial independence goals?", [
        ("Yes — clear target, timeline, systematic investing. I'm confident I'll achieve it.", 5),
        ("I've started, but I'm not sure if it's enough or fully aligned with my goals.", 4),
        ("I've thought about it but haven't calculated how much I'll need or how to reach it.", 3),
        ("Haven't started planning. I'm focused on current expenses and short-term goals.", 2),
        ("No savings or plan for retirement — I'll likely depend on family, inheritance, or government support.", 1),
        ("I am already retired.", 0),
    ]),
    Q("i5", "investing", "How would you describe your current investment portfolio?", [
        ("Well-diversified across asset classes (equity, debt, real estate, gold), aligned to goals, and reviewed regularly.", 5),
        ("A mix of investments with some clarity on why I hold them — though it could be better balanced or reviewed more often.", 4),
        ("Some investments here and there, but not part of a structured plan — more habit/advice than strategy.", 3),
        ("I invest occasionally in familiar or 'safe' options, but I'm not sure how well they're performing or fitting my goals.", 2),
        ("I don't really have an investment portfolio yet — most of my money is in savings or low-interest options.", 1),
    ]),
    Q("i6", "investing", "How often do you review or check in on your investment portfolio?", [
        ("Monthly or quarterly — I rebalance and adjust based on goals and market conditions.", 5),
        ("A few times a year, mostly to stay updated. Occasional changes when needed.", 4),
        ("Only when something comes up — market news, bonuses, or major expenses.", 3),
        ("Hardly ever. Most of the time I'm not sure how my investments are performing.", 2),
        ("I don't review my portfolio at all. Once I invest, I usually forget or avoid checking.", 1),
        ("I'm very anxious right now and check my portfolio every other day.", 1),
    ]),
    Q("i7", "investing", "How optimized is your investment portfolio (taxes, costs, liquidity)?", [
        ("Well-structured — mindful of taxation, minimal charges, right mix of liquid and long-term assets.", 5),
        ("I pay attention to tax efficiency and liquidity, but there's room to fine-tune.", 4),
        ("I have a basic idea, but I don't actively review or optimize. Liquidity is okay but not planned.", 3),
        ("I often realize later that taxes, lock-ins, or high charges have eaten into my returns.", 2),
        ("I've never thought about taxes, charges, or liquidity — I just focus on returns or safety.", 1),
    ]),
    Q("i8", "investing", "Do you actively plan and optimize your taxes each financial year?", [
        ("Taxes are optimized and I use investment strategies to lower my tax outflow further.", 6),
        ("Yes — I plan well in advance. Investments and declarations are aligned to legally minimize tax.", 5),
        ("I use common deductions and tax-saving options but could be more strategic.", 4),
        ("I think about tax planning only toward the end of the financial year.", 3),
        ("I scramble at the last minute to submit proofs or invest just to reduce tax.", 2),
        ("I don't do any tax planning. I pay whatever is deducted or calculated at year-end.", 1),
    ]),
    # ---------- 4. Mindset & Wellbeing ----------
    Q("m1", "mindset", "How would you rate your understanding of key money concepts (budgeting, investing, debt, insurance, planning)?", [
        ("I'm a rockstar — I know the pros & cons of the financial instruments needed for my well-being.", 5),
        ("A pro in the making — well-versed and always looking out for ways to learn more.", 4),
        ("I depend on my financial advisor — I believe they're trustworthy and I'm okay with that.", 3),
        ("Investments are not my cup of tea — it's too complicated.", 2),
        ("I'm not bothered — I'm just interested in tax savings.", 1),
    ]),
    Q("m2", "mindset", "How do you feel about your overall financial wellbeing and peace of mind today?", [
        ("Secure, confident, and in control. Money supports my goals and gives me peace of mind.", 5),
        ("Fairly comfortable, though I know there's room to strengthen and organize a few areas.", 4),
        ("Neither completely stressed nor confident — I manage okay but sometimes feel unsure about the future.", 3),
        ("I often worry about money, unexpected expenses, or not meeting future goals.", 2),
        ("I frequently feel anxious or helpless about money and don't have a clear plan to improve.", 1),
    ]),
    Q("m3", "mindset", "When you think about your financial future, how do you see it unfolding?", [
        ("I have a clear vision and roadmap. I'm confident I'm building lasting wealth and independence.", 5),
        ("Positive overall — I'm working toward my goals but still need to refine my plan and stay consistent.", 4),
        ("I think about it sometimes but don't have a concrete plan or vision. It feels uncertain.", 3),
        ("I worry about my future and feel unsure how to secure it. My plans feel reactive.", 2),
        ("I tend to avoid thinking about it — it feels overwhelming or out of my control.", 1),
    ]),
    Q("m4", "mindset", "How confident are you when it comes to making financial decisions?", [
        ("I make decisions with clarity and confidence, backed by research or expert advice.", 5),
        ("Fairly confident on most, though I sometimes seek reassurance or expert input before big ones.", 4),
        ("I make day-to-day decisions myself but feel unsure or hesitant about bigger or long-term choices.", 3),
        ("I often rely on others because I'm not confident in my understanding.", 2),
        ("I feel anxious, confused, or overwhelmed and tend to avoid money decisions until forced to act.", 1),
    ]),
    Q("m5", "mindset", "What's your approach to investment risk?", [
        ("I'm comfortable taking calculated risks for long-term gains and stay diversified for balance.", 5),
        ("I balance risk with safeguards — open to risk but protected via insurance and diversification.", 4),
        ("My responsibilities make me cautious — I limit exposure as much as possible.", 3),
        ("I take risks when I feel emotionally ready — more confidence than calculation.", 2),
        ("Risk feels overwhelming or unclear — I usually avoid it by default.", 1),
        ("It depends — my approach shifts with the situation or stage of life.", 2),
    ]),
    Q("m6", "mindset", "Do you invest time in improving your financial knowledge and awareness?", [
        ("Yes — I regularly read, watch or attend programs to improve my financial knowledge.", 5),
        ("I make an effort occasionally — through articles, videos or advice when I come across something relevant.", 4),
        ("I'm somewhat aware but don't actively seek out information or education on my own.", 3),
        ("I find financial topics confusing or boring, so I rarely try to learn more.", 2),
        ("I don't make any effort to learn about money or improve my financial knowledge.", 1),
        ("I prefer leaving it to my financial advisor — I'm sure they prioritize this.", 3),
    ]),
    Q("m7", "mindset", "How comfortable are you using leverage (loans / credit) as part of your wealth-building strategy?", [
        ("I'd consider it only after careful evaluation — returns must outweigh borrowing cost and risk. I'd seek professional advice.", 5),
        ("Open to the idea in principle, but cautious — only if it's a low-risk, well-researched opportunity.", 4),
        ("I'm not sure — I've heard success and failure stories. I'd need guidance before deciding.", 3),
        ("I'm uncomfortable taking loans for investments. I prefer using only my savings.", 2),
        ("Absolutely not — borrowing for anything other than essentials feels too risky or wrong.", 1),
    ]),
    Q("m8", "mindset", "Are you open to seeking professional financial advice or guidance when making important money decisions?", [
        ("Yes — I regularly consult a financial expert. I value professional input to make informed, strategic decisions.", 5),
        ("I seek advice for major moves but handle simpler decisions myself. Open to expert guidance when needed.", 4),
        ("I sometimes ask for advice but mostly rely on friends, family or online sources.", 3),
        ("I hesitate to take professional advice — unsure whom to trust or don't see enough value.", 2),
        ("I never seek financial advice and prefer to handle everything myself, even when uncertain.", 1),
    ]),
]

CATEGORY_TIPS = {
    "habits": {
        "low": "Your day-to-day money habits are your single biggest lever. Start with a 10-minute weekly review of your spending — awareness creates the discipline that compounds.",
        "mid": "Strong base. Lock in automation — auto-debits for bills, an auto-sweep on payday for savings — to remove friction and slip-ups.",
        "high": "Excellent habits. Document them — when life gets busier, systems beat willpower. Make sure your family can step in if needed.",
    },
    "preparedness": {
        "low": "Without a safety net, one event can erase years of progress. Build an emergency fund of 3 months first, then layer in life and health insurance.",
        "mid": "Coverage exists — now stress-test it. Are your nominees current, is your term cover ≥10× income, and does your medical cover include critical illness?",
        "high": "Strong preparedness. Audit annually and after life events (marriage, child, home). Make sure your will and document trail are accessible to family.",
    },
    "investing": {
        "low": "Time is the single biggest input to wealth. Start a small monthly SIP in a diversified index fund — the act of starting matters more than the amount.",
        "mid": "You're building. Now align — every rupee invested should map to a defined goal, time horizon and tax efficiency.",
        "high": "You invest with intent. Audit fees, rebalance to your target allocation, and consider tax-aware vehicles to compound the last 20%.",
    },
    "mindset": {
        "low": "Money anxiety is rarely about money — it's about clarity. Pick one topic (budgeting, SIPs, insurance) and spend 30 minutes a week learning. Confidence compounds.",
        "mid": "Good awareness. Find a sparring partner — a coach, an advisor, or a money-savvy friend — to pressure-test your bigger decisions.",
        "high": "You think clearly about money. Keep learning at the edges (taxation, derivatives, alt assets) and consider sharing your playbook — teaching deepens mastery.",
    },
}

PROFILE_OPTIONS = {
    "age_bracket": ["Under 25", "25–30", "31–35", "36–40", "41–45", "46–50", "51–55", "55+"],
    "profession": [
        "Salaried professional",
        "Self-Employed professional",
        "Salaried with a part-time business",
        "Business owner",
        "Retired (playing my second innings)",
        "On Sabbatical",
        "Proud Home-Maker",
        "Student aspiring to make a name for myself",
        "Financially Free (I don't need an active source of income)",
    ],
    "family_status": [
        "Married / partnered with children",
        "Married / partnered without children",
        "Single / separated / divorced / widowed with children",
        "Single / separated / divorced / widowed without children",
    ],
    "challenges": [
        "No challenges — I love playing the money game",
        "Not able to save — too many expenses / loans / commitments",
        "Not my cup of tea — I leave it to my spouse (or someone else)",
        "Too much information out there — not sure what's right for me",
        "Too risk-averse — I've always played it safe (FDs, PPFs) but I know I should invest",
        "Feel overwhelmed — not sure how to get started",
        "Non-supporting spouse — it's hard to talk to my partner about money",
        "Why bother — I'm too young / old to be prudent with money",
        "No time — work keeps me too busy",
        "Not sure if I'm getting the right advice",
        "I'm doing okay but I know I can do better with professional, personalised guidance",
    ],
    "webinar_optin": ["Heck no — even though I might need help", "Why not — I'd like to be notified"],
}


QUESTION_EXPLAINERS = {
    "h1": "How you make money decisions today reveals your starting point. There's no right answer — only awareness.",
    "h2": "Spending behaviour predicts wealth-building more accurately than income. Habits compound.",
    "h3": "Impulse purchases are the silent killer of financial goals. The 48-hour rule beats willpower every time.",
    "h4": "Big expenses don't have to derail you. Plan them in advance and they become exciting, not stressful.",
    "h5": "Late payments cost interest, fees and credit score. Auto-pay removes the chance to forget.",
    "h6": "Credit cards are a tool — not a trap. Used right, they're free leverage. Used wrong, they're 36% interest.",
    "h7": "Your savings rate matters more than your investment returns, especially in the first decade.",
    "h8": "If something happens to you, your family shouldn't have to play detective. Documents are care, not paranoia.",
    "p1": "An emergency fund is the difference between a setback and a catastrophe. Aim for 6–9 months.",
    "p2": "EMIs over 40% of income create chronic stress. Manage debt actively — don't just survive it.",
    "p3": "Term insurance is the cheapest protection you'll ever buy. Pure cover, no investment mixed in.",
    "p4": "Medical inflation in India runs ~14% a year. A ₹10L cover today won't cut it 10 years from now.",
    "p5": "Critical illness payouts cover loss of income during treatment — health insurance only covers hospital bills.",
    "p6": "Healthy debt builds assets. Bad debt funds consumption. The ratio tells your story.",
    "p7": "A missing nominee can lock your family out of your money for years. 10 minutes, lifelong gift.",
    "p8": "A will isn't morbid — it's responsible. Without one, the state decides who gets what.",
    "i1": "One income source is fragile. Multiple income streams = optionality and resilience.",
    "i2": "What gets measured gets managed. Track net worth quarterly to see progress, not just feel it.",
    "i3": "Goals without numbers are wishes. Numbers without timelines are dreams. Both — that's a plan.",
    "i4": "Retirement isn't an age — it's a number. Most people underestimate it by 30%.",
    "i5": "Diversification isn't owning many funds. It's owning different asset classes that behave differently.",
    "i6": "Review your portfolio quarterly. Check it daily and you'll panic; check it never and you'll drift.",
    "i7": "Costs compound, just like returns. A 1% fee over 30 years can cost you a third of your wealth.",
    "i8": "Tax-saving in March is rushed; tax-planning in April is strategic. Same money, different outcome.",
    "m1": "Financial literacy isn't optional anymore. It's a basic life skill — like reading.",
    "m2": "Money anxiety usually shrinks when you face it head-on. Avoidance makes it grow.",
    "m3": "Your future self is built today, decision by decision. Write your vision down.",
    "m4": "Confidence comes from clarity, not from certainty. Knowing why you decided beats waiting to be sure.",
    "m5": "Risk isn't volatility — it's permanent loss. Volatility you can wait out.",
    "m6": "Compounding knowledge beats compounding interest. The most expensive lessons are the ones you avoid learning.",
    "m7": "Borrowing to invest works only when the return is contractual, not hopeful. Margin amplifies — in both directions.",
    "m8": "A good advisor saves you from yourself. The fee is usually less than the mistake.",
}


PRESCRIPTIVE_ACTIONS = {
    "h1": "Take ownership of your money by reading one financial book this month — start with 'I Will Teach You to Be Rich' (Sethi) or 'Let's Talk Money' (Monika Halan).",
    "h2": "Install a spending-tracker app (e.g., Money Manager, Walnut) and log every expense for 30 days — awareness is the first lever.",
    "h3": "Apply a 48-hour cool-off rule on any purchase >5% of monthly income. Add the item to a wish-list and decide after 2 days.",
    "h4": "List your next 3 large expenses (vacation, school fees, big purchase) and start a separate sinking-fund SIP for each.",
    "h5": "Set auto-debit mandates for every recurring bill this week — utilities, EMIs, subscriptions, insurance premiums.",
    "h6": "Move to a cards-paid-in-full model: set an auto-debit to clear the full statement balance by the due date every month.",
    "h7": "Automate a fixed 20% monthly transfer to investments on payday — pay yourself first, before any other expense.",
    "h8": "Create a one-page 'financial dossier' (accounts, policies, nominees, advisor contact) and share its location with your spouse / family.",
    "p1": "Build an emergency fund of at least 6 months of expenses in a liquid mutual fund or sweep-in FD — start with 1 month and build monthly.",
    "p2": "Restructure your highest-interest loans first (snowball / avalanche). Aim to keep total EMIs under 40% of take-home income.",
    "p3": "Buy a pure-term life cover of at least 10–15× your annual income. Term plans cost a fraction of endowment policies.",
    "p4": "Upgrade your family-floater health cover to at least ₹10L plus a ₹25L super top-up — the marginal premium is small.",
    "p5": "Add a critical illness rider or standalone CI cover of at least ₹25L — it pays out a lump sum on diagnosis.",
    "p6": "Audit every loan: rate, EMI, balance. Negotiate or refinance high-rate personal loans / credit-card debt this quarter.",
    "p7": "Open the apps for every bank account, MF folio, insurance policy and demat — update the nominee on every single one this weekend.",
    "p8": "Draft a basic will via Will.live, EZWill or a lawyer — it takes under an hour and protects your family from years of paperwork.",
    "i1": "Build a second income stream this year — consulting, royalties, dividends, or a small side venture. Single-income households are fragile.",
    "i2": "Calculate your net worth (assets − liabilities) today and re-check it every quarter — tracking is half the battle.",
    "i3": "Write down your top 3 financial goals with the target amount, timeline, and a monthly SIP that gets you there.",
    "i4": "Use a retirement calculator (FinCalC, ET retirement planner) to estimate your number — then start a dedicated retirement SIP.",
    "i5": "Diversify across equity (60–70%), debt (20–30%) and gold (5–10%). Use index funds for low cost, broad coverage.",
    "i6": "Add a quarterly portfolio review to your calendar. Rebalance to your target allocation; don't react to weekly noise.",
    "i7": "Audit fund expense ratios, exit loads and lock-ins. Shift expensive funds to direct plans of equivalent index funds.",
    "i8": "Plan your taxes in April, not March — spread your 80C, NPS and HRA strategies across the year for better cashflow.",
    "m1": "Spend 30 minutes a week on financial education. Subscribe to one credible source (Zerodha Varsity, The Ken's Stock Story).",
    "m2": "Write down 3 specific money worries today and the smallest next action for each — clarity dissolves anxiety.",
    "m3": "Create a 1-page 5-year vision: career, income, lifestyle, family. Reverse-engineer monthly habits to match.",
    "m4": "Make a 'pro-con + cost-of-doing-nothing' note for every big money decision — bias toward action over analysis-paralysis.",
    "m5": "Take a risk-profile quiz on Value Research or Morningstar — then align your equity-debt ratio to your true risk capacity.",
    "m6": "Pick one money book + one finance podcast this month. Compound knowledge beats compound interest, eventually.",
    "m7": "If you ever borrow to invest, write the worst-case scenario down first. Borrow only when the return is contractual (not hopeful).",
    "m8": "Book one paid session with a SEBI-registered financial advisor this quarter — a fresh outside view is high-leverage.",
}


def derive_money_personality(answer_map: Dict[str, str], categories: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return 2-4 behavioural tags derived from quiz answers."""
    tags = []
    def opt_score(qid):
        q = next((q for q in QUIZ_QUESTIONS if q["id"] == qid), None)
        if not q:
            return 0, 8
        opt = next((o for o in q["options"] if o["id"] == answer_map.get(qid)), None)
        return (opt["score"] if opt else 0), max(o["score"] for o in q["options"])

    h2_s, h2_m = opt_score("h2")  # spending habits
    h3_s, _ = opt_score("h3")     # impulse purchases
    h7_s, h7_m = opt_score("h7")  # savings %
    h6_s, _ = opt_score("h6")     # credit card behaviour
    m1_s, _ = opt_score("m1")     # financial literacy
    m4_s, m4_m = opt_score("m4")  # decision confidence
    m5_s, m5_m = opt_score("m5")  # risk appetite
    m6_s, _ = opt_score("m6")     # learning effort
    m8_s, _ = opt_score("m8")     # seek advice
    i5_s, _ = opt_score("i5")     # portfolio quality
    i6_s, _ = opt_score("i6")     # portfolio review frequency
    i7_s, i7_m = opt_score("i7")  # portfolio optimisation
    i8_s, _ = opt_score("i8")     # tax planning

    # Impulsive Spender
    if (h3_s <= 2 or h2_s <= 2):
        tags.append({"id": "impulsive_spender", "label": "Impulsive Spender",
                     "emoji": "💸",
                     "description": "You feel the pull of in-the-moment purchases more than most. Awareness alone can shift this — try a 48-hour rule on anything above 5% of monthly income."})
    # Avoidance Tendency
    if (m4_s <= 2 or m6_s <= 2):
        tags.append({"id": "avoidance", "label": "Avoidance Tendency",
                     "emoji": "🙈",
                     "description": "Money decisions feel heavier than they should. The smallest weekly habit — even 10 minutes of review — dissolves this faster than any single big move."})
    # Optimisation Obsession
    if h7_s >= h7_m - 1 and i7_s >= i7_m - 1 and i8_s >= 5:
        tags.append({"id": "optimisation_obsession", "label": "Optimiser",
                     "emoji": "🧠",
                     "description": "You're tuned to squeeze every basis point. Watch out for over-optimising small wins while bigger life calls go unmade."})
    # Risk Paralysis
    if m5_s <= 2:
        tags.append({"id": "risk_paralysis", "label": "Risk Paralysis",
                     "emoji": "🛑",
                     "description": "Volatility feels like danger. In a long horizon, the bigger risk is staying out of the market entirely."})
    # Confident Self-Reliant
    if m1_s >= 4 and m4_s >= 4 and m8_s <= 3:
        tags.append({"id": "self_reliant", "label": "Confident Self-Reliant",
                     "emoji": "🦅",
                     "description": "You handle your money your way. The blindspot to watch: even confident self-doers benefit from one outside check-in a year."})
    # Goal-driven Builder
    inv = next((c for c in categories if c["id"] == "investing"), {}).get("percent", 0)
    if inv >= 70 and h7_s >= 4:
        tags.append({"id": "goal_builder", "label": "Goal-Driven Builder",
                     "emoji": "🎯",
                     "description": "You save with intent and invest with discipline. Codify your goals on paper so partners and advisors can rally behind them."})
    # Cash-flow First
    cashflow_q = ["h1", "h2", "h4", "h5", "h6"]
    cf_score = sum(opt_score(q)[0] for q in cashflow_q)
    cf_max = sum(opt_score(q)[1] for q in cashflow_q)
    if cf_max and (cf_score / cf_max) >= 0.75 and inv < 60:
        tags.append({"id": "cashflow_first", "label": "Cash-Flow First",
                     "emoji": "💧",
                     "description": "Your daily money flow is tight — wealth-building hasn't caught up yet. You're ready to graduate to compounding."})
    # Default fallback if nothing triggered
    if not tags:
        tags.append({"id": "balanced", "label": "Balanced Pragmatist",
                     "emoji": "⚖️",
                     "description": "No strong skews in your money behaviour. That's rare and underrated — keep building."})
    return tags[:4]


SEVEN_PILLARS = {
    "cashflow": {"label": "Spending Discipline", "qs": ["h1", "h2", "h4", "h5"]},
    "savings": {"label": "Wealth Velocity", "qs": ["h7", "p1"]},
    "investing": {"label": "Investment Behaviour", "qs": ["i1", "i2", "i5", "i6", "i7"]},
    "debt": {"label": "Debt Resilience", "qs": ["h6", "p2", "p6"]},
    "protection": {"label": "Financial Resilience", "qs": ["p3", "p4", "p5", "p7", "p8", "h8"]},
    "behaviour": {"label": "Money Psychology", "qs": ["h3", "m2", "m4", "m5"]},
    "planning": {"label": "Long-Term Planning", "qs": ["i3", "i4", "i8", "m3", "m6", "m8"]},
}


def compute_seven_pillars(answer_map: Dict[str, str]) -> List[Dict[str, Any]]:
    out = []
    for pid, meta in SEVEN_PILLARS.items():
        total, mx = 0, 0
        for qid in meta["qs"]:
            q = next((q for q in QUIZ_QUESTIONS if q["id"] == qid), None)
            if not q:
                continue
            max_s = max(o["score"] for o in q["options"])
            mx += max_s
            opt = next((o for o in q["options"] if o["id"] == answer_map.get(qid)), None)
            if opt:
                total += max(0, opt["score"])
        pct = round((total / mx) * 100) if mx else 0
        pct = max(0, min(100, pct))
        tier = "low" if pct < 40 else ("mid" if pct < 75 else "high")
        out.append({"id": pid, "label": meta["label"], "percent": pct, "tier": tier})
    return out


def derive_roadmap(top_improvements: List[Dict[str, Any]], categories: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, str]]]:
    """Split improvements into 30 / 60-90 / 90+ day buckets. Educational not advisory."""
    # 30-day: cashflow + protection (urgent, foundational)
    # 60-90: investing + planning
    # 90+: optimisation
    bucket_30, bucket_60, bucket_90 = [], [], []
    urgent_sections = {"habits", "preparedness"}
    mid_sections = {"investing"}
    for t in top_improvements:
        action = {"area": t["section_label"], "action": t["action"]}
        if t["section"] in urgent_sections:
            bucket_30.append(action)
        elif t["section"] in mid_sections:
            bucket_60.append(action)
        else:
            bucket_90.append(action)

    # Pad each bucket with section-level nudges if empty
    fillers_30 = [
        {"area": "Cash Flow", "action": "Automate every recurring bill payment this week — utilities, EMIs, subscriptions, premiums."},
        {"area": "Savings", "action": "Set up an auto-debit transfer of a fixed % of your income to a separate savings account on payday."},
    ]
    fillers_60 = [
        {"area": "Protection", "action": "Audit your term life cover — aim for ~10× annual income. If short, get a quote (term plans cost 1/10th of endowment)."},
        {"area": "Insurance", "action": "Review your health cover. Top up to ₹25L+ through a super top-up if you're currently at ₹5–10L."},
    ]
    fillers_90 = [
        {"area": "Investing", "action": "Define one money goal with a number and date. Reverse-engineer the monthly SIP needed."},
        {"area": "Planning", "action": "Book a 30-minute review with a SEBI-registered advisor — annual check-up keeps the plan honest."},
    ]
    while len(bucket_30) < 3 and fillers_30:
        bucket_30.append(fillers_30.pop(0))
    while len(bucket_60) < 3 and fillers_60:
        bucket_60.append(fillers_60.pop(0))
    while len(bucket_90) < 3 and fillers_90:
        bucket_90.append(fillers_90.pop(0))

    return {
        "next_30_days": bucket_30[:3],
        "next_60_days": bucket_60[:3],
        "next_90_days": bucket_90[:3],
    }


# ---------------------------------------------------------------------------
# Specific Observations — number-driven, answer-grounded analytical statements
# (powers the "real intelligence" trust signal on Results)
# ---------------------------------------------------------------------------
# id-of-question → list of (option_id → tailored observation dict)
# Each observation: {label, observation, severity: "strength"|"watch"|"gap"}
SPECIFIC_OBSERVATIONS: Dict[str, Dict[str, Dict[str, str]]] = {
    "h7": {  # Savings rate
        "a": {"label": "Savings rate",  "severity": "strength",
              "observation": "You're channelling 30%+ of monthly income into savings & investments — that puts you in the rare top decile of Indian earners. At this pace, financial independence is a question of time, not possibility."},
        "b": {"label": "Savings rate",  "severity": "strength",
              "observation": "A 20–29% savings rate is the textbook 'compounding zone' — sustained over 15+ years it typically clears the lifetime-wealth threshold most people miss."},
        "c": {"label": "Savings rate",  "severity": "watch",
              "observation": "You're saving 11–19% of income. Solid — but the gap between this and the 25% target compounds: roughly ~₹18L lost over a 10-year horizon at 12% CAGR on a ₹1L/month income."},
        "d": {"label": "Savings rate",  "severity": "gap",
              "observation": "A savings rate under 10% leaves almost no room for compounding. Even raising it to 15% on auto-debit shifts trajectory more than any investment-return optimisation will."},
        "e": {"label": "Savings rate",  "severity": "gap",
              "observation": "Ad-hoc savings without a fixed % means your wealth is whatever happens to be left over. Automating even 10% on payday is the single highest-leverage move you can make."},
        "f": {"label": "Savings rate",  "severity": "gap",
              "observation": "Tight cashflow leaves little room to save today — but your fitness score will move significantly once even ₹1,000/month is automated into an SIP. Start small; compounding doesn't care about the starting number."},
        "g": {"label": "Savings rate",  "severity": "gap",
              "observation": "Spending more than you earn is a five-alarm signal — it eats into future-you's options. Stabilising cashflow this quarter is more urgent than any investment decision."},
    },
    "p1": {  # Emergency fund coverage
        "a": {"label": "Emergency runway", "severity": "strength",
              "observation": "Your emergency reserve would absorb 9+ months of expenses — that's elite preparedness. Most peers in your bracket sit at <3 months."},
        "b": {"label": "Emergency runway", "severity": "strength",
              "observation": "A 9-month buffer is the gold standard — it absorbs a layoff, a medical event and a relocation simultaneously without touching investments."},
        "c": {"label": "Emergency runway", "severity": "strength",
              "observation": "6–9 months of expenses parked liquid is enough to ride out most disruption events without selling investments at a loss. You're insulated."},
        "d": {"label": "Emergency runway", "severity": "watch",
              "observation": "3–6 months is a working buffer but tight. A single medical event in the family typically burns through it; aim to extend to 6+ months over the next 2 quarters."},
        "e": {"label": "Emergency runway", "severity": "gap",
              "observation": "Under 3 months of liquidity means a routine setback (job change, surgery, family help) forces you into credit-card debt or premature investment exits — at exactly the wrong time."},
        "f": {"label": "Emergency runway", "severity": "gap",
              "observation": "No dedicated emergency corpus is the single biggest structural vulnerability in any portfolio. Even ₹50K parked in a liquid fund this month materially de-risks the next 12."},
        "g": {"label": "Emergency runway", "severity": "watch",
              "observation": "Counting on inheritance or family for emergencies works until it doesn't. A self-funded 3–6 month buffer is a cheap insurance against family-finance entanglement."},
        "h": {"label": "Emergency runway", "severity": "gap",
              "observation": "Treating fully-invested as 'emergency-ready' ignores the worst-case correlation problem — markets sell off precisely when emergencies cluster. Keep at least 3 months in pure liquidity."},
    },
    "p3": {  # Life cover vs 120× monthly income
        "a": {"label": "Life cover",   "severity": "strength",
              "observation": "Your life cover is at or near the 120× monthly-income benchmark — your dependants would have ~10 years of income replacement. That's a textbook protection layer."},
        "b": {"label": "Life cover",   "severity": "watch",
              "observation": "Your life cover is at roughly 50–75% of the recommended benchmark. Topping up to ~120× monthly income via pure-term insurance typically costs under ₹2,000/month for most age brackets."},
        "c": {"label": "Life cover",   "severity": "gap",
              "observation": "At 25–50% of the recommended cover, a sudden income loss would leave your dependants short by years of expenses. Pure-term cover is the most-underpriced safety net in personal finance."},
        "d": {"label": "Life cover",   "severity": "gap",
              "observation": "Tax-saving endowment policies typically deliver cover at 4–6× annual income — well short of the 120× monthly benchmark. The protection gap is usually 5–10×, not 1.5×."},
        "e": {"label": "Life cover",   "severity": "gap",
              "observation": "Without a clear view of your sum-assured vs. the 120× monthly-income benchmark, your family is exposed to an unknown — likely large — protection gap."},
    },
    "p4": {  # Health cover
        "a": {"label": "Health cover", "severity": "strength",
              "observation": "Employer ₹5L + personal cover is the right structural defence — most major hospital bills now run ₹8–25L. Your portability is also protected if you switch jobs."},
        "c": {"label": "Health cover", "severity": "watch",
              "observation": "Employer-only cover of ₹3–5L runs out fast against current Indian medical inflation (~14% p.a.). A personal ₹10–25L floater closes the gap for under ₹15K/year."},
        "d": {"label": "Health cover", "severity": "gap",
              "observation": "Under ₹3L of medical cover is materially under-protected — a single ICU week in a tier-1 hospital can clear it. Super top-ups of ₹25L+ are available for ~₹6K–₹10K/year."},
        "e": {"label": "Health cover", "severity": "gap",
              "observation": "Without clarity on your current cover, you're flying blind on the single largest non-housing financial risk facing Indian households. 30 minutes today closes the gap."},
    },
    "p5": {  # Critical Illness
        "a": {"label": "Critical illness cover", "severity": "strength",
              "observation": "A ₹50L+ critical-illness cover handles both treatment cost and the 6–18 months of lost income that typically follow a serious diagnosis. Few Indians have this."},
        "d": {"label": "Critical illness cover", "severity": "gap",
              "observation": "Employer-only critical illness cover ends the day you change jobs — and is when you need it most. A personal CI cover of ₹25L+ is the structural fix."},
        "e": {"label": "Critical illness cover", "severity": "gap",
              "observation": "Critical illness payouts cover *loss of income*, not just hospital bills. Without one, a non-fatal-but-disabling event puts the entire household budget in jeopardy."},
    },
    "p6": {  # EMI / debt to income
        "d": {"label": "Debt load", "severity": "watch",
              "observation": "EMIs at ~30% of income is the borderline. Comfortable today, but a single rate hike or income dip pushes it into the danger zone. Aggressive principal prepayment is the simplest fix."},
        "e": {"label": "Debt load", "severity": "gap",
              "observation": "EMIs above 50% of income mean over half of every rupee you earn is already committed before you start the month. Refinancing or consolidating high-rate debt this quarter is the single biggest cashflow lever you have."},
        "f": {"label": "Debt load", "severity": "gap",
              "observation": "EMIs above 75% of income is structurally unsustainable — credit utilisation typically spikes, savings collapse, and a small shock cascades. Restructure aggressively now while you still have headroom."},
    },
    "i1": {  # Income sources
        "a": {"label": "Income concentration", "severity": "strength",
              "observation": "Multiple income streams — earned, rental, dividend, business — give you optionality most peers don't have. A single setback rarely takes you out."},
        "d": {"label": "Income concentration", "severity": "watch",
              "observation": "100% reliance on a single income source is a fragile setup. Building even one secondary stream — consulting, dividends, royalties — over 12 months materially de-risks the household."},
        "e": {"label": "Income concentration", "severity": "gap",
              "observation": "A single income source with no backup means your entire household runs on one signature. The cheapest hedge is a deliberate 6–12 month plan for a second stream."},
    },
}


def derive_specific_observations(answer_map: Dict[str, str]) -> List[Dict[str, Any]]:
    """
    Generate up to 6 number-driven, answer-grounded observations.
    Picks gaps first (highest trust-trigger), then strengths.
    """
    out: List[Dict[str, Any]] = []
    for qid, by_option in SPECIFIC_OBSERVATIONS.items():
        chosen = answer_map.get(qid)
        if not chosen:
            continue
        obs = by_option.get(chosen)
        if not obs:
            continue
        out.append({
            "id": f"{qid}-{chosen}",
            "qid": qid,
            "label": obs["label"],
            "observation": obs["observation"],
            "severity": obs["severity"],
        })
    # Prioritise gaps → watches → strengths (gaps build the most trust by
    # showing the engine isn't sugar-coating).
    sev_rank = {"gap": 0, "watch": 1, "strength": 2}
    out.sort(key=lambda o: sev_rank.get(o["severity"], 9))
    return out[:6]


# ---------------------------------------------------------------------------
# Confidence indicator — "Assessment confidence: High / Medium / Low"
# ---------------------------------------------------------------------------
def derive_confidence(answer_map: Dict[str, str]) -> Dict[str, Any]:
    total_qs = len(QUIZ_QUESTIONS)
    answered = sum(1 for q in QUIZ_QUESTIONS if q["id"] in answer_map)
    completion = round((answered / total_qs) * 100) if total_qs else 0

    # Pattern consistency: penalise users who clicked the same option letter
    # for the majority of questions (lazy-clicking signal). We use the per-
    # question chosen-letter; since options are shuffled client-side per
    # session, the underlying score variance is the truer signal — but the
    # letter distribution is a useful additional heuristic.
    chosen_scores: List[int] = []
    letter_counts: Dict[str, int] = {}
    for q in QUIZ_QUESTIONS:
        letter = answer_map.get(q["id"])
        if not letter:
            continue
        letter_counts[letter] = letter_counts.get(letter, 0) + 1
        opt = next((o for o in q["options"] if o["id"] == letter), None)
        if opt:
            chosen_scores.append(opt["score"])

    most_common_letter_share = (max(letter_counts.values()) / answered) if answered else 0
    score_variance = 0.0
    if chosen_scores:
        mean = sum(chosen_scores) / len(chosen_scores)
        score_variance = sum((s - mean) ** 2 for s in chosen_scores) / len(chosen_scores)

    # Composite confidence (0-100)
    pattern_score = max(0, 100 - round(most_common_letter_share * 100))  # higher = more variety
    variance_score = min(100, round(score_variance * 25))                # 0..~100 (typical var 1-4)
    confidence_pct = round(0.5 * completion + 0.3 * pattern_score + 0.2 * variance_score)
    confidence_pct = max(0, min(100, confidence_pct))

    if confidence_pct >= 80:
        label = "High"
        message = f"All {answered}/{total_qs} answered with clear behavioural variance — the engine has strong signal to work with."
    elif confidence_pct >= 60:
        label = "Medium"
        message = f"{answered}/{total_qs} answered. Some patterns suggest a quick re-take on a few questions could sharpen the read."
    else:
        label = "Low"
        message = f"{answered}/{total_qs} answered with limited variance — interpret the score as directional rather than precise."

    signals = [
        {"label": "Completion", "value": f"{answered}/{total_qs}"},
        {"label": "Answer variety", "value": f"{pattern_score}/100"},
        {"label": "Behavioural spread", "value": f"{variance_score}/100"},
    ]
    return {"label": label, "percent": confidence_pct, "message": message, "signals": signals}


# ---------------------------------------------------------------------------
# Scenario impacts — "What would happen if I improved this answer?"
# Lets the user see the swing of the top-3 levers in concrete +N point terms.
# ---------------------------------------------------------------------------
def _overall_with_override(answer_map: Dict[str, str], override_qid: str, override_score: int) -> int:
    """Recompute overall_percent with one question's score replaced."""
    by_section: Dict[str, Dict[str, int]] = {s["id"]: {"score": 0, "max": 0} for s in SECTIONS}
    for q in QUIZ_QUESTIONS:
        sec = q["section"]
        max_score = max(o["score"] for o in q["options"])
        by_section[sec]["max"] += max_score
        if q["id"] == override_qid:
            chosen_score = override_score
        else:
            chosen = answer_map.get(q["id"])
            chosen_score = 0
            if chosen:
                opt = next((o for o in q["options"] if o["id"] == chosen), None)
                if opt:
                    chosen_score = opt["score"]
        by_section[sec]["score"] += chosen_score
    section_pcts = []
    for s in SECTIONS:
        c = by_section[s["id"]]
        pct = round((c["score"] / c["max"]) * 100) if c["max"] else 0
        section_pcts.append(max(0, min(100, pct)))
    overall = round(sum(section_pcts) / len(section_pcts)) if section_pcts else 0
    return max(0, min(100, overall))


def derive_scenario_impacts(answer_map: Dict[str, str], top_improvements: List[Dict[str, Any]],
                            current_overall: int) -> List[Dict[str, Any]]:
    """For each top improvement, compute the overall-score lift from picking the best option."""
    out = []
    for t in top_improvements:
        q = next((q for q in QUIZ_QUESTIONS if q["id"] == t["qid"]), None)
        if not q:
            continue
        best = max(q["options"], key=lambda o: o["score"])
        new_overall = _overall_with_override(answer_map, t["qid"], best["score"])
        lift = max(0, new_overall - current_overall)
        out.append({
            "qid": t["qid"],
            "lift": lift,
            "from": current_overall,
            "to": new_overall,
            "ideal_option": best["label"],
        })
    return out


def compute_results(answers: List[Dict[str, str]]) -> Dict[str, Any]:
    by_section: Dict[str, Dict[str, Any]] = {s["id"]: {"score": 0, "max": 0, "q_gaps": []} for s in SECTIONS}
    answer_map = {a["question_id"]: a["option_id"] for a in answers}

    # Aggregate scores per section + capture gaps for "top 3 improvements"
    for q in QUIZ_QUESTIONS:
        sec = q["section"]
        max_score = max(o["score"] for o in q["options"])
        by_section[sec]["max"] += max_score
        chosen = answer_map.get(q["id"])
        chosen_score = 0
        if chosen:
            opt = next((o for o in q["options"] if o["id"] == chosen), None)
            if opt:
                chosen_score = opt["score"]
        by_section[sec]["score"] += chosen_score
        by_section[sec]["q_gaps"].append({
            "qid": q["id"],
            "question": q["question"],
            "section": sec,
            "section_label": next(s["label"] for s in SECTIONS if s["id"] == sec),
            "gap": max_score - chosen_score,
            "chosen": chosen_score,
            "max": max_score,
        })

    # Per-section percentage
    categories = []
    for s in SECTIONS:
        c = by_section[s["id"]]
        pct = round((c["score"] / c["max"]) * 100) if c["max"] else 0
        pct = max(0, min(100, pct))
        tier = "low" if pct < 40 else ("mid" if pct < 75 else "high")
        categories.append({
            "id": s["id"], "label": s["label"],
            "score": c["score"], "max": c["max"],
            "percent": pct, "tier": tier,
            "tip": CATEGORY_TIPS[s["id"]][tier],
        })

    # Equal-weighted overall (each section contributes 25%)
    overall_percent = round(sum(c["percent"] for c in categories) / len(categories)) if categories else 0
    overall_percent = max(0, min(100, overall_percent))

    # Verdict / badge
    if overall_percent < 40:
        verdict, verdict_message = "Financially Fragile", "Your financial fitness needs attention — but small, consistent steps create massive change. Start with the lowest-scoring section."
    elif overall_percent < 60:
        verdict, verdict_message = "Getting in Shape", "You've started moving in the right direction. Focus on your weakest two sections to level up fast."
    elif overall_percent < 80:
        verdict, verdict_message = "Financially Fit", "Solid foundations across the board. Optimise the last 20% to compound your wealth."
    else:
        verdict, verdict_message = "Peak Financial Fitness", "Exceptional discipline. You're in the top tier — focus on legacy planning and impact."

    # Archetype
    cat_pct = {c["id"]: c["percent"] for c in categories}
    archetype = derive_archetype(overall_percent, cat_pct)

    # Risk profile (from m5, i5, i6, m7 — risk-appetite signals)
    risk_profile = derive_risk_profile(answer_map)

    # Top 3 improvements — highest gaps across all sections
    all_gaps = [g for s in by_section.values() for g in s["q_gaps"]]
    all_gaps.sort(key=lambda g: (-g["gap"], g["qid"]))
    top3 = []
    seen = set()
    for g in all_gaps:
        if g["gap"] <= 0:
            continue
        if g["qid"] in seen:
            continue
        seen.add(g["qid"])
        top3.append({
            "qid": g["qid"],
            "question": g["question"],
            "section": g["section"],
            "section_label": g["section_label"],
            "current": g["chosen"],
            "max": g["max"],
            "action": PRESCRIPTIVE_ACTIONS.get(g["qid"], "Review this area with a financial advisor."),
        })
        if len(top3) >= 3:
            break

    seven_pillars = compute_seven_pillars(answer_map)
    specific_obs = derive_specific_observations(answer_map)

    return {
        "overall_percent": overall_percent,
        "verdict": verdict,
        "verdict_message": verdict_message,
        "categories": categories,
        "archetype": archetype,
        "risk_profile": risk_profile,
        "top_improvements": top3,
        "money_personality": derive_money_personality(answer_map, categories),
        "seven_pillars": seven_pillars,
        "roadmap": derive_roadmap(top3, categories),
        "specific_observations": specific_obs,
        "confidence": derive_confidence(answer_map),
        "scenario_impacts": derive_scenario_impacts(answer_map, top3, overall_percent),
        "financial_level": derive_financial_level(overall_percent),
        "next_best_action": derive_next_best_action(top3, overall_percent),
        "wealth_superpower": derive_wealth_superpower(seven_pillars),
        "wealth_blocker": derive_wealth_blocker(specific_obs),
        "contradictions": derive_contradictions(seven_pillars),
        "cost_of_status_quo": derive_cost_of_status_quo(
            derive_scenario_impacts(answer_map, top3, overall_percent),
            top3,
            None,  # age_bracket is applied at GET /results time (more accurate context)
        ),
        "methodology": {
            "label": "Built on proven financial principles",
            "summary": "Composite score across four pillars — Habits & Discipline, Savings & Preparedness, Investing & Wealth, Mindset & Wellbeing — drawn from behavioural finance, emergency-planning frameworks, and long-term wealth-resilience benchmarks. Each pillar contributes 25%.",
            "weights": [
                {"pillar": "Habits & Discipline", "weight": 25},
                {"pillar": "Savings & Preparedness", "weight": 25},
                {"pillar": "Investing & Wealth", "weight": 25},
                {"pillar": "Mindset & Wellbeing", "weight": 25},
            ],
        },
    }


# ---------------------------------------------------------------------------
# Viral hooks — Wealth Superpower, Hidden Wealth Blocker, Contradictions
# These power the most-shareable identity cards on Results + Wrapped Slide 4.
# All three derive from existing scoring data; no new inputs required.
# ---------------------------------------------------------------------------
SUPERPOWER_BY_PILLAR = {
    "cashflow":   {"label": "Cashflow Conductor",     "blurb": "You run your daily money like an operator — every rupee has a job, nothing slips through."},
    "savings":    {"label": "Compounding Engine",     "blurb": "Your savings rate is the kind that quietly buys decades of optionality."},
    "investing":  {"label": "Long-Term Compounder",   "blurb": "Time is on your side and you actually know how to use it. Most don't."},
    "debt":       {"label": "Debt Sniper",            "blurb": "Few carry this little structural burden. You've kept your future self free."},
    "protection": {"label": "Resilience Architect",   "blurb": "Insurance, nominees, paperwork — the boring parts done right. Your family is held."},
    "behaviour":  {"label": "Steady Hand",            "blurb": "You don't flinch in volatility. That alone outperforms most market analysis."},
    "planning":   {"label": "Future Cartographer",    "blurb": "Goals with numbers and dates. Few think this clearly about the decade ahead."},
}


def derive_wealth_superpower(seven_pillars: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Pick the strongest pillar (≥60) and return it as a 'superpower' badge.
    Returns None if no pillar is meaningfully strong — we don't fabricate strengths."""
    if not seven_pillars:
        return None
    top = max(seven_pillars, key=lambda p: p["percent"])
    if top["percent"] < 60:
        return None
    meta = SUPERPOWER_BY_PILLAR.get(top["id"])
    if not meta:
        return None
    return {
        "pillar_id": top["id"],
        "pillar_label": top["label"],
        "pillar_percent": top["percent"],
        "label": meta["label"],
        "blurb": meta["blurb"],
    }


def derive_wealth_blocker(specific_observations: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Re-frame the user's #1 gap-severity observation as a curiosity-driven hook.
    Falls back to None if there are no gaps (purely-strong profile).
    Defensively sorts gaps first regardless of input ordering.
    """
    gaps = [o for o in specific_observations if o.get("severity") == "gap"]
    if not gaps:
        return None
    # Caller's compute_results already sorts by severity, but assert explicitly
    # so this function stays correct if used standalone.
    gap = gaps[0]
    return {
        "qid": gap.get("qid"),
        "label": gap.get("label"),
        "headline": "What's secretly slowing your wealth",
        "observation": gap.get("observation"),
    }


# Behavioural contradictions — detect cross-pillar mismatches.
# Rules order by visibility / "weirdly accurate" quotient (most sticky first).
CONTRADICTION_RULES = [
    # (id, high_pillar, low_pillar, high_threshold, low_threshold, narrative)
    ("disciplined_daily_cautious_long",   "cashflow",   "investing",  70, 50,
     "You spend with discipline daily — but invest cautiously long-term. The first habit builds the runway; the second is where the wealth actually compounds."),
    ("bold_today_thin_tomorrow",          "investing",  "protection", 70, 50,
     "You build wealth boldly — but your safety net is thin. One uninsured shock can unwind years of compounding."),
    ("insured_loose",                     "protection", "cashflow",   70, 50,
     "You're insured for tomorrow — but loose with today's cashflow. Resilience built on a leaky foundation is fragile."),
    ("knows_but_hasnt_acted",             "behaviour",  "investing",  70, 50,
     "You think clearly about money — but haven't fully acted on it yet. Clarity without execution is the most expensive form of comfort."),
    ("acts_without_framework",            "investing",  "behaviour",  70, 50,
     "You're investing actively — but the framework underneath is thin. The next downturn tests framework, not enthusiasm."),
    ("save_but_dont_invest",              "savings",    "investing",  70, 50,
     "You save aggressively — but your money sits idle. Inflation is the silent tax on cash that feels safe."),
    ("plan_without_protect",              "planning",   "protection", 70, 50,
     "You plan the decade ahead — but the insurance layer isn't in place. A plan without protection is a story without a fire-exit."),
    ("debt_free_no_velocity",             "debt",       "savings",    70, 50,
     "You've stayed out of debt — but wealth velocity is low. Debt-free isn't the destination; building from it is."),
]


def derive_contradictions(seven_pillars: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return up to 2 most-relevant pillar contradictions.
    Sticky because they capture *both* a strength and a gap in one observation."""
    by_id = {p["id"]: p["percent"] for p in seven_pillars}
    hits: List[Dict[str, Any]] = []
    for rule_id, hi, lo, hi_t, lo_t, narrative in CONTRADICTION_RULES:
        hi_pct = by_id.get(hi)
        lo_pct = by_id.get(lo)
        if hi_pct is None or lo_pct is None:
            continue
        if hi_pct >= hi_t and lo_pct < lo_t:
            hits.append({
                "id": rule_id,
                "high_pillar": hi,
                "low_pillar": lo,
                "high_percent": hi_pct,
                "low_percent": lo_pct,
                "spread": hi_pct - lo_pct,
                "narrative": narrative,
            })
    hits.sort(key=lambda h: -h["spread"])
    return hits[:2]


# ---------------------------------------------------------------------------
# Cost-of-Status-Quo — projected wealth lost over 10-year horizon if user
# doesn't act on their top 3 gaps. Pure loss-aversion conversion lever.
# ---------------------------------------------------------------------------
def derive_cost_of_status_quo(scenario_impacts: List[Dict[str, Any]],
                              top_improvements: List[Dict[str, Any]],
                              age_bracket: Optional[str]) -> Optional[Dict[str, Any]]:
    """Computes a directional 'wealth foregone' figure assuming the user
    doesn't fix their top gaps over the next ten years. Tuned for
    Indian middle-class context — conservative SIP-based projection.
    Returns None when there are no genuine gaps to fix.
    """
    if not scenario_impacts:
        return None
    total_lift = sum(max(0, s.get("lift", 0)) for s in scenario_impacts)
    if total_lift <= 0:
        return None

    # Each gap "point of overall score" maps to an assumed monthly investing
    # rupee delta the user could redirect once the gap is fixed. The mapping
    # is intentionally conservative (₹500 / point / month) and labelled as
    # directional, not financial advice.
    monthly_delta_per_point = 500
    monthly_delta = total_lift * monthly_delta_per_point

    # Years horizon depends on user's age bracket — younger users see longer
    # compounding windows for higher emotional resonance. Uses explicit set
    # membership against the canonical AGE_BRACKETS values (en-dash separator).
    years = 10  # safe default
    if age_bracket:
        ab = age_bracket.strip()
        # Match both en-dash ("–") and ASCII hyphen ("-") variants seen in older leads.
        ab_norm = ab.replace("\u2013", "-")
        if ab_norm in {"Under 25", "25-30"}:
            years = 25
        elif ab_norm in {"31-35", "36-40", "30-44"}:
            years = 20
        elif ab_norm in {"41-45", "46-50", "51-55", "55+", "45+"}:
            years = 10

    # Future value of a series of monthly SIPs at 12% p.a. (post-tax-ish).
    rate_monthly = 0.12 / 12
    months = years * 12
    fv = monthly_delta * (((1 + rate_monthly) ** months - 1) / rate_monthly) * (1 + rate_monthly)
    fv_lakhs = round(fv / 100000)

    return {
        "total_lift_points": total_lift,
        "monthly_redirect_inr": monthly_delta,
        "years_horizon": years,
        "wealth_foregone_inr": int(round(fv)),
        "wealth_foregone_lakhs": fv_lakhs,
        "headline": f"₹{fv_lakhs} lakh of wealth — left on the table",
        "subheadline": f"Directional estimate: if you don't close your top {len(scenario_impacts)} gaps, what compounds quietly out of your future net worth over the next {years} years.",
        "assumptions": [
            f"Each fixed gap point ≈ ₹{monthly_delta_per_point}/month redirected to investing",
            "Conservative SIP return of 12% p.a. (post-tax-ish)",
            f"Horizon: {years} years based on your age bracket",
            "Directional — not financial advice. Real outcomes vary with discipline, market cycles, and life events.",
        ],
    }


# ---------------------------------------------------------------------------
# Archetype profile catalogue — public-facing content for SEO pages
# ---------------------------------------------------------------------------
ARCHETYPE_PROFILES = {
    "visionary": {
        "long_description": "Visionaries combine clarity of intent with the discipline to execute. They have automated systems for the boring parts (savings, insurance, taxes) and intentionality in the high-leverage parts (investing, goals, taxes). The risk they face is complacency — at the top, the only direction left is sideways.",
        "famous_traits": ["Multi-generational thinkers", "Comfort with delayed gratification", "Treat money as a tool, not a goal"],
        "common_habits": ["Auto-debited investments on payday", "Annual financial review with a written plan", "Insurance reviewed every 3 years", "Estate paperwork up to date"],
        "growth_edge": "Avoid stagnation: keep pushing your tax efficiency, asset diversification, and legacy planning. Mentor someone earlier in their journey.",
    },
    "steady_builder": {
        "long_description": "Steady Builders are the backbone of compounding wealth in India. Solid daily habits, a respectable safety net, and consistent saving — but the growth engine is under-tuned. Often they over-allocate to fixed deposits and PPF and under-invest in equities relative to their long horizon.",
        "famous_traits": ["Risk-averse but consistent", "Strong cashflow discipline", "Value long-term security"],
        "common_habits": ["Multiple recurring deposits", "Conservative MF allocation", "Adequate term insurance", "Low EMI exposure"],
        "growth_edge": "Shift 10–15% of stable savings into equity SIPs for the long-horizon goals. The cost of being too cautious shows up in 15+ years as inflation drag.",
    },
    "cautious_saver": {
        "long_description": "Cautious Savers protect what they earn but freeze when it comes to growing it. The savings account or FD becomes a comfort zone — and money sitting still in 7% accounts loses ground to 6% inflation. Often shaped by witnessing a parent's financial setback.",
        "famous_traits": ["Strong emergency reserves", "Discomfort with market volatility", "Prefer predictability"],
        "common_habits": ["Sizeable FD ladders", "Cash buffer well above 6 months", "Avoidance of MFs and equities", "Heavy reliance on traditional insurance"],
        "growth_edge": "Start one small equity SIP (₹2,000–₹5,000) for a 10+ year goal. Comfort grows with exposure, not study. The first SIP is the hardest.",
    },
    "bold_investor": {
        "long_description": "Bold Investors compound wealth aggressively — but operate without an airbag. Heavy equity exposure, often direct stocks or sector funds, with thin insurance and emergency reserves. One unplanned event (medical, layoff, family) can force selling at the worst moment.",
        "famous_traits": ["High risk tolerance", "Active market participation", "Often self-taught investors"],
        "common_habits": ["Direct stock picking", "Sector-bet mutual funds", "Underweight on term + health insurance", "Light emergency fund"],
        "growth_edge": "The next ₹50K you earn shouldn't go into the market. It should go into a 6-month emergency fund and a ₹50L health top-up. Boring, structural, non-negotiable.",
    },
    "aspirant": {
        "long_description": "Aspirants are mid-flight: aware, trying, and inconsistent. The intent is right but the systems are unbuilt — savings happen when leftover, insurance is half-renewed, goals are vague. The path forward is structural, not motivational.",
        "famous_traits": ["High motivation, low automation", "Lifestyle creep prone", "Goal-aware but goal-unclear"],
        "common_habits": ["Ad-hoc savings", "Multiple half-completed financial 'projects'", "Inconsistent SIPs", "Goals without numbers"],
        "growth_edge": "Pick ONE thing this quarter. Automate it. Don't touch it. Aspirants stay Aspirants by switching focus every month; they evolve by finishing one thing.",
    },
    "drifter": {
        "long_description": "Drifters let money happen to them. Income flows in, expenses flow out, and the gap is whatever's left — usually nothing. There's no shame in being here; most people start here. The first systematic decision (even a ₹500 SIP) flips the identity.",
        "famous_traits": ["Reactive money posture", "Anxiety around financial conversations", "Often unclear on actual net worth"],
        "common_habits": ["No emergency fund", "Credit-card revolving", "No clear monthly savings", "Insurance gaps"],
        "growth_edge": "Don't try to fix everything. Set up ONE auto-debit of any amount on payday. Identity follows action — not the other way round.",
    },
}


# ---------------------------------------------------------------------------
# Archetype Twin — finds the closest anonymised user profile by score vector
# ---------------------------------------------------------------------------
async def _find_archetype_twin(user_archetype_id: str, score_vector: List[int],
                               exclude_lead_id: str) -> Optional[Dict[str, Any]]:
    """Find the closest same-archetype user by Euclidean distance on the
    4-pillar score vector. Returns anonymised + safe-to-show profile."""
    cursor = db.leads.find(
        {"result.archetype.id": user_archetype_id, "id": {"$ne": exclude_lead_id}},
        {"_id": 0, "id": 1, "age_bracket": 1, "profession": 1,
         "result.overall_percent": 1, "result.categories": 1,
         "result.archetype.label": 1},
    ).limit(50)
    candidates: List[Dict[str, Any]] = []
    async for c in cursor:
        cats_raw = (c.get("result") or {}).get("categories") or []
        cat_map: Dict[str, int] = {}
        if isinstance(cats_raw, list):
            for x in cats_raw:
                if isinstance(x, dict) and "id" in x:
                    cat_map[x["id"]] = x.get("percent", 0)
        elif isinstance(cats_raw, dict):
            cat_map = cats_raw
        v = [
            cat_map.get("habits", 0), cat_map.get("preparedness", 0),
            cat_map.get("investing", 0), cat_map.get("mindset", 0),
        ]
        dist = sum((a - b) ** 2 for a, b in zip(score_vector, v)) ** 0.5
        candidates.append({"doc": c, "dist": dist, "v": v})
    if not candidates:
        return None
    candidates.sort(key=lambda x: x["dist"])
    best = candidates[0]
    bd = best["doc"]
    return {
        "age_bracket": bd.get("age_bracket"),
        "profession": bd.get("profession"),
        "score": (bd.get("result") or {}).get("overall_percent"),
        "archetype_label": ((bd.get("result") or {}).get("archetype") or {}).get("label"),
        "vector": best["v"],
        "similarity_score": max(0, round(100 - best["dist"])),
    }


# ---------------------------------------------------------------------------
# Financial Journey — Level system (calm/zen tone) + Next Best Action
# Foundation for retention loop: identity progression on every revisit.
# ---------------------------------------------------------------------------
# 6 levels mapped to score bands; deliberately neutral / aspirational —
# rewards consistency over net-worth (per user point #16).
FINANCIAL_LEVELS = [
    {"index": 1, "label": "Awareness",   "min": 0,   "max": 19,  "blurb": "You're seeing the picture for the first time. That's the hardest step."},
    {"index": 2, "label": "Foundation",  "min": 20,  "max": 39,  "blurb": "Putting the first systems in place — automation, awareness, the basics."},
    {"index": 3, "label": "Momentum",    "min": 40,  "max": 59,  "blurb": "Habits are forming. Savings flow, expenses are tracked, the engine is warming up."},
    {"index": 4, "label": "Discipline",  "min": 60,  "max": 74,  "blurb": "You move with intent. Decisions are deliberate, gaps are visible and closing."},
    {"index": 5, "label": "Mastery",     "min": 75,  "max": 89,  "blurb": "Most levers are pulled. The remaining work is optimisation and legacy."},
    {"index": 6, "label": "Sovereignty", "min": 90,  "max": 100, "blurb": "Time and money decisions are yours to make. Few reach here. Stay grounded."},
]


def derive_financial_level(score: int) -> Dict[str, Any]:
    """Map an overall score to one of 6 calm/zen named levels with progress to next."""
    score = max(0, min(100, int(score)))
    current = next((lv for lv in FINANCIAL_LEVELS if lv["min"] <= score <= lv["max"]), FINANCIAL_LEVELS[0])
    nxt = next((lv for lv in FINANCIAL_LEVELS if lv["index"] == current["index"] + 1), None)
    if nxt:
        band_size = nxt["min"] - current["min"]
        within = score - current["min"]
        progress = round((within / band_size) * 100) if band_size else 100
        next_threshold = nxt["min"]
        next_label = nxt["label"]
    else:
        progress = 100
        next_threshold = 100
        next_label = None
    return {
        "index": current["index"],
        "of": len(FINANCIAL_LEVELS),
        "label": current["label"],
        "blurb": current["blurb"],
        "score": score,
        "next_label": next_label,
        "next_threshold": next_threshold,
        "progress_to_next": progress,  # 0-100 progress within the current band
    }


def derive_next_best_action(top_improvements: List[Dict[str, Any]],
                            current_overall: int) -> Optional[Dict[str, Any]]:
    """Pick the single highest-leverage move from the user's gaps.
    Foundation for: AI Coach notifications, weekly nudges, dashboard CTA.
    """
    if not top_improvements:
        return None
    t = top_improvements[0]
    return {
        "qid": t["qid"],
        "section": t["section"],
        "area": t["section_label"],
        "headline": "Your single biggest move this month",
        "action": t["action"],
        "current": t["current"],
        "max": t["max"],
    }


AGE_BRACKET_MIDS = {
    "Under 25": 22, "25–30": 27, "31–35": 33, "36–40": 38,
    "41–45": 43, "46–50": 48, "51–55": 53, "55+": 58,
}


def derive_finance_age(chrono_age_bracket: Optional[str], overall_percent: int) -> Optional[Dict[str, Any]]:
    if not chrono_age_bracket or chrono_age_bracket not in AGE_BRACKET_MIDS:
        return None
    chrono = AGE_BRACKET_MIDS[chrono_age_bracket]
    delta = round((50 - overall_percent) * 0.4)
    finance_age = max(18, min(80, chrono + delta))
    diff = chrono - finance_age
    if diff > 4:
        verdict = f"Your finances behave like a {finance_age}-year-old — that's {diff} years younger than you. Strong."
    elif diff < -4:
        verdict = f"Your finances behave like a {finance_age}-year-old — that's {-diff} years older than you. Time to act."
    else:
        verdict = f"Your finances behave like a {finance_age}-year-old — roughly in line with your real age."
    return {
        "chronological": chrono,
        "finance_age": finance_age,
        "delta_years": diff,
        "verdict": verdict,
        "explainer": (
            "Finance Age is how 'old' your money habits behave. We start with your chronological age and adjust it based on your score: "
            "score 100 makes you ~20 years younger; score 0 makes you ~20 years older; score 50 is neutral. "
            "It's a quick way to feel whether your money is ahead of you, behind you, or in step."
        ),
    }


ARCHETYPES = {
    "visionary": {
        "id": "visionary", "label": "The Visionary",
        "tagline": "You see far and execute with intent.",
        "description": "You combine strong habits, smart preparedness, disciplined investing, and a clear mindset. You're playing the long game — and winning.",
    },
    "steady_builder": {
        "id": "steady_builder", "label": "The Steady Builder",
        "tagline": "Discipline is your superpower.",
        "description": "Strong day-to-day habits and a solid safety net. Your foundations are rock-solid — now turn up the dial on growth.",
    },
    "cautious_saver": {
        "id": "cautious_saver", "label": "The Cautious Saver",
        "tagline": "Protected — but money sitting still is money losing value.",
        "description": "You've built a safety net, but your money isn't growing. Bring investing into your routine to make idle savings compound.",
    },
    "bold_investor": {
        "id": "bold_investor", "label": "The Bold Investor",
        "tagline": "High conviction, light armour.",
        "description": "You invest aggressively but your safety net is thin. One emergency could derail your portfolio — fix the foundations first.",
    },
    "aspirant": {
        "id": "aspirant", "label": "The Aspirant",
        "tagline": "On the path, gathering momentum.",
        "description": "You're aware, you're trying, you're making moves. Pick one area to systematise this quarter and you'll see compounding kick in.",
    },
    "drifter": {
        "id": "drifter", "label": "The Drifter",
        "tagline": "Money is happening to you — not by you.",
        "description": "Without intent, money drifts away. The good news: you've taken the first step by measuring. Start with one tiny habit this week.",
    },
}


def derive_archetype(overall: int, cat: Dict[str, int]) -> Dict[str, Any]:
    h, p, i, m = cat.get("habits", 0), cat.get("preparedness", 0), cat.get("investing", 0), cat.get("mindset", 0)
    if overall < 40:
        return ARCHETYPES["drifter"]
    if h >= 75 and p >= 75 and i >= 75 and m >= 75:
        return ARCHETYPES["visionary"]
    if i >= 75 and m >= 70 and p < 75:
        return ARCHETYPES["bold_investor"]
    if h >= 75 and p >= 75 and i < 75:
        return ARCHETYPES["steady_builder"]
    if p >= 70 and i < 50:
        return ARCHETYPES["cautious_saver"]
    return ARCHETYPES["aspirant"]


def derive_risk_profile(answer_map: Dict[str, str]) -> Dict[str, Any]:
    # Risk signal from m5 (risk approach), i5 (portfolio diversification), i6 (review frequency), m7 (leverage comfort)
    signal_qs = ["m5", "i5", "i6", "m7"]
    total, mx = 0, 0
    for qid in signal_qs:
        q = next((q for q in QUIZ_QUESTIONS if q["id"] == qid), None)
        if not q:
            continue
        max_score = max(o["score"] for o in q["options"])
        mx += max_score
        chosen = answer_map.get(qid)
        if chosen:
            opt = next((o for o in q["options"] if o["id"] == chosen), None)
            if opt:
                total += opt["score"]
    pct = round((total / mx) * 100) if mx else 0
    if pct < 40:
        return {"id": "conservative", "label": "Conservative", "percent": pct,
                "description": "You prefer capital preservation over growth. Suitable allocation: ~30% equity, 60% debt, 10% gold."}
    if pct < 70:
        return {"id": "balanced", "label": "Balanced", "percent": pct,
                "description": "You can stomach short-term volatility for long-term growth. Suitable allocation: ~60% equity, 30% debt, 10% gold."}
    return {"id": "aggressive", "label": "Aggressive", "percent": pct,
            "description": "You're comfortable with volatility and have a long horizon. Suitable allocation: ~80% equity, 15% debt/alts, 5% gold."}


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
        <tr><td style="padding:8px 12px;">Age</td><td style="padding:8px 12px;text-align:right;">{lead.get('age_bracket','—')}</td></tr>
        <tr><td style="padding:8px 12px;">Profession</td><td style="padding:8px 12px;text-align:right;">{lead.get('profession','—')}</td></tr>
        <tr><td style="padding:8px 12px;">Family</td><td style="padding:8px 12px;text-align:right;">{lead.get('family_status','—')}</td></tr>
        <tr><td style="padding:8px 12px;">Webinar opt-in</td><td style="padding:8px 12px;text-align:right;">{lead.get('webinar_optin','—')}</td></tr>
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
    age_bracket: Optional[str] = None
    profession: Optional[str] = None
    family_status: Optional[str] = None
    challenges: List[str] = Field(default_factory=list)
    webinar_optin: Optional[str] = None
    referred_by: Optional[str] = Field(default=None, max_length=20)
    couple_id: Optional[str] = Field(default=None, max_length=40)
    consent_privacy: bool = False  # GDPR/DPDP consent
    consent_marketing: bool = False  # Optional marketing consent
    answers: List[AnswerItem]


class DeleteRequest(BaseModel):
    email: EmailStr


class EventIn(BaseModel):
    event_type: str = Field(..., min_length=1, max_length=64)
    result_id: Optional[str] = None
    session_id: Optional[str] = Field(None, max_length=64)
    payload: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Retention-loop primitives — schemas only (no endpoints / no UI yet).
# These collections exist so future features (#2 streaks, #3 monthly check-
# ins, #5 goals, #7 challenges, #18 next-best-action queue, #19 weekly pulse)
# slot in without a schema migration.
#
# `users` is the only collection that gets written today: lead submission
# upserts a User record so all repeat assessments by the same email belong
# to the same journey.
# ---------------------------------------------------------------------------
class UserDoc(BaseModel):
    id: str
    email: EmailStr
    first_name: Optional[str] = None
    created_at: str
    last_seen_at: str
    assessment_count: int = 0
    current_score: Optional[int] = None
    current_archetype: Optional[str] = None
    current_level: Optional[Dict[str, Any]] = None  # snapshot of latest financial_level
    first_archetype: Optional[str] = None
    age_bracket: Optional[str] = None


class GoalDoc(BaseModel):
    id: str
    user_id: str
    kind: str  # emergency_fund | retirement | debt_free | house | custom
    label: str
    target_amount: Optional[float] = None
    target_date: Optional[str] = None  # ISO yyyy-mm-dd
    current_amount: Optional[float] = None
    progress_percent: Optional[int] = None
    status: str = "active"  # active | paused | achieved | abandoned
    created_at: str
    updated_at: str


class StreakDoc(BaseModel):
    id: str
    user_id: str
    kind: str  # saving | no_debt_overspend | invest_monthly | check_in | etc.
    current: int = 0
    longest: int = 0
    last_increment_at: Optional[str] = None
    status: str = "active"  # active | broken
    created_at: str


class CheckInDoc(BaseModel):
    id: str
    user_id: str
    period: str  # e.g. "2026-02"
    kind: str = "monthly"  # monthly | weekly_pulse
    answers: Dict[str, Any] = Field(default_factory=dict)
    derived_score: Optional[int] = None
    mood_1_10: Optional[int] = None  # for weekly money pulse (#19)
    created_at: str


class ActionDoc(BaseModel):
    """Next-best-action queue (#18) — single source of truth for the
    on-app and outbound nudge surface."""
    id: str
    user_id: str
    kind: str  # next_best_action | challenge | reminder | risk_alert
    area: Optional[str] = None
    headline: str
    body: Optional[str] = None
    expected_lift: Optional[int] = None
    priority: int = 5  # 1 = highest
    status: str = "pending"  # pending | done | skipped | expired
    due_at: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class NotificationDoc(BaseModel):
    """Outbound message log (email / WhatsApp / push). Populated when the
    dispatcher fires; lets us throttle, debug and analyse open/click later."""
    id: str
    user_id: str
    channel: str  # email | whatsapp | inapp
    kind: str    # re_assessment_nudge | streak_break | level_up | risk_alert | wrapped
    payload: Dict[str, Any] = Field(default_factory=dict)
    scheduled_at: str
    sent_at: Optional[str] = None
    opened_at: Optional[str] = None
    status: str = "scheduled"  # scheduled | sent | failed | skipped


async def _upsert_user_from_lead(*, email: str, name: str, age_bracket: Optional[str],
                                 score: int, archetype: Optional[str],
                                 financial_level: Dict[str, Any]) -> Optional[str]:
    """Find-or-create the journey user record for this email. Returns user_id.

    Skips admin rows (role='admin') to avoid accidentally overwriting their
    password_hash / role with quiz-journey fields. In that case returns None
    and the lead simply won't be linked to a journey timeline.
    """
    email_norm = email.lower().strip()
    now = datetime.now(timezone.utc).isoformat()
    existing = await db.users.find_one({"email": email_norm}, {"_id": 0})
    if existing and existing.get("role") == "admin":
        # Don't merge journey fields into an admin account.
        logger.warning("Skipping journey-user upsert for admin email %s", email_norm)
        return None
    if existing:
        await db.users.update_one(
            {"email": email_norm},
            {"$set": {
                "last_seen_at": now,
                "current_score": score,
                "current_archetype": archetype,
                "current_level": financial_level,
                "age_bracket": age_bracket or existing.get("age_bracket"),
            }, "$inc": {"assessment_count": 1}},
        )
        return existing["id"]
    user_id = str(uuid.uuid4())
    await db.users.insert_one({
        "id": user_id,
        "email": email_norm,
        "first_name": (name or "").strip().split(" ")[0] or None,
        "created_at": now,
        "last_seen_at": now,
        "assessment_count": 1,
        "current_score": score,
        "current_archetype": archetype,
        "current_level": financial_level,
        "first_archetype": archetype,
        "age_bracket": age_bracket,
    })
    return user_id


def _isoparse(s: str) -> datetime:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return datetime.now(timezone.utc)


async def _derive_score_delta(user_id: str, current_score: int, current_lead_id: str,
                              min_days: int = 7) -> Optional[Dict[str, Any]]:
    """Compare current score against the user's most recent *prior* assessment
    that's at least `min_days` old (avoids 'I just retook it' noise).
    Returns None when this is effectively the first meaningful re-assessment.
    """
    cursor = db.leads.find(
        {"user_id": user_id, "id": {"$ne": current_lead_id}},
        {"_id": 0, "id": 1, "created_at": 1, "result.overall_percent": 1},
    ).sort("created_at", -1).limit(20)
    prior = None
    now = datetime.now(timezone.utc)
    async for p in cursor:
        when = _isoparse(p["created_at"])
        days = (now - when).days
        if days >= min_days:
            prior = {
                "prev_assessment_id": p["id"],
                "prev_score": p.get("result", {}).get("overall_percent", 0),
                "since_days": days,
                "since_iso": p["created_at"],
            }
            break
    if not prior:
        return None
    delta = current_score - prior["prev_score"]
    direction = "up" if delta > 0 else ("down" if delta < 0 else "flat")
    return {**prior, "delta": delta, "direction": direction, "current_score": current_score}


def _gen_referral_code() -> str:
    import secrets
    import string
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


async def _compute_percentile(score: int) -> Dict[str, int]:
    total = await db.leads.count_documents({})
    if total <= 1:
        return {"percentile": 99, "total_leads": total, "rank_top_pct": 1}
    lower = await db.leads.count_documents({"result.overall_percent": {"$lt": score}})
    # Percentile = % of users you scored above
    percentile = round((lower / total) * 100)
    rank_top_pct = max(1, 100 - percentile)
    return {"percentile": percentile, "total_leads": total, "rank_top_pct": rank_top_pct}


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
    import random as _r
    public = []
    for q in QUIZ_QUESTIONS:
        max_s = max(o["score"] for o in q["options"])
        opts_with_meta = []
        for o in q["options"]:
            rel = o["score"] / max_s if max_s else 0
            if o["score"] <= 0:
                reaction = "Honest — let's work on this together."
            elif rel >= 0.95:
                reaction = "Strong move. That puts you ahead of most."
            elif rel >= 0.7:
                reaction = "Solid — better than the median respondent."
            elif rel >= 0.4:
                reaction = "Most people pick this. There's room to grow."
            else:
                reaction = "Honest pick — and the most common starting point."
            opts_with_meta.append({"id": o["id"], "label": o["label"], "reaction": reaction})
        _r.shuffle(opts_with_meta)
        public.append({
            "id": q["id"],
            "section": q["section"],
            "question": q["question"],
            "explainer": QUESTION_EXPLAINERS.get(q["id"], ""),
            "options": opts_with_meta,
        })
    return {
        "questions": public,
        "sections": SECTIONS,
        "profile_options": PROFILE_OPTIONS,
    }


@api_router.post("/leads")
async def submit_lead(payload: LeadSubmission, request: Request):
    if not payload.consent_privacy:
        raise HTTPException(status_code=400, detail="Privacy consent is required to submit your results.")

    result = compute_results([a.model_dump() for a in payload.answers])

    # Finance age (uses provided age bracket)
    fin_age = derive_finance_age(payload.age_bracket, result["overall_percent"])
    if fin_age:
        result["finance_age"] = fin_age

    lead_id = str(uuid.uuid4())
    for _ in range(5):
        ref_code = _gen_referral_code()
        if not await db.leads.find_one({"referral_code": ref_code}):
            break
    referred_by = (payload.referred_by or "").strip().upper() or None
    couple_id = (payload.couple_id or "").strip() or None

    # Retention foundation — upsert user record so all assessments by the
    # same email link into a single journey.
    user_id = await _upsert_user_from_lead(
        email=payload.email,
        name=payload.name,
        age_bracket=payload.age_bracket,
        score=result["overall_percent"],
        archetype=(result.get("archetype") or {}).get("id"),
        financial_level=result.get("financial_level") or {},
    )

    doc = {
        "id": lead_id,
        "user_id": user_id,
        "name": payload.name.strip(),
        "email": payload.email.lower().strip(),
        "phone": (payload.phone or "").strip(),
        "age_bracket": payload.age_bracket,
        "profession": payload.profession,
        "family_status": payload.family_status,
        "challenges": payload.challenges,
        "webinar_optin": payload.webinar_optin,
        "referral_code": ref_code,
        "referred_by": referred_by,
        "couple_id": couple_id,
        "consent_privacy": payload.consent_privacy,
        "consent_marketing": payload.consent_marketing,
        "answers": [a.model_dump() for a in payload.answers],
        "result": result,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.leads.insert_one(doc)

    # If joining a couple, add this lead as partner B
    if couple_id:
        await db.couples.update_one(
            {"id": couple_id, "partner_b_id": None},
            {"$set": {"partner_b_id": lead_id, "partner_b_name": doc["name"], "completed_at": doc["created_at"]}},
        )

    asyncio.create_task(send_lead_notification(doc, result))

    # ---- Event log: quiz_submitted (+ referral_signup if applicable) ----
    ev.log_event(
        db, ev.QUIZ_SUBMITTED,
        result_id=lead_id, lead_id=lead_id, request=request,
        payload={
            "score": result.get("overall_percent"),
            "archetype": (result.get("archetype") or {}).get("id"),
            "age_bracket": payload.age_bracket,
            "profession": payload.profession,
            "family_status": payload.family_status,
            "challenges_count": len(payload.challenges or []),
            "answers_count": len(payload.answers or []),
            "couple_id": couple_id,
            "referred_by": referred_by,
            "consent_marketing": payload.consent_marketing,
        },
    )
    if referred_by:
        ev.log_event(
            db, ev.REFERRAL_SIGNUP,
            result_id=lead_id, lead_id=lead_id, request=request,
            payload={"referred_by": referred_by, "score": result.get("overall_percent")},
        )
    if couple_id:
        ev.log_event(
            db, ev.COUPLE_COMPLETED,
            result_id=lead_id, lead_id=lead_id, request=request,
            payload={"couple_id": couple_id, "score": result.get("overall_percent")},
        )

    return {
        "result_id": lead_id,
        "result": result,
        "name": doc["name"],
        "referral_code": ref_code,
        "couple_id": couple_id,
    }


# ----- Couple compatibility -----
@api_router.post("/couples/start/{result_id}")
async def start_couple(result_id: str, request: Request):
    lead = await db.leads.find_one({"id": result_id}, {"_id": 0, "name": 1, "id": 1})
    if not lead:
        raise HTTPException(status_code=404, detail="Result not found")
    # Reuse existing couple where this lead is partner A and partner B is not yet attached
    existing = await db.couples.find_one(
        {"partner_a_id": result_id, "partner_b_id": None}, {"_id": 0, "id": 1},
    )
    if existing:
        return {"couple_id": existing["id"]}
    couple_id = str(uuid.uuid4())
    await db.couples.insert_one({
        "id": couple_id,
        "partner_a_id": result_id,
        "partner_a_name": lead["name"],
        "partner_b_id": None,
        "partner_b_name": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
    })
    ev.log_event(
        db, ev.COUPLE_STARTED,
        result_id=result_id, lead_id=result_id, request=request,
        payload={"couple_id": couple_id},
    )
    return {"couple_id": couple_id}


def _compatibility_analysis(a_res: Dict[str, Any], b_res: Dict[str, Any]) -> Dict[str, Any]:
    a_cats = {c["id"]: c["percent"] for c in a_res["categories"]}
    b_cats = {c["id"]: c["percent"] for c in b_res["categories"]}
    diffs = []
    total_gap = 0
    for sec in SECTIONS:
        a_pct = a_cats.get(sec["id"], 0)
        b_pct = b_cats.get(sec["id"], 0)
        gap = abs(a_pct - b_pct)
        total_gap += gap
        diffs.append({
            "section": sec["id"], "label": sec["label"],
            "partner_a": a_pct, "partner_b": b_pct, "gap": gap,
            "note": _gap_note(sec["id"], a_pct, b_pct),
        })
    avg_gap = round(total_gap / len(SECTIONS)) if SECTIONS else 0
    compat_score = max(0, min(100, 100 - avg_gap))
    if compat_score >= 80:
        verdict = "Aligned"
        message = "You're financially in sync. Use the small gaps as conversation starters."
    elif compat_score >= 60:
        verdict = "Mostly aligned"
        message = "You agree on most of the journey. Tackle the bigger gaps together — they're usually the biggest opportunities."
    elif compat_score >= 40:
        verdict = "Working it out"
        message = "Notable differences in money habits. Schedule a monthly money date — talk about one section at a time."
    else:
        verdict = "Misaligned"
        message = "Significant gaps in how you each handle money. Don't paper over it — a financial counsellor can fast-track alignment."
    archetype_pair = f"{a_res['archetype']['label']} + {b_res['archetype']['label']}"
    return {
        "compatibility_score": compat_score,
        "verdict": verdict,
        "message": message,
        "archetype_pair": archetype_pair,
        "diffs": diffs,
    }


def _gap_note(sec_id: str, a: int, b: int) -> str:
    gap = abs(a - b)
    leader = "Partner A" if a > b else "Partner B" if b > a else None
    base = {
        "habits": "money discipline",
        "preparedness": "safety-net building",
        "investing": "wealth-building",
        "mindset": "money confidence",
    }[sec_id]
    if gap < 10:
        return f"You're aligned on {base}."
    if gap < 25:
        return f"{leader} is slightly ahead on {base}. Worth a conversation."
    return f"{leader} is significantly ahead on {base}. Schedule a joint money session."


@api_router.get("/couples/{couple_id}")
async def get_couple(couple_id: str):
    couple = await db.couples.find_one({"id": couple_id}, {"_id": 0})
    if not couple:
        raise HTTPException(status_code=404, detail="Couple session not found")
    a = await db.leads.find_one({"id": couple["partner_a_id"]}, {"_id": 0, "name": 1, "result": 1})
    if not a:
        raise HTTPException(status_code=404, detail="Partner A result missing")
    b = None
    compat = None
    if couple.get("partner_b_id"):
        b = await db.leads.find_one({"id": couple["partner_b_id"]}, {"_id": 0, "name": 1, "result": 1})
        if b:
            compat = _compatibility_analysis(a["result"], b["result"])
    return {
        "couple_id": couple_id,
        "partner_a": {"name": a["name"], "result": a["result"]} if a else None,
        "partner_b": {"name": b["name"], "result": b["result"]} if b else None,
        "compatibility": compat,
        "completed": bool(b),
    }


# ----- DPDP / GDPR data deletion -----
@api_router.post("/privacy/delete-request")
async def delete_request(payload: DeleteRequest):
    email = payload.email.lower().strip()
    res = await db.leads.delete_many({"email": email})
    return {"deleted": res.deleted_count, "ok": True}


# ----- Public stats (live social proof on Landing) -----
@api_router.get("/stats/public")
async def public_stats():
    """Lightweight live counters for the Landing social-proof strip.
    Cheap to compute, safe to expose, no PII."""
    total = await db.leads.count_documents({})
    if total == 0:
        return {"total_assessments": 0, "average_score": None, "this_week_count": 0}
    # Avg overall score
    pipeline = [{"$group": {"_id": None, "avg": {"$avg": "$result.overall_percent"}}}]
    avg = 0
    async for d in db.leads.aggregate(pipeline):
        avg = round(d.get("avg") or 0)
    # This-week count (ISO compare)
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    this_week = await db.leads.count_documents({"created_at": {"$gte": week_ago}})
    return {
        "total_assessments": total,
        "average_score": avg,
        "this_week_count": this_week,
    }


# ----- Public archetype profile pages (SEO-friendly content surface) -----
@api_router.get("/archetypes/{archetype_id}")
async def archetype_profile(archetype_id: str):
    archetype_id = (archetype_id or "").strip().lower()
    base = ARCHETYPES.get(archetype_id)
    if not base:
        raise HTTPException(status_code=404, detail="Archetype not found")
    profile = ARCHETYPE_PROFILES.get(archetype_id, {})
    # Population stats (anonymous aggregate over all leads of this archetype).
    total = await db.leads.count_documents({})
    count = await db.leads.count_documents({"result.archetype.id": archetype_id})
    population_pct = round((count / total) * 100) if total else 0
    pipeline = [
        {"$match": {"result.archetype.id": archetype_id}},
        {"$group": {"_id": None, "avg": {"$avg": "$result.overall_percent"}}},
    ]
    avg_score = 0
    async for d in db.leads.aggregate(pipeline):
        avg_score = round(d.get("avg") or 0)
    return {
        **base,
        **profile,
        "stats": {
            "count": count,
            "total_leads": total,
            "population_pct": population_pct,
            "avg_score": avg_score,
        },
    }


@api_router.get("/archetypes")
async def archetype_list():
    return {"archetypes": [
        {"id": a["id"], "label": a["label"], "tagline": a["tagline"]}
        for a in ARCHETYPES.values()
    ]}


# ----- Archetype Twin: find the closest anonymous user with same archetype -----
@api_router.get("/results/{result_id}/twin")
async def result_twin(result_id: str):
    doc = await db.leads.find_one({"id": result_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Result not found")
    r = doc.get("result") or {}
    arche = (r.get("archetype") or {}).get("id")
    cats_raw = r.get("categories") or []
    # categories is stored as a list of {id, percent, ...}; normalise to map
    cat_map: Dict[str, int] = {}
    if isinstance(cats_raw, list):
        for c in cats_raw:
            if isinstance(c, dict) and "id" in c:
                cat_map[c["id"]] = c.get("percent", 0)
    elif isinstance(cats_raw, dict):
        cat_map = cats_raw
    vec = [
        cat_map.get("habits", 0), cat_map.get("preparedness", 0),
        cat_map.get("investing", 0), cat_map.get("mindset", 0),
    ]
    if not arche:
        return {"twin": None}
    twin = await _find_archetype_twin(arche, vec, result_id)
    return {"twin": twin}


# ----- Event ingestion (whitelisted client-side events) -----
@api_router.post("/events")
async def ingest_event(payload: EventIn, request: Request):
    et = payload.event_type.strip()
    if et not in ev.CLIENT_EVENT_ALLOWLIST:
        # Silently accept to keep client logic simple; just don't store.
        return {"ok": True, "stored": False}
    ev.log_event(
        db, et,
        result_id=payload.result_id,
        session_id=payload.session_id,
        payload=payload.payload or {},
        request=request,
    )
    return {"ok": True, "stored": True}


@api_router.get("/results/{result_id}")
async def get_result(result_id: str, request: Request):
    doc = await db.leads.find_one(
        {"id": result_id},
        {"_id": 0, "answers": 0, "email": 0, "phone": 0,
         "profession": 0, "family_status": 0, "challenges": 0, "webinar_optin": 0},
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Result not found")

    # Backfill viral-hook fields for older leads whose stored result predates
    # the latest derivation pass. Pure functions over stored data — no side
    # effects, no DB writes.
    result_doc = doc["result"] or {}
    sp = result_doc.get("seven_pillars") or []
    so = result_doc.get("specific_observations") or []
    if "wealth_superpower" not in result_doc:
        result_doc["wealth_superpower"] = derive_wealth_superpower(sp) if sp else None
    if "wealth_blocker" not in result_doc:
        result_doc["wealth_blocker"] = derive_wealth_blocker(so) if so else None
    if "contradictions" not in result_doc:
        result_doc["contradictions"] = derive_contradictions(sp) if sp else []
    # Cost-of-Status-Quo: always recompute here so we can use the user's age
    # bracket (more accurate than the compute-time placeholder).
    si = result_doc.get("scenario_impacts") or []
    ti = result_doc.get("top_improvements") or []
    result_doc["cost_of_status_quo"] = derive_cost_of_status_quo(si, ti, doc.get("age_bracket"))
    doc["result"] = result_doc

    score = doc["result"]["overall_percent"]
    perc = await _compute_percentile(score)

    # Age-bracket benchmark (peers in same age bracket who scored lower)
    age_benchmark = None
    age_bracket = doc.get("age_bracket")
    if age_bracket:
        peer_total = await db.leads.count_documents({"age_bracket": age_bracket})
        if peer_total >= 3:
            peer_lower = await db.leads.count_documents({"age_bracket": age_bracket, "result.overall_percent": {"$lt": score}})
            peer_pct = round((peer_lower / peer_total) * 100) if peer_total else 0
            # Compute peer avg
            pipeline = [
                {"$match": {"age_bracket": age_bracket}},
                {"$group": {"_id": None, "avg": {"$avg": "$result.overall_percent"}}},
            ]
            peer_avg = 0
            async for d in db.leads.aggregate(pipeline):
                peer_avg = round(d.get("avg") or 0)
            age_benchmark = {
                "age_bracket": age_bracket,
                "peer_total": peer_total,
                "percentile_in_bracket": peer_pct,
                "peer_avg_score": peer_avg,
                "delta_vs_peers": score - peer_avg,
            }

    # Friend comparisons
    friends = []
    if doc.get("referral_code"):
        cursor = db.leads.find(
            {"referred_by": doc["referral_code"]},
            {"_id": 0, "name": 1, "result.overall_percent": 1, "result.archetype.label": 1, "created_at": 1},
        ).sort("created_at", -1).limit(20)
        async for f in cursor:
            friends.append({
                "name": _anonymize_name(f.get("name", "")),
                "score": f.get("result", {}).get("overall_percent", 0),
                "archetype": (f.get("result", {}).get("archetype") or {}).get("label") if isinstance(f.get("result", {}).get("archetype"), dict) else None,
                "created_at": f.get("created_at"),
            })

    # Per-pillar benchmarks within the user's age bracket.
    # ("Top 18% in Debt Resilience among 30-44 yr olds.")
    pillar_benchmarks: List[Dict[str, Any]] = []
    user_pillars = doc["result"].get("seven_pillars") or []
    if age_bracket and user_pillars:
        peer_total_for_pillars = await db.leads.count_documents({"age_bracket": age_bracket})
        if peer_total_for_pillars >= 3:
            for up in user_pillars:
                pid = up["id"]
                user_pct = up["percent"]
                # Count peers in bracket scoring strictly lower on this pillar.
                pipeline = [
                    {"$match": {"age_bracket": age_bracket}},
                    {"$project": {"p": {"$first": {"$filter": {
                        "input": "$result.seven_pillars", "as": "p",
                        "cond": {"$eq": ["$$p.id", pid]},
                    }}}}},
                    {"$match": {"p": {"$ne": None}}},
                    {"$group": {
                        "_id": None,
                        "avg": {"$avg": "$p.percent"},
                        "total": {"$sum": 1},
                        "lower": {"$sum": {"$cond": [{"$lt": ["$p.percent", user_pct]}, 1, 0]}},
                    }},
                ]
                peer_avg_pillar = 0
                peer_total_pillar = 0
                peer_lower_pillar = 0
                async for d in db.leads.aggregate(pipeline):
                    peer_avg_pillar = round(d.get("avg") or 0)
                    peer_total_pillar = d.get("total") or 0
                    peer_lower_pillar = d.get("lower") or 0
                if peer_total_pillar < 3:
                    continue
                percentile_in_bracket = round((peer_lower_pillar / peer_total_pillar) * 100)
                top_pct = max(1, 100 - percentile_in_bracket)
                pillar_benchmarks.append({
                    "id": pid,
                    "label": up["label"],
                    "user_percent": user_pct,
                    "peer_avg_percent": peer_avg_pillar,
                    "percentile_in_bracket": percentile_in_bracket,
                    "rank_top_pct": top_pct,
                    "peer_total": peer_total_pillar,
                    "age_bracket": age_bracket,
                })

    # Score delta — retention loop. Compares against the same user's prior
    # assessment that's at least 7 days old (avoids "I just retook it" noise).
    score_delta = None
    if doc.get("user_id"):
        score_delta = await _derive_score_delta(
            doc["user_id"],
            current_score=doc["result"]["overall_percent"],
            current_lead_id=doc["id"],
            min_days=7,
        )

    # Rarity — how uncommon is this user's archetype + age_bracket combo?
    # Builds identity-rarity virality. With <50 total leads we show a friendly
    # "Pioneer" badge instead of an unstable percentage.
    rarity = None
    archetype_obj = doc["result"].get("archetype") or {}
    archetype_id = archetype_obj.get("id")
    if archetype_id:
        total_leads = perc["total_leads"]
        if total_leads < 50:
            rarity = {
                "kind": "pioneer",
                "label": "Pioneer",
                "sublabel": "You're among the very first to take this assessment.",
                "total_sample": total_leads,
                "disclaimer": "Rarity ranking activates once 50+ profiles are in the dataset.",
            }
        else:
            same_archetype_count = await db.leads.count_documents({
                "result.archetype.id": archetype_id,
            })
            archetype_pct = max(1, round((same_archetype_count / total_leads) * 100)) if total_leads else 100
            combo_pct = archetype_pct
            disclaimer = None
            if age_bracket:
                same_combo_count = await db.leads.count_documents({
                    "result.archetype.id": archetype_id,
                    "age_bracket": age_bracket,
                })
                age_total = await db.leads.count_documents({"age_bracket": age_bracket})
                if age_total >= 20:
                    combo_pct = max(1, round((same_combo_count / age_total) * 100))
                else:
                    disclaimer = "Age-bracket rarity activates once 20+ profiles in your bracket are in the dataset."
            rarity = {
                "kind": "percent",
                "label": f"~{combo_pct}% share your profile",
                "sublabel": f"of users in your bracket are also {archetype_obj.get('label')}" if age_bracket and not disclaimer else f"of users are {archetype_obj.get('label')}",
                "archetype_pct": archetype_pct,
                "combo_pct": combo_pct,
                "total_sample": total_leads,
                "disclaimer": disclaimer,
            }

    # Referral tier — scaffold for future entitlements (free → bronze → silver → gold).
    # Today we just surface the tier label; future iterations can gate features off it.
    # Use an unbounded count (not the .limit(20)-capped `friends` array) so gold tier
    # detection stays accurate for power referrers.
    if doc.get("referral_code"):
        total_referrals = await db.leads.count_documents({"referred_by": doc["referral_code"]})
    else:
        total_referrals = 0
    if total_referrals >= 10:
        referral_tier = {"tier": "gold",   "label": "Gold Ambassador",  "friends_count": total_referrals, "next_threshold": None}
    elif total_referrals >= 5:
        referral_tier = {"tier": "silver", "label": "Silver Inviter",   "friends_count": total_referrals, "next_threshold": 10}
    elif total_referrals >= 2:
        referral_tier = {"tier": "bronze", "label": "Bronze Connector", "friends_count": total_referrals, "next_threshold": 5}
    else:
        referral_tier = {"tier": "free",   "label": "Quiz-taker",       "friends_count": total_referrals, "next_threshold": 2}

    response_data = {
        "result_id": doc["id"],
        "name": doc["name"],
        "age_bracket": age_bracket,
        "result": doc["result"],
        "created_at": doc["created_at"],
        "referral_code": doc.get("referral_code"),
        "percentile": perc["percentile"],
        "total_leads": perc["total_leads"],
        "rank_top_pct": perc["rank_top_pct"],
        "age_benchmark": age_benchmark,
        "pillar_benchmarks": pillar_benchmarks,
        "score_delta": score_delta,
        "rarity": rarity,
        "referral_tier": referral_tier,
        "friends": friends,
        "friends_count": len(friends),
    }

    ev.log_event(
        db, ev.RESULT_VIEWED,
        result_id=doc["id"], lead_id=doc["id"], request=request,
        payload={"score": doc["result"].get("overall_percent"),
                 "friends_count": len(friends)},
    )

    return response_data


def _anonymize_name(full_name: str) -> str:
    parts = (full_name or "").strip().split()
    if not parts:
        return "Anonymous"
    first = parts[0]
    last_initial = parts[-1][0] + "." if len(parts) > 1 else ""
    return f"{first} {last_initial}".strip()


@api_router.get("/leaderboard")
async def leaderboard(limit: int = 20):
    limit = max(1, min(50, limit))
    # Top scores
    cursor = db.leads.find({}, {"_id": 0, "name": 1, "result.overall_percent": 1, "result.archetype": 1, "created_at": 1}) \
        .sort("result.overall_percent", -1).limit(limit)
    top_scorers = []
    async for d in cursor:
        top_scorers.append({
            "name": _anonymize_name(d.get("name", "")),
            "score": d.get("result", {}).get("overall_percent", 0),
            "archetype": (d.get("result", {}).get("archetype") or {}).get("label"),
            "created_at": d.get("created_at"),
        })

    # Top inviters (referrers who have brought in the most leads)
    pipeline = [
        {"$match": {"referred_by": {"$ne": None}}},
        {"$group": {"_id": "$referred_by", "invites": {"$sum": 1}}},
        {"$sort": {"invites": -1}},
        {"$limit": limit},
    ]
    inviter_rows = []
    async for d in db.leads.aggregate(pipeline):
        inviter = await db.leads.find_one(
            {"referral_code": d["_id"]},
            {"_id": 0, "name": 1, "result.overall_percent": 1, "result.archetype.label": 1},
        )
        if inviter:
            archetype_obj = inviter.get("result", {}).get("archetype")
            inviter_rows.append({
                "name": _anonymize_name(inviter.get("name", "")),
                "invites": d["invites"],
                "score": inviter.get("result", {}).get("overall_percent", 0),
                "archetype": archetype_obj.get("label") if isinstance(archetype_obj, dict) else None,
            })

    total = await db.leads.count_documents({})
    return {"top_scorers": top_scorers, "top_inviters": inviter_rows, "total_leads": total}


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


@api_router.get("/admin/analytics")
async def analytics(_: Dict[str, Any] = Depends(get_current_admin)):
    # Leads over time (by day, last 60 days)
    cursor = db.leads.find({}, {"_id": 0, "created_at": 1, "result.overall_percent": 1, "result.archetype.label": 1, "age_bracket": 1, "profession": 1}).sort("created_at", -1).limit(2000)
    docs = await cursor.to_list(2000)

    leads_by_day = {}
    score_dist = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
    archetype_mix = {}
    age_mix = {}
    profession_mix = {}

    for d in docs:
        ts = d.get("created_at")
        if ts:
            day = ts[:10]
            leads_by_day[day] = leads_by_day.get(day, 0) + 1
        score = (d.get("result") or {}).get("overall_percent", 0)
        if score <= 20:
            score_dist["0-20"] += 1
        elif score <= 40:
            score_dist["21-40"] += 1
        elif score <= 60:
            score_dist["41-60"] += 1
        elif score <= 80:
            score_dist["61-80"] += 1
        else:
            score_dist["81-100"] += 1
        arche = ((d.get("result") or {}).get("archetype") or {}).get("label", "Unknown")
        archetype_mix[arche] = archetype_mix.get(arche, 0) + 1
        age = d.get("age_bracket") or "Not stated"
        age_mix[age] = age_mix.get(age, 0) + 1
        prof = d.get("profession") or "Not stated"
        profession_mix[prof] = profession_mix.get(prof, 0) + 1

    return {
        "leads_by_day": [{"day": k, "count": v} for k, v in sorted(leads_by_day.items())],
        "score_distribution": [{"bucket": k, "count": v} for k, v in score_dist.items()],
        "archetype_mix": [{"archetype": k, "count": v} for k, v in sorted(archetype_mix.items(), key=lambda x: -x[1])],
        "age_mix": [{"age": k, "count": v} for k, v in sorted(age_mix.items(), key=lambda x: -x[1])],
        "profession_mix": [{"profession": k, "count": v} for k, v in sorted(profession_mix.items(), key=lambda x: -x[1])],
        "total_leads": len(docs),
    }


@api_router.get("/admin/leads.csv")
async def export_leads_csv(request: Request, admin: Dict[str, Any] = Depends(get_current_admin)):
    import csv
    import io
    from fastapi.responses import StreamingResponse
    cursor = db.leads.find({}, {"_id": 0, "answers": 0}).sort("created_at", -1)
    rows = await cursor.to_list(5000)
    ev.log_event(
        db, ev.ADMIN_EXPORT,
        request=request,
        payload={"admin_email": admin.get("email"), "rows": len(rows)},
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "created_at", "name", "email", "phone", "age_bracket", "profession", "family_status",
        "overall_score", "verdict", "archetype", "risk_profile",
        "habits", "preparedness", "investing", "mindset",
        "challenges", "webinar_optin", "referral_code", "referred_by",
        "consent_privacy", "consent_marketing",
    ])
    for r in rows:
        result = r.get("result") or {}
        cats = {c["id"]: c["percent"] for c in (result.get("categories") or [])}
        writer.writerow([
            r.get("created_at", ""),
            r.get("name", ""),
            r.get("email", ""),
            r.get("phone", ""),
            r.get("age_bracket", ""),
            r.get("profession", ""),
            r.get("family_status", ""),
            result.get("overall_percent", ""),
            result.get("verdict", ""),
            (result.get("archetype") or {}).get("label", ""),
            (result.get("risk_profile") or {}).get("label", ""),
            cats.get("habits", ""),
            cats.get("preparedness", ""),
            cats.get("investing", ""),
            cats.get("mindset", ""),
            "; ".join(r.get("challenges") or []),
            r.get("webinar_optin", ""),
            r.get("referral_code", ""),
            r.get("referred_by", ""),
            "Yes" if r.get("consent_privacy") else "No",
            "Yes" if r.get("consent_marketing") else "No",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ffq-leads.csv"},
    )


app.include_router(api_router)

# ---- V3 router (Sprint 1: infrastructure-only, no behavioural logic) -------
# Mounted ABOVE the /api/v1 alias middleware so v3 paths pass through cleanly.
# The middleware below only rewrites /api/v1/* → /api/*, so /api/v3/* is safe.
from v3.routes import v3_router  # noqa: E402
app.include_router(v3_router)

# ---- /api/v1 alias --------------------------------------------------------
# Mirrors every /api/* route at /api/v1/* via a zero-overhead path rewrite.
# Lets us evolve a versioned public surface (SDK / B2B Score-API in future)
# without forking handlers today. Frontend is on /api/v1 from this commit.
@app.middleware("http")
async def _api_v1_alias(request: Request, call_next):
    path = request.scope.get("path", "")
    if path.startswith("/api/v1/") or path == "/api/v1":
        new_path = "/api" + path[len("/api/v1"):]
        request.scope["path"] = new_path
        request.scope["raw_path"] = new_path.encode()
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    # FFQ-DESIGN-V3 · RC-1 Stabilization · fail-fast env validation.
    # Runs BEFORE the config loader so misconfigured production pods refuse
    # to serve V3 traffic outright.
    try:
        from v3.env_validator import validate_or_die as _v3_env_validate
        _v3_env_validate()
    except Exception as e:  # noqa: BLE001
        logger.error("[ffq.v3] ENV_VALIDATION_FAILED — refusing to boot V3: %s", e)
        # Re-raise ONLY in production (APP_ENV=production or V3_STRICT_ENV=1)
        # so preview/dev pods can keep serving the legacy V1 surface.
        if (os.environ.get("APP_ENV") or "").lower() == "production" \
                or (os.environ.get("V3_STRICT_ENV") or "") == "1":
            raise

    # FFQ-DESIGN-V3 · optional Sentry backend init (env-gated).
    try:
        _dsn = (os.environ.get("SENTRY_DSN") or "").strip()
        if _dsn:
            import sentry_sdk  # type: ignore
            from sentry_sdk.integrations.fastapi import FastApiIntegration  # type: ignore
            sentry_sdk.init(
                dsn=_dsn,
                environment=(os.environ.get("APP_ENV") or "preview").lower(),
                release=(os.environ.get("SENTRY_RELEASE") or "ffq-v3-rc1"),
                traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE") or "0.0"),
                send_default_pii=False,   # never send request bodies / headers with PII
                integrations=[FastApiIntegration()],
            )
            logger.info("[ffq.v3] Sentry backend initialised env=%s",
                        os.environ.get("APP_ENV", "preview"))
    except Exception as e:  # noqa: BLE001
        logger.warning("[ffq.v3] Sentry backend init skipped: %s", e)

    # FFQ-DESIGN-V3 fail-closed config boot (DCP-042 + DCP-046).
    # Any failure here MUST propagate — the app refuses to serve assessments
    # if the manifest/config validation fails.
    try:
        from v3.config import loader as v3_loader
        v3_loader.load_or_die()
        logger.info("[ffq.v3] config boot OK")
    except Exception as e:  # noqa: BLE001 — we want broad capture + abort.
        logger.error("[ffq.v3] BOOT FAILED — V3 assessments will refuse to serve: %s", e)
        # We deliberately do NOT re-raise so the legacy /api/v1 surface stays
        # alive. V3 routes will return 503 via their own guards.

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
    await db.leads.create_index("referral_code", unique=False, sparse=True)
    await db.leads.create_index("referred_by", sparse=True)
    await db.leads.create_index("couple_id", sparse=True)
    await db.couples.create_index("id", unique=True)
    await db.couples.create_index("partner_a_id")
    # Retention scaffolding indexes (db.users.email already created above)
    await db.users.create_index("id", unique=True)
    await db.leads.create_index("user_id", sparse=True)
    await db.goals.create_index([("user_id", 1), ("status", 1)])
    await db.streaks.create_index([("user_id", 1), ("kind", 1)], unique=True)
    await db.check_ins.create_index([("user_id", 1), ("period", 1), ("kind", 1)], unique=True)
    await db.actions.create_index([("user_id", 1), ("status", 1), ("priority", 1)])
    await db.notifications.create_index([("user_id", 1), ("scheduled_at", 1)])
    await db.notifications.create_index([("status", 1), ("scheduled_at", 1)])
    await ev.ensure_indexes(db)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
