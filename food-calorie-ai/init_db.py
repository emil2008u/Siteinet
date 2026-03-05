from main import SessionLocal, Category, engine, Base

print("Створюємо таблиці...")
Base.metadata.create_all(bind=engine)

# Отримуємо сесію бази даних
db = SessionLocal()

# Перевіряємо, чи є вже категорії
existing_categories = db.query(Category).count()
print(f"Знайдено категорій: {existing_categories}")

if existing_categories == 0:
    # Додаємо категорії
    categories = ["Електроніка", "Одяг", "Книги", "Продукти харчування", "Спорт", "Іграшки"]
    
    for cat_name in categories:
        category = Category(name=cat_name)
        db.add(category)
        print(f"Додано категорію: {cat_name}")
    
    db.commit()
    print("✅ Категорії успішно додано!")
else:
    print("ℹ️ Категорії вже існують")

db.close()