from flask import Flask, render_template, session
from flask_migrate import Migrate
from flask_login import LoginManager
import os
from .models import db, User, Category
from werkzeug.security import generate_password_hash

login_manager = LoginManager()
migrate = Migrate()

_db_initialized = False


def seed_categories():
    """إدراج التصنيفات الـ 14 إذا كانت فارغة"""
    if Category.query.count() > 0:
        return
    cats = [
        ('الإلكترونيات والوسائط', 'Electronics & Media', 'electronics'),
        ('المنزل والحديقة', 'Home & Garden', 'home-garden'),
        ('المركبات', 'Vehicles', 'vehicles'),
        ('الملابس والأحذية والإكسسوارات', 'Clothing, Shoes & Accessories', 'clothing'),
        ('مستلزمات الأطفال والرضع', 'Baby & Kids', 'baby-kids'),
        ('الألعاب والهوايات', 'Toys, Games & Hobbies', 'toys-hobbies'),
        ('الرياضة والأنشطة الخارجية', 'Sports & Outdoors', 'sports'),
        ('المقتنيات والفنون', 'Collectibles & Art', 'collectibles'),
        ('مستلزمات الحيوانات الأليفة', 'Pet Supplies', 'pets'),
        ('الصحة والجمال', 'Health & Beauty', 'health-beauty'),
        ('مستلزمات الزفاف والمناسبات', 'Wedding', 'wedding'),
        ('معدات الأعمال والمكاتب', 'Business Equipment', 'business'),
        ('التذاكر', 'Tickets', 'tickets'),
        ('عام / أخرى', 'General', 'general'),
    ]
    for name_ar, name_en, slug in cats:
        db.session.add(Category(name_ar=name_ar, name_en=name_en, slug=slug))
    db.session.commit()
    print("✅ تم إنشاء التصنيفات الـ 14")


def ensure_admin():
    """إنشاء حساب المسؤول تلقائياً إذا لم يكن موجوداً"""
    admin = User.query.filter_by(is_admin=True).first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@roshna.sa',
            password_hash=generate_password_hash('Roshna@2026!'),
            phone='+966500000000',
            city='Bisha',
            is_admin=True,
            is_active=True,
            commission_acknowledged=True,
            terms_accepted=True
        )
        db.session.add(admin)
        db.session.commit()
        print("=" * 60)
        print("🔐 تم إنشاء حساب المسؤول تلقائياً:")
        print(f"   البريد الإلكتروني: admin@roshna.sa")
        print(f"   كلمة المرور: Roshna@2026!")
        print("=" * 60)
    else:
        print(f"✅ حساب المسؤول موجود: {admin.email}")


def ensure_db():
    """تهيئة قاعدة البيانات عند أول طلب"""
    global _db_initialized
    if _db_initialized:
        return
    try:
        db.create_all()
        seed_categories()
        ensure_admin()
        _db_initialized = True
        print("✅ تم تهيئة قاعدة البيانات بنجاح")
    except Exception as e:
        print(f"⚠️ تعذر تهيئة قاعدة البيانات: {e}")


def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes.auth import auth_bp
    from .routes.listings import listings_bp
    from .routes.messages import messages_bp
    from .routes.transactions import transactions_bp
    from .routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(messages_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')

    @app.before_request
    def init_db_once():
        ensure_db()

    @app.route('/')
    def index():
        from .models import Listing
        recent = Listing.query.filter_by(status='active').order_by(Listing.created_at.desc()).limit(12).all()
        return render_template('index.html', recent_listings=recent)

    @app.route('/health')
    def health():
        return {'status': 'healthy'}, 200

    @app.route('/manifest.json')
    def manifest():
        return app.send_static_file('manifest.json')

    @app.route('/service-worker.js')
    def service_worker():
        return app.send_static_file('js/service-worker.js')

    @app.context_processor
    def inject_globals():
        lang = session.get('language', 'ar')
        return {
            'current_lang': lang,
            'direction': 'rtl' if lang == 'ar' else 'ltr'
        }

    return app
