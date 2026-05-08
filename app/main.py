from fastapi import FastAPI
from sqlalchemy import inspect, text

from app.api.router import router as authRouter
from app.db.session import Base, engine


app = FastAPI(title="Market Backend", version="1.0.0")
app.include_router(authRouter)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    migrateSqliteCategorySchema()


def migrateSqliteCategorySchema() -> None:
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    if "products" not in inspector.get_table_names():
        return

    productColumns = {column["name"] for column in inspector.get_columns("products")}
    with engine.begin() as connection:
        if "categoryId" not in productColumns:
            connection.execute(text("ALTER TABLE products ADD COLUMN categoryId INTEGER"))
            productColumns.add("categoryId")

        if "category" in productColumns:
            connection.execute(text(
                """
                INSERT OR IGNORE INTO categories (storeId, name)
                SELECT DISTINCT storeId, category
                FROM products
                WHERE category IS NOT NULL AND TRIM(category) <> ''
                """
            ))
            connection.execute(text(
                """
                UPDATE products
                SET categoryId = (
                    SELECT categories.id
                    FROM categories
                    WHERE categories.storeId = products.storeId
                      AND categories.name = products.category
                )
                WHERE categoryId IS NULL
                  AND category IS NOT NULL
                  AND TRIM(category) <> ''
                """
            ))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
