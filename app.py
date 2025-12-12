from flask import Flask, flash, render_template, request, redirect, url_for, session
from config import Config
from models import db, Products, ProductSizes, Login
import pymysql
import hashlib
import re
pymysql.install_as_MySQLdb()

app = Flask(__name__)
# Unique, secret key
app.secret_key = "clothing_key"
app.config.from_object(Config)
db.init_app(app)


def hashPassword(password):
    return hashlib.sha256(password.encode()).hexdigest()


def validateEmail(mail):
    emailPattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(emailPattern, mail):
        print("Invalid email format")
        return "Invalid email format"


def getCartTotal():
    cart = session.get("cart", [])
    total = 0
    for item in cart:
        product = Products.query.get(item["productId"])
        if product:
            total += product.productPrice * item["quantity"]
    return total


# Run this function before rendering any HTML page and make its returned values available in all templates
# Global variables for all HTML templates
@app.context_processor
def getCartCount():
    cart = session.get("cart", [])
    cartCount = sum(item["quantity"] for item in cart)
    cartTotal = getCartTotal()
    return dict(cartCount=cartCount, cartTotal=cartTotal)


@app.route("/")
def home():
    return render_template("sign-up.html")


@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        userMail = request.form["mail"]
        userPasswordHash = request.form["password"]
        confirmPassword = request.form["confirmPassword"]
        if userPasswordHash != confirmPassword:
            print("Passwords do not match!")
            error = "Passwords do not match!"
            return render_template("login.html", error=error)

        hashedPassword = hashPassword(userPasswordHash)
        newUserDetails = Login(userMail=userMail, userPasswordHash=hashedPassword, role="user")
        try:
            db.session.add(newUserDetails)
            db.session.commit()
            print("User added successfully!")
            return redirect("/login")
        except Exception as error:
            print("Error in adding user:", str(error))

    return render_template("sign-up.html")


@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        mail = request.form["mail"]
        password = request.form["password"]

        # Check if email exists
        userDetails = Login.query.filter_by(userMail=mail).first()

        if not userDetails:
            print("User not found!")
            error = "User not found!"
            return render_template("login.html", error=error)

        # Validate password using hashing
        if userDetails.userPasswordHash != hashPassword(password):
            print("HASHED:", hashPassword(password))
            error = "Incorrect password!"
            print("Incorrect password!")
            return render_template("login.html", error=error)

        # Save session
        session["username"] = userDetails.userMail
        session["role"] = userDetails.role

        # Redirect by role
        if userDetails.role == "admin":
            return redirect("/admin")
        else:
            return redirect("/display-products")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# DISPLAYS ADMIN DASHBOARD
@app.route("/admin")
def admin_dashboard():
    products = Products.query.all()
    return render_template("admin-dashboard.html", products=products)


# DISPLAYS PRODUCTS FOR USERS
@app.route("/display-products")
def display_products():
    products = Products.query.all()
    return render_template("display-products.html", products=products)


# ADD NEW PRODUCT
@app.route("/product/add-product", methods=["GET","POST"])
def add_product():
    if request.method == "POST":
        # Get entered field values
        name = request.form["name"]
        price = request.form["price"]
        imageUrl = request.form["imageUrl"]
        description = request.form["description"]
        selectedSizes = request.form.getlist("sizes")

        # Add product in Products table
        newProduct = Products(productName=name,
                              productPrice=price,
                              productDescription=description,
                              productImage=imageUrl)
        try:
            db.session.add(newProduct)
            # Commit all changes
            db.session.commit()

            # Add sizes in ProductSizes table
            for size in selectedSizes:
                newSize = ProductSizes(
                    productId=newProduct.productId,
                    productSize=size,
                )
                db.session.add(newSize)
                db.session.commit()
                print("Product added successfully!")
            return redirect("/admin")

        except Exception as error:
            print("Error in adding new product",str(error))

    return render_template("add-product.html")


# UPDATE PRODUCT
@app.route("/product/edit/<int:id>", methods=["GET", "POST"])
def edit_product(id):
    product = Products.query.get_or_404(id)

    try:
        if request.method == "POST":
            # Update product fields
            product.productName = request.form["name"]
            product.productPrice = request.form["price"]
            product.productImage = request.form["imageUrl"]
            product.productDescription = request.form["description"]

            # Get selected sizes
            selectedSizes = request.form.getlist("sizes")  # returns a list like ['S','M','L']

            # Remove sizes that were unselected
            for size in product.productSizes:
                if size.productSize not in selectedSizes:
                    db.session.delete(size)

            # Add sizes which aren't in database
            existingSizes = [size.productSize for size in product.productSizes]
            for size in selectedSizes:
                if size not in existingSizes:
                    newSize = ProductSizes(productId=product.productId, productSize=size)
                    db.session.add(newSize)

            db.session.commit()
            print("Product updated successfully!")
            # flash("Product updated successfully!", "success")
            return redirect(url_for("admin_dashboard"))

    except Exception as error:
        # Undo any partial changes
        db.session.rollback()
        print("Error updating product:", str(error))
        # flash("Error updating product!", "danger")

    return render_template("edit-product.html", product=product)


# DELETE PRODUCT
@app.route("/product/delete/<int:id>", methods=["GET","POST"])
def delete_product(id):
    try:
        # Delete all associated sizes
        ProductSizes.query.filter_by(productId=id).delete()

        # Delete the main product
        product = Products.query.get_or_404(id)

        db.session.delete(product)
        db.session.commit()
        print("Product deleted successfully!")
        # flash("Product deleted successfully!", "success")
    except Exception as error:
        # Undo any partial changes
        db.session.rollback()
        print("Error deleting product:", str(error))
        # flash("Error deleting product!", "danger")

    return redirect(url_for("admin_dashboard"))


# DISPLAY CART
@app.route("/cart")
def display_cart():
    if "username" not in session:
        return redirect("/login")

    cartItems = session.get("cart", [])
    cartProducts = []
    # Fetching product details from database which are in cart
    for cartItem in cartItems:
        product = Products.query.get(cartItem["productId"])
        if product:
            cartProducts.append({
                "product": product,
                "quantity": cartItem["quantity"]
            })
    return render_template("cart.html", cartItems=cartProducts)


# ADD TO CART
@app.route("/add_to_cart/<int:productId>", methods=["POST"])
def add_to_cart(productId):

    # Only logged-in users can add
    if "username" not in session:
        return redirect("/login")

    # Initialize cart if not exists
    if "cart" not in session:
        session["cart"] = []

    # Check if product already in cart
    newCart = session.get("cart")
    for item in newCart:
        if item["productId"] == productId:
            item["quantity"] += 1
            break
    else:
        newCart.append({"productId": productId, "quantity": 1})

    # Save updated cart
    session["cart"] = newCart
    print("Session",session["cart"])
    return redirect("/display-products")


# UPDATE QUANTITY IN CART
@app.route("/update_quantity/<int:productId>/<action>", methods=["POST"])
def update_quantity(productId, action):
    cart = session.get("cart", [])
    for item in cart:
        if item["productId"] == productId:
            if action == "increase":
                item["quantity"] += 1

            elif action == "decrease" and item["quantity"] > 1:
                item["quantity"] -= 1

            # If quantity becomes zero → remove product
            elif action == "decrease" and item["quantity"] == 1:
                cart.remove(item)
            break

    session["cart"] = cart
    return redirect("/cart")


if __name__ == "__main__":
    app.run(debug=True)
