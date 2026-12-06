from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from ..models import db, User, ActivityLog

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        commission_acknowledged = request.form.get('commission_acknowledged') == 'on'
        terms_accepted = request.form.get('terms_accepted') == 'on'

        if not commission_acknowledged or not terms_accepted:
            flash('يجب الموافقة على الإقرار بالشروط وعمولة 1%', 'error')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(email=email).first():
            flash('البريد الإلكتروني مسجل مسبقًا', 'error')
            return redirect(url_for('auth.register'))

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            phone=phone,
            commission_acknowledged=commission_acknowledged,
            terms_accepted=terms_accepted,
            acknowledged_at=datetime.utcnow()
        )
        db.session.add(user)
        db.session.commit()

        flash('تم إنشاء الحساب بنجاح', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            if not user.is_active:
                flash('الحساب معطل', 'error')
                return redirect(url_for('auth.login'))

            login_user(user)
            return redirect(url_for('index'))

        flash('بيانات الدخول غير صحيحة', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@auth_bp.route('/terms')
def terms():
    return render_template('auth/terms.html')