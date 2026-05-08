from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Store(Base):
    __tablename__ = "stores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    ownerEmail: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    createdAt: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Branch(Base):
    __tablename__ = "branches"
    __table_args__ = (UniqueConstraint("storeId", "name", name="uq_store_branch_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    addressEncrypted: Mapped[str] = mapped_column(String(800))
    createdAt: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("storeId", "username", name="uq_store_username"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    branchId: Mapped[int | None] = mapped_column(ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    fullNameEncrypted: Mapped[str] = mapped_column(String(800))
    username: Mapped[str] = mapped_column(String(100), index=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    passwordHash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(40))
    isActive: Mapped[bool] = mapped_column(Boolean, default=True)
    createdAt: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class CaptchaChallenge(Base):
    __tablename__ = "captchaChallenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    captchaId: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    answerHash: Mapped[str] = mapped_column(String(255))
    expiresAt: Mapped[DateTime] = mapped_column(DateTime, index=True)
    isUsed: Mapped[bool] = mapped_column(Boolean, default=False)


class VerificationCode(Base):
    __tablename__ = "verificationCodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    purpose: Mapped[str] = mapped_column(String(40), index=True)
    codeHash: Mapped[str] = mapped_column(String(255))
    expiresAt: Mapped[DateTime] = mapped_column(DateTime, index=True)
    isUsed: Mapped[bool] = mapped_column(Boolean, default=False)
    createdAt: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("storeId", "name", name="uq_store_category_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("storeId", "barcode", name="uq_store_product_barcode"),
        UniqueConstraint("storeId", "name", name="uq_store_product_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    categoryId: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    barcode: Mapped[str] = mapped_column(String(64))
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    price: Mapped[float] = mapped_column(Numeric(12, 2))


class Receipt(Base):
    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    saleDate: Mapped[DateTime] = mapped_column(DateTime, index=True, server_default=func.now())
    totalPrice: Mapped[float] = mapped_column(Numeric(12, 2), default=0)


class Sale(Base):
    __tablename__ = "sales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    storeId: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), index=True)
    receiptId: Mapped[int] = mapped_column(ForeignKey("receipts.id", ondelete="CASCADE"), index=True)
    productId: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True)
    quantitySold: Mapped[int] = mapped_column(Integer)
    totalPrice: Mapped[float] = mapped_column(Numeric(12, 2))
