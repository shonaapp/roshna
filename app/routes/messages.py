from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from ..models import db, Message, Listing

messages_bp = Blueprint('messages', __name__)

QUICK_REPLIES = [
    "هل السلعة متوفرة؟",
    "ما هو أقل سعر؟",
    "هل يوجد توصيل داخل بيشة؟",
    "متى يمكنني الاستلام من الموقع؟",
    "هل السعر نهائي؟",
]


@messages_bp.route('/messages')
@login_required
def inbox():
    convos = db.session.query(
        Message.listing_id,
        db.func.max(Message.created_at).label('last')
    ).filter(
        db.or_(Message.sender_id == current_user.id,
               Message.receiver_id == current_user.id)
    ).group_by(Message.listing_id).order_by(db.desc('last')).all()
    return render_template('messages/inbox.html', convos=convos, quick_replies=QUICK_REPLIES)


@messages_bp.route('/messages/<int:listing_id>', methods=['GET', 'POST'])
@login_required
def conversation(listing_id):
    listing = Listing.query.get_or_404(listing_id)
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        if content:
            msg = Message(
                sender_id=current_user.id,
                receiver_id=listing.seller_id,
                listing_id=listing_id,
                content=content
            )
            db.session.add(msg)
            db.session.commit()
        return redirect(url_for('messages.conversation', listing_id=listing_id))

    msgs = Message.query.filter_by(listing_id=listing_id).order_by(Message.created_at.asc()).all()
    return render_template('messages/conversation.html',
                           listing=listing, msgs=msgs, quick_replies=QUICK_REPLIES)