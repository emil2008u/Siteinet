from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship

# ---------- НАЛАШТУВАННЯ БАЗИ ДАНИХ ----------
SQLALCHEMY_DATABASE_URL = "sqlite:///./shop.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ---------- МОДЕЛІ ДАНИХ ----------
class Category(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    products = relationship("Product", back_populates="category")

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    price = Column(Float)
    old_price = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    in_stock = Column(Boolean, default=True)
    quantity = Column(Integer, default=0)
    category_id = Column(Integer, ForeignKey("categories.id"))
    
    category = relationship("Category", back_populates="products")

# Створюємо таблиці в базі даних
Base.metadata.create_all(bind=engine)

# ---------- НАЛАШТУВАННЯ FASTAPI ----------
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---------- ФУНКЦІЯ ДЛЯ ОТРИМАННЯ СЕСІЇ БАЗИ ДАНИХ ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- МАРШРУТИ ----------
@app.get("/")
async def home(request: Request, db: Session = Depends(get_db)):
    products = db.query(Product).all()
    categories = db.query(Category).all()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "products": products,
        "categories": categories
    })

@app.get("/admin")
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    products = db.query(Product).all()
    return templates.TemplateResponse("admin/dashboard.html", {
        "request": request,
        "products": products
    })

@app.get("/admin/product/new")
async def new_product_form(request: Request, db: Session = Depends(get_db)):
    categories = db.query(Category).all()
    return templates.TemplateResponse("admin/product_form.html", {
        "request": request,
        "categories": categories
    })

@app.post("/admin/product/new")
async def create_product(
    request: Request,
    name: str = Form(...),
    price: float = Form(...),
    description: str = Form(""),
    quantity: int = Form(0),
    category_id: int = Form(...),
    db: Session = Depends(get_db)
):
    product = Product(
        name=name,
        price=price,
        description=description,
        quantity=quantity,
        category_id=category_id,
        in_stock=(quantity > 0)
    )
    
    db.add(product)
    db.commit()
    db.refresh(product)
    
    products = db.query(Product).all()
    return templates.TemplateResponse("admin/dashboard.html", {
        "request": request,
        "products": products,
        "success": f"Товар '{name}' успішно додано!"
    })

# ---------- КОШИК ----------
carts = {}

@app.get("/cart")
async def view_cart(request: Request):
    cart_id = request.cookies.get("cart_id", "guest")
    cart_items = carts.get(cart_id, [])
    
    db = SessionLocal()
    products_in_cart = []
    total_price = 0
    
    for item in cart_items:
        product = db.query(Product).filter(Product.id == item["product_id"]).first()
        if product:
            products_in_cart.append({
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "quantity": item["quantity"],
                "total": product.price * item["quantity"]
            })
            total_price += product.price * item["quantity"]
    
    db.close()
    
    return templates.TemplateResponse("cart.html", {
        "request": request,
        "cart_items": products_in_cart,
        "total_price": total_price
    })

@app.post("/cart/add/{product_id}")
async def add_to_cart(
    request: Request,
    product_id: int,
    quantity: int = Form(1)
):
    cart_id = request.cookies.get("cart_id", "guest")
    
    if cart_id not in carts:
        carts[cart_id] = []
    
    for item in carts[cart_id]:
        if item["product_id"] == product_id:
            item["quantity"] += quantity
            break
    else:
        carts[cart_id].append({
            "product_id": product_id,
            "quantity": quantity
        })
    
    return RedirectResponse(url="/cart", status_code=303)

@app.post("/cart/remove/{product_id}")
async def remove_from_cart(request: Request, product_id: int):
    cart_id = request.cookies.get("cart_id", "guest")
    
    if cart_id in carts:
        carts[cart_id] = [item for item in carts[cart_id] if item["product_id"] != product_id]
    
    return RedirectResponse(url="/cart", status_code=303)

@app.post("/cart/update/{product_id}")
async def update_cart(
    request: Request,
    product_id: int,
    quantity: int = Form(...)
):
    cart_id = request.cookies.get("cart_id", "guest")
    
    if cart_id in carts:
        for item in carts[cart_id]:
            if item["product_id"] == product_id:
                if quantity > 0:
                    item["quantity"] = quantity
                else:
                    carts[cart_id] = [i for i in carts[cart_id] if i["product_id"] != product_id]
                break
    
    return RedirectResponse(url="/cart", status_code=303)