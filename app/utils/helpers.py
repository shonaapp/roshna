from flask import request, has_request_context
from ..models import db, ActivityLog


def log_activity(user_id, action, details=None):
    try:
        ip = request.remote_addr if has_request_context() else None
        log = ActivityLog(
            user_id=user_id,
            action=action,
            details=details or {},
            ip_address=ip
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


def get_commission_rate():
    from ..models import SystemSettings
    setting = SystemSettings.query.filter_by(key='commission_rate').first()
    return float(setting.value) / 100 if setting else 0.01