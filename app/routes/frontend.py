from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from .. import models, database

from ..database import get_db
from ..models import Product
from ..schemas import ProductCreate

router = APIRouter()

# Инициализация Jinja2
templates = Jinja2Templates(directory="app/templates")

# Главная страница (каталог товаров)
@router.get("/", response_class=HTMLResponse)
async def read_home(request: Request, db: Session = Depends(database.get_db)):
    db_products = db.query(models.Product).all()
    return templates.TemplateResponse("index.html", {"request": request, "products": db_products})

# Страница каталога товаров
@router.get("/catalog", response_class=HTMLResponse)
async def read_catalog(request: Request, db: Session = Depends(database.get_db)):
    db_products = db.query(models.Product).all()
    return templates.TemplateResponse("catalog.html", {"request": request, "products": db_products})

# Страница корзины
@router.get("/cart", response_class=HTMLResponse)
async def read_cart(request: Request):
    # Для простоты корзина будет представлена в виде сессионных данных
    cart = request.cookies.get("cart", "")
    return templates.TemplateResponse("cart.html", {"request": request, "cart": cart})

# Добавление товара в корзину
@router.post("/cart/add/{product_id}")
async def add_to_cart(product_id: int, request: Request):
    # Для простоты будем хранить корзину в cookies
    cart = request.cookies.get("cart", "")
    cart = cart.split(",") if cart else []
    
    if str(product_id) not in cart:
        cart.append(str(product_id))  # Добавляем товар в корзину
    
    # Обновляем cookies с новой корзиной
    response = JSONResponse(content={"message": "Product added to cart"})
    response.set_cookie(key="cart", value=",".join(cart))
    return response

@router.get("/add-product", response_class=HTMLResponse)
async def add_product_page(request: Request):
    return templates.TemplateResponse(
        "add_product.html",
        {"request": request}
    )

@router.get("/edit-product/{product_id}", response_class=HTMLResponse)
async def edit_product_page(request: Request, product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return RedirectResponse(url="/catalog?error=Товар не найден", status_code=303)
    
    return templates.TemplateResponse(
        "edit_product.html",
        {"request": request, "product": product}
    )

@router.post("/edit-product/{product_id}", response_class=HTMLResponse)
async def update_product_from_web(
    request: Request,
    product_id: int,
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    category: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Обновление товара из веб-формы
    """
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return RedirectResponse(url="/catalog?error=Товар не найден", status_code=303)
        
        # Проверяем уникальность названия (если изменилось)
        if name != product.name:
            existing_product = db.query(Product).filter(
                Product.name == name,
                Product.id != product_id
            ).first()
            if existing_product:
                return RedirectResponse(
                    url=f"/edit-product/{product_id}?error=Товар с таким названием уже существует",
                    status_code=303
                )
        
        # Обновляем данные
        product.name = name.strip()
        product.description = description.strip()
        product.price = round(price, 2)
        product.category = category.strip()
        
        db.commit()
        
        return RedirectResponse(
            url=f"/catalog?message=Товар '{name}' успешно обновлен",
            status_code=303
        )
        
    except Exception as e:
        return RedirectResponse(
            url=f"/edit-product/{product_id}?error=Ошибка при обновлении товара",
            status_code=303
        )

# Добавление продукта в каталог
@router.post("/add-product", response_class=HTMLResponse)
async def create_product_from_web(
    request: Request,
    name: str = Form(...),
    description: str = Form(...),
    price: float = Form(...),
    category_id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        # Создаем объект продукта с валидацией
        product_data = ProductCreate(
            name=name,
            description=description,
            price=price,
            category_id=category_id
        )
        
        # Проверяем, существует ли товар с таким названием
        existing_product = db.query(Product).filter(Product.name == name).first()
        if existing_product:
            return templates.TemplateResponse(
                "add_product.html",
                {
                    "request": request,
                    "error": "Товар с таким названием уже существует",
                    "form_data": {
                        "name": name,
                        "description": description,
                        "price": price,
                        "category_id": category_id
                    }
                }
            )
        
        # Создаем новый товар
        db_product = Product(
            name=product_data.name,
            description=product_data.description,
            price=round(product_data.price, 2),
            category_id=product_data.category_id
        )
        
        db.add(db_product)
        db.commit()
        db.refresh(db_product)
        
        
        # Перенаправляем на страницу каталога с сообщением об успехе
        return RedirectResponse(url="/catalog?message=Товар успешно добавлен", status_code=303)
        
    except Exception as e:
        return templates.TemplateResponse(
            "add_product.html",
            {
                "request": request,
                "error": f"Ошибка при добавлении товара: {str(e)}",
                "form_data": {
                    "name": name,
                    "description": description,
                    "price": price,
                    "category": category_id
                }
            }
        )
        
@router.post("/delete-product/{product_id}", response_class=HTMLResponse)
async def delete_product_post(product_id: int, db: Session = Depends(get_db)):
    """
    Обработчик POST запроса для удаления товара
    """
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return RedirectResponse(
                url="/catalog?error=Товар не найден", 
                status_code=303
            )
        
        product_name = product.name
        db.delete(product)
        db.commit()
        
        return RedirectResponse(
            url=f"/catalog?message=Товар '{product_name}' успешно удален", 
            status_code=303
        )
        
    except Exception as e:
        return RedirectResponse(
            url="/catalog?error=Ошибка при удалении товара", 
            status_code=303
        )