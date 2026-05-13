"""
Zenki-API v0.9.0
(c) 2026 Symphonix
"""

import re
import os

from supabase import create_client, Client
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask("zenki-api")
CORS(app)

supabase_url = os.environ.get("SUPABASE_URL", "")
supabase_key = os.environ.get("SUPABASE_KEY", "")
supabase: Client = create_client(supabase_url, supabase_key)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PWORD_PATTERN = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,16}$")

# messages
MSG_FULLNAME_EMPTY = "Full name must not be empty."
MSG_EMAIL_INVALID = "Fix email address format."
MSG_PASSWORD_INVALID = (
    "Password must be 8–16 characters; contains at least 1 "
    "uppercase, lowercase, digit, and symbol."
)
MSG_SIGNUP_FAILED = "Sign up failed."
MSG_ACCOUNT_CREATE_FAILED = "Account creation failed."
MSG_SIGNIN_INVALID = "Email/password is incorrect."
MSG_SIGNIN_FAILED = "Sign in failed."
MSG_NOT_FOUND = "Page not found."

@app.route("/")
def index():
    return set_cors({})

@app.route("/signup", methods=["POST", "OPTIONS"])
def signup():
    if request.method == "OPTIONS":
        return set_cors({})
    payload = request.get_json(silent=True) or {}
    full_name = payload.get("fullName", "").strip()
    email = payload.get("email", "").strip().lower()
    pword = payload.get("password", "")

    if not full_name:
        return set_cors({"success": 0, "message": MSG_FULLNAME_EMPTY})

    if not EMAIL_PATTERN.match(email):
        return set_cors({"success": 0, "message": MSG_EMAIL_INVALID})

    if not PWORD_PATTERN.match(pword):
        return set_cors({"success": 0, "message": MSG_PASSWORD_INVALID})

    try:
        auth_response = supabase.auth.sign_up(
            {
                "email": email,
                "password": pword,
                "options": {
                    "email_redirect_to": "https://zenki.vercel.app/login",
                },
            }
        )

        user_id = auth_response.user.id

    except Exception:
        return set_cors({"success": 0, "message": MSG_SIGNUP_FAILED})

    try:
        supabase.from_("user").insert(
            [
                {
                    "id": user_id,
                    "full_name": full_name,
                    "email": email,
                    "role": "applicant",
                }
            ]
        ).execute()
    except Exception:
        return set_cors({"success": 0, "message": MSG_ACCOUNT_CREATE_FAILED})

    return set_cors({"success": 1, "message": ""})

@app.route("/signin", methods=["POST", "OPTIONS"])
def signin():
    if request.method == "OPTIONS":
        return set_cors({})

    full_name = ""
    user_level = ""
    access_token = ""
    payload = request.get_json(silent=True) or {}
    email = payload.get("email", "").strip().lower()
    pword = payload.get("password", "")

    if not (EMAIL_PATTERN.match(email) and PWORD_PATTERN.match(pword)):
        return set_cors(
            {
                "success": 0,
                "accessToken": access_token,
                "userLevel": user_level,
                "fullName": full_name,
                "message": MSG_SIGNIN_INVALID,
            }
        )

    try:
        data = supabase.auth.sign_in_with_password({
                    "email": email, "password": pword
                })
        access_token = data.session.access_token
    except Exception:
        return set_cors(
            {
                "success": 0,
                "accessToken": access_token,
                "userLevel": user_level,
                "fullName": full_name,
                "message": MSG_SIGNIN_FAILED,
            }
        )

    try:
        response = (
            supabase.table("user")
            .select("full_name, role")
            .eq("email", email)
            .execute()
        )

        for data in response.data:
            full_name = data.get("full_name", "")
            user_level = data.get("role", "")
            break

    except Exception:
        return set_cors(
            {
                "success": 0,
                "accessToken": access_token,
                "userLevel": user_level,
                "fullName": full_name,
                "message": MSG_SIGNIN_FAILED,
            }
        )

    return set_cors(
        {
            "success": 1,
            "accessToken": access_token,
            "userLevel": user_level,
            "fullName": full_name,
            "message": "",
        }
    )

@app.errorhandler(404)
def page_not_found(e):
    return set_cors({"message": MSG_NOT_FOUND})

def set_cors(payload):
    response = jsonify(payload)
    response.headers.add("Access-Control-Allow-Origin", "*")
    response.headers.add("Access-Control-Allow-Headers", "Content-Type")
    response.headers.add("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    return response
