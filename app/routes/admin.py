from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime
import json
from ..models import db, User, Listing, Transaction, SystemSettings

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('غير مصرح', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/')
@admin_required
def dashboard():
    stats = {
        'total_users': User.query.count(),
        'active_listings': Listing.query.filter_by(status='active').count(),
        'sold_listings': Listing.query.filter_by(status='sold').count(),
        'total_sales': db.session.query(db.func.sum(Listing.sold_price))
            .filter(Listing.status == 'sold').scalar() or 0,
        'pending_commissions': Transaction.query.filter_by(status='pending').count(),
        'approved_commissions': Transaction.query.filter_by(status='approved').count(),
        'total_commission_amount': db.session.query(db.func.sum(Transaction.commission_amount))
            .filter(Transaction.status == 'approved').scalar() or 0
    }
    return render_template('admin/dashboard.html', stats=stats)


@admin_bp.route('/transactions')
@admin_required
def transactions():
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    return render_template('admin/transactions.html', transactions=transactions)


@admin_bp.route('/transaction/<int:id>/review', methods=['POST'])
@admin_required
def review_transaction(id):
    transaction = Transaction.query.get_or_404(id)
    action = request.form.get('action')
    notes = request.form.get('notes', '')

    if action == 'approve':
        transaction.status = 'approved'
        transaction.reviewed_at = datetime.utcnow()
        transaction.reviewed_by = current_user.id
        transaction.admin_notes = notes

        seller = User.query.get(transaction.seller_id)
        if not seller.is_verified_seller:
            seller.is_verified_seller = True
            seller.verified_at = datetime.utcnow()
    elif action == 'reject':
        transaction.status = 'rejected'
        transaction.reviewed_at = datetime.utcnow()
        transaction.reviewed_by = current_user.id
        transaction.admin_notes = notes

    db.session.commit()
    flash('تم تحديث حالة المعاملة', 'success')
    return redirect(url_for('admin.transactions'))


@admin_bp.route('/users')
@admin_required
def users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users)


@admin_bp.route('/user/<int:id>/toggle', methods=['POST'])
@admin_required
def toggle_user(id):
    user = User.query.get_or_404(id)
    user.is_active = not user.is_active
    db.session.commit()
    flash('تم تحديث حالة المستخدم', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/settings', methods=['GET', 'POST'])
@admin_required
def settings():
    if request.method == 'POST':
        settings_to_update = {
            'bank_account': request.form.get('bank_account'),
            'iban': request.form.get('iban'),
            'commission_rate': request.form.get('commission_rate', '1'),
        }

        for key, value in settings_to_update.items():
            if value is not None:
                setting = SystemSettings.query.filter_by(key=key).first()
                if setting:
                    setting.value = value
                else:
                    setting = SystemSettings(key=key, value=value)
                    db.session.add(setting)

        db.session.commit()
        flash('تم تحديث الإعدادات', 'success')
        return redirect(url_for('admin.settings'))

    settings = {s.key: s.value for s in SystemSettings.query.all()}
    return render_template('admin/settings.html', settings=settings)


@admin_bp.route('/export/backup')
@admin_required
def export_backup():
    data = {
        'users': [{'id': u.id, 'username': u.username, 'email': u.email} for u in User.query.all()],
        'listings': [{'id': l.id, 'title': l.title_ar, 'price': l.price} for l in Listing.query.all()],
        'transactions': [{'id': t.id, 'reference': t.reference_code, 'amount': t.commission_amount}
                         for t in Transaction.query.all()],
        'exported_at': datetime.utcnow().isoformat()
    }

    return Response(
        json.dumps(data, default=str, ensure_ascii=False, indent=2),
        mimetype='application/json',
        headers={'Content-Disposition': 'attachment;filename=roshna_backup.json'}
    )