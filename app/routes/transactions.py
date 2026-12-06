from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
import random
import string
from ..models import db, Transaction, Listing, SystemSettings
from ..utils.cloudinary import upload_image

transactions_bp = Blueprint('transactions', __name__)


def generate_reference_code():
    numbers = ''.join(random.choices(string.digits, k=4))
    return f'RSH-{numbers}'


@transactions_bp.route('/transaction/new/<int:listing_id>', methods=['GET', 'POST'])
@login_required
def create(listing_id):
    listing = Listing.query.get_or_404(listing_id)

    if listing.seller_id != current_user.id:
        flash('غير مصرح', 'error')
        return redirect(url_for('listings.view', id=listing_id))

    if request.method == 'POST':
        commission_amount = listing.sold_price * 0.01

        receipt_url = None
        if 'receipt' in request.files:
            receipt_url = upload_image(request.files['receipt'])

        transaction = Transaction(
            seller_id=current_user.id,
            listing_id=listing_id,
            reference_code=generate_reference_code(),
            sale_price=listing.sold_price,
            commission_amount=commission_amount,
            bank_account=request.form.get('bank_account', ''),
            iban=request.form.get('iban', ''),
            receipt_image_url=receipt_url
        )

        db.session.add(transaction)
        db.session.commit()

        flash('تم رفع الإيصال بنجاح. سيتم مراجعته من الإدارة', 'success')
        return redirect(url_for('transactions.my_transactions'))

    bank_account = SystemSettings.query.filter_by(key='bank_account').first()
    iban = SystemSettings.query.filter_by(key='iban').first()

    return render_template('transactions/create.html',
                           listing=listing,
                           bank_account=bank_account.value if bank_account else '',
                           iban=iban.value if iban else '')


@transactions_bp.route('/my-transactions')
@login_required
def my_transactions():
    transactions = Transaction.query.filter_by(seller_id=current_user.id)\
        .order_by(Transaction.created_at.desc()).all()
    return render_template('transactions/my_transactions.html', transactions=transactions)