from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Login(db.Model):
    __tablename__ = "login"
    loginId = db.Column(db.Integer, primary_key=True)
    userMail = db.Column(db.String(100), nullable=False,unique=True)
    userPasswordHash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="user")

class Products(db.Model):
    __tablename__ = "products"
    productId = db.Column(db.Integer, primary_key=True)
    productName = db.Column(db.String(100), nullable=False)
    productPrice = db.Column(db.Float, nullable=False)
    productDescription = db.Column(db.Text, nullable=False)
    productSizes = db.relationship("ProductSizes", backref="product", lazy=True, cascade="all, delete-orphan")
    productImage = db.Column(db.String(200), nullable=False)


class ProductSizes(db.Model):
    __tablename__ = "productsizes"
    productSizeId = db.Column(db.Integer, primary_key=True)
    productId = db.Column(db.Integer, db.ForeignKey("products.productId"), nullable=False)
    productSize = db.Column(db.String(10))
