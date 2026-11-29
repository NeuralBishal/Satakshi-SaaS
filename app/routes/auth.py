from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required
from app import db, oauth 
from app.models import User
from app.forms import LoginForm, SignupForm
import secrets

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('main.dashboard'))
        flash('Invalid username or password', 'danger')
    return render_template('auth/login.html', form=form)

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists', 'warning')
            return redirect(url_for('auth.signup'))
            
        new_user = User(username=form.username.data)
        new_user.set_password(form.password.data)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/signup.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/auth/google')
def google_login():
    redirect_uri = 'https://satakshi-saas.onrender.com/auth/google/authorize'
    return oauth.google.authorize_redirect(redirect_uri)
@auth_bp.route('/auth/google/authorize')
def google_authorize():
    token = oauth.google.authorize_access_token()
    user_info = token.get('userinfo')
    
    if user_info:
        email = user_info.get('email')
        # Extract name and picture from Google
        first_name = user_info.get('given_name', email.split('@')[0]) 
        avatar_url = user_info.get('picture')
        
        user = User.query.filter_by(username=email).first()
        
        if not user:
            user = User(username=email, first_name=first_name, avatar_url=avatar_url)
            user.set_password(secrets.token_hex(16)) 
            db.session.add(user)
            db.session.commit()
        else:
            # Update their profile info if it changed
            user.first_name = first_name
            user.avatar_url = avatar_url
            db.session.commit()
        
        login_user(user)
        return redirect(url_for('main.dashboard'))
    
    flash('Google login failed.', 'danger')
    return redirect(url_for('auth.login'))