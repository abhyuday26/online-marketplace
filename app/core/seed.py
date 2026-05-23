from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user import User
from app.models.category import Category
from app.models.product import Product
from app.core.security import get_password_hash

async def seed_data(db: AsyncSession):
    # 1. Check if categories already exist
    cat_check = await db.execute(select(Category).limit(1))
    if cat_check.scalars().first():
        # Already seeded
        return
        
    print("Seeding database with default categories, users, and products...")
    
    # 2. Create Categories
    electronics = Category(name="Electronics", slug="electronics", description="Futuristic gadgets and gears")
    kitchen = Category(name="Home & Kitchen", slug="home-kitchen", description="Elegant daily utilities")
    books = Category(name="Books & Office", slug="books-office", description="Premium notebooks and textbooks")
    
    db.add_all([electronics, kitchen, books])
    await db.flush() # Generate Category IDs
    
    # 3. Create Users
    seller = User(
        email="seller@example.com",
        hashed_password=get_password_hash("seller123"),
        full_name="Alex Seller",
        role="seller"
    )
    buyer = User(
        email="buyer@example.com",
        hashed_password=get_password_hash("buyer123"),
        full_name="Blake Buyer",
        role="buyer"
    )
    admin = User(
        email="admin@example.com",
        hashed_password=get_password_hash("admin123"),
        full_name="Aiden Admin",
        role="admin"
    )
    
    db.add_all([seller, buyer, admin])
    await db.flush() # Generate User IDs
    
    # 4. Create Products
    p1 = Product(
        title="Omni VR Headset",
        description="Immerse yourself in virtual reality with a glossy design, neon indicators, and ultra-high refresh rate. Extremely comfortable for long gaming sessions.",
        price=32999.00,
        stock=15,
        category_id=electronics.id,
        seller_id=seller.id,
        image_url="/static/images/vr_headset.png"
    )
    
    p2 = Product(
        title="Neon RGB Mechanical Keyboard",
        description="Tactile switches with individually backlit keys. Premium aluminum baseplate and gorgeous flowing RGB modes. Perfect for typing and high performance gaming.",
        price=9999.00,
        stock=25,
        category_id=electronics.id,
        seller_id=seller.id,
        image_url="/static/images/keyboard.png"
    )
    
    p3 = Product(
        title="Active ANC Wireless Headphones",
        description="Premium over-ear noise-cancelling wireless headphones with space gray finish. Rich bass, clear highs, and up to 40 hours of battery life.",
        price=19999.00,
        stock=20,
        category_id=electronics.id,
        seller_id=seller.id,
        image_url="/static/images/headphones.png"
    )
    
    p4 = Product(
        title="Titanium Smart Watch",
        description="Minimalist premium smartwatch with a sleek titanium black casing and glowing AMOLED screen. Built-in health tracking, GPS, and water resistance.",
        price=14999.00,
        stock=30,
        category_id=electronics.id,
        seller_id=seller.id,
        image_url="/static/images/smart_watch.png"
    )
    
    p5 = Product(
        title="Vintage Leather Journal",
        description="Handcrafted genuine leather journal with an antique brass clasp latch. 200 pages of thick, acid-free unlined cream paper. A timeless notebook for thoughts.",
        price=1899.00,
        stock=40,
        category_id=books.id,
        seller_id=seller.id,
        image_url="/static/images/leather_journal.png"
    )
    
    p6 = Product(
        title="Matte Black Ceramic Mug",
        description="Premium heavy-duty ceramic mug with a minimalist matte black finish. Heat-retentive design, perfect for coffee, tea, and espresso on your modern desk.",
        price=1249.00,
        stock=50,
        category_id=kitchen.id,
        seller_id=seller.id,
        image_url="/static/images/mug.png"
    )
    
    p7 = Product(
        title="Ergonomic Mesh Office Chair",
        description="A premium ergonomic office chair featuring dynamic lumbar mesh support and a polished silver steel frame structure. Highly adjustable.",
        price=24999.00,
        stock=12,
        category_id=books.id,
        seller_id=seller.id,
        image_url="/static/images/office_chair.png"
    )
    
    db.add_all([p1, p2, p3, p4, p5, p6, p7])
    await db.commit()
    print("Database seeding completed successfully!")
