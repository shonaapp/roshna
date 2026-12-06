from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Listing, Category
from ..utils.cloudinary import upload_image

listings_bp = Blueprint('listings', __name__)


@listings_bp.route('/listings')
def index():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', type=int)
    listing_type = request.args.get('type')
    search = request.args.get('search')

    query = Listing.query.filter_by(status='active')

    if category_id:
        query = query.filter_by(category_id=category_id)
    if listing_type:
        query = query.filter_by(listing_type=listing_type)
    if search:
        query = query.filter(Listing.title_ar.ilike(f'%{search}%'))

    listings = query.order_by(Listing.created_at.desc()).paginate(page=page, per_page=20)
    categories = Category.query.filter_by(parent_id=None).all()

    return render_template('listings/index.html', listings=listings, categories=categories)


@listings_bp.route('/listing/new', methods=['GET', 'POST'])
@login_required
def create():
    if request.method == 'POST':
        images = []
        if 'images' in request.files:
            for file in request.files.getlist('images'):
                if file.filename:
                    url = upload_image(file)
                    images.append(url)

        listing = Listing(
            seller_id=current_user.id,
            category_id=request.form.get('category_id'),
            listing_type=request.form.get('listing_type'),
            title_ar=request.form.get('title_ar'),
            description_ar=request.form.get('description_ar'),
            price=float(request.form.get('price')),
            condition=request.form.get('condition'),
            district=request.form.get('district'),
            custom_location=request.form.get('custom_location'),
            delivery_available=request.form.get('delivery_available') == 'on',
            pickup_available=request.form.get('pickup_available') == 'on',
            hide_phone=request.form.get('hide_phone') == 'on',
            images=images
        )

        db.session.add(listing)
        db.session.commit()

        flash('تم نشر الإعلان بنجاح', 'success')
        return redirect(url_for('listings.view', id=listing.id))

    categories = Category.query.all()
    return render_template('listings/create.html', categories=categories)


@listings_bp.route('/listing/<int:id>')
def view(id):
    listing = Listing.query.get_or_404(id)
    listing.views_count += 1
    db.session.commit()
    return render_template('listings/view.html', listing=listing)


@listings_bp.route('/listing/<int:id>/mark-sold', methods=['POST'])
@login_required
def mark_sold(id):
    listing = Listing.query.get_or_404(id)

    if listing.seller_id != current_user.id:
        flash('غير مصرح', 'error')
        return redirect(url_for('listings.view', id=id))

    sold_price = float(request.form.get('sold_price'))
    listing.status = 'sold'
    listing.sold_price = sold_price
    listing.sold_at = db.func.now()

    db.session.commit()

    flash('تم تسجيل البيع. يرجى دفع العمولة', 'success')
    return redirect(url_for('transactions.create', listing_id=id))