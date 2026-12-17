from routes.category_routes import category_bp
from routes.order_routes import order_bp
from routes.product_routes import product_bp
from routes.session_routes import session_bp
from routes.user_routes import user_bp


def register_blueprints(app):
    app.register_blueprint(user_bp)
    app.register_blueprint(session_bp)
    app.register_blueprint(category_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(order_bp)