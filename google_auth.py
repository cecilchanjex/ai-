import json
import os

import requests
from app import db
from flask import Blueprint, redirect, request, url_for, session
from flask_login import login_required, login_user, logout_user
from models import User
from oauthlib.oauth2 import WebApplicationClient

GOOGLE_CLIENT_ID = os.environ["GOOGLE_OAUTH_CLIENT_ID"]
GOOGLE_CLIENT_SECRET = os.environ["GOOGLE_OAUTH_CLIENT_SECRET"]
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

# Make sure to use this redirect URL. It has to match the one in the whitelist
DEV_REDIRECT_URL = f'https://{os.environ.get("REPLIT_DEV_DOMAIN", "localhost")}/google_login/callback'

# Display setup instructions to the user:
print(f"""To make Google authentication work:
1. Go to https://console.cloud.google.com/apis/credentials
2. Create a new OAuth 2.0 Client ID
3. Add {DEV_REDIRECT_URL} to Authorized redirect URIs

For detailed instructions, see:
https://docs.replit.com/additional-resources/google-auth-in-flask#set-up-your-oauth-app--client
""")

client = WebApplicationClient(GOOGLE_CLIENT_ID)

google_auth = Blueprint("google_auth", __name__)


@google_auth.route("/google_login")
def login():
    google_provider_cfg = requests.get(GOOGLE_DISCOVERY_URL).json()
    authorization_endpoint = google_provider_cfg["authorization_endpoint"]

    request_uri = client.prepare_request_uri(
        authorization_endpoint,
        # Replacing http:// with https:// is important as the external
        # protocol must be https to match the URI whitelisted
        redirect_uri=request.base_url.replace("http://", "https://") + "/callback",
        scope=["openid", "email", "profile"],
    )
    return redirect(request_uri)


@google_auth.route("/google_login/callback")
def callback():
    try:
        code = request.args.get("code")
        if not code:
            return "Authorization failed - no code received", 400
            
        google_provider_cfg = requests.get(GOOGLE_DISCOVERY_URL).json()
        token_endpoint = google_provider_cfg["token_endpoint"]

        token_url, headers, body = client.prepare_token_request(
            token_endpoint,
            authorization_response=request.url.replace("http://", "https://"),
            redirect_url=request.base_url.replace("http://", "https://"),
            code=code,
        )
        token_response = requests.post(
            token_url,
            headers=headers,
            data=body,
            auth=(GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET),
        )
        
        if token_response.status_code != 200:
            logging.error(f"Token exchange failed: {token_response.text}")
            return "Authentication failed - please try again", 400

        # Get user info directly from Google
        userinfo_endpoint = google_provider_cfg["userinfo_endpoint"]
        access_token = token_response.json().get('access_token')
        userinfo_response = requests.get(
            userinfo_endpoint,
            headers={'Authorization': f'Bearer {access_token}'}
        )

        userinfo = userinfo_response.json()
        if userinfo.get("email_verified"):
            users_email = userinfo["email"]
            users_name = userinfo["given_name"]
            users_picture = userinfo.get("picture")
        else:
            return "User email not available or not verified by Google.", 400

        user = User.query.filter_by(email=users_email).first()
        if not user:
            user = User(username=users_name, email=users_email)
            if users_picture:
                user.profile_picture = users_picture
            db.session.add(user)
            db.session.commit()

        session['google_access_token'] = access_token
        logging.info(f"User {user.email} logged in successfully")
        login_user(user)

        return redirect(url_for("index"))
        
    except Exception as e:
        logging.error(f"OAuth callback error: {e}")
        return "Authentication failed - please try again", 500


@google_auth.route("/logout")
@login_required
def logout():
    logout_user()
    session.pop('google_access_token', None)
    return redirect(url_for("index"))

@google_auth.route("/admin/grant_premium/<user_email>")
def grant_premium(user_email):
    """Simple admin route to grant premium access"""
    try:
        from models import User
        user = User.query.filter_by(email=user_email).first()
        if user:
            user.is_subscribed = True
            user.last_verified = db.func.now()
            db.session.commit()
            return f"Premium access granted to {user_email}"
        else:
            return f"User {user_email} not found", 404
    except Exception as e:
        return f"Error: {e}", 500