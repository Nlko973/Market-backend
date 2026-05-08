from fastapi import APIRouter, Depends, Header, HTTPException
from datetime import datetime
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from jose import JWTError, jwt

from app.db.session import getDb
from app.models.entities import Branch, Category, Product, Receipt, Sale, Store, User
from app.schemas.dto import (
    ApiMessage,
    CaptchaCreateResponse,
    CategoryItem,
    CategoryListResponse,
    CreateBranchRequest,
    CreateEmployeeRequest,
    CreateEmployeeLegacyRequest,
    DeleteCategoryRequest,
    DeleteEmployeeRequest,
    LoginRequest,
    RegisterStoreRequest,
    ReportPeriodItem,
    ReportPeriodResponse,
    ReportTotalsResponse,
    ResetPasswordRequest,
    ProductItem,
    ProductListResponse,
    SaleProductItem,
    SaleProductListResponse,
    CheckoutRequest,
    CheckoutResponse,
    EmployeeItem,
    EmployeeListResponse,
    UserProfileResponse,
    UpsertCategoryRequest,
    UpsertProductRequest,
    DeleteProductRequest,
    SendCodeRequest,
    SmtpDebugResponse,
    TokenResponse,
    VerifyCodeRequest,
)
from app.core.config import settings
from app.services.captcha_service import createCaptcha, verifyCaptcha
from app.services.code_service import sendCode, verifyCode
from app.services.crypto_service import encryptText
from app.services.password_service import hashPassword, verifyPassword
from app.core.security import createAccessToken

router = APIRouter(prefix="/auth", tags=["auth"])


def getCurrentUser(
    authorization: str | None = Header(default=None),
    db: Session = Depends(getDb),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, settings.secretKey, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    userId = payload.get("sub")
    if userId is None:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = db.query(User).filter(User.id == int(userId), User.isActive == True).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def ensureStoreAccess(storeId: int, currentUser: User) -> None:
    if currentUser.storeId != storeId:
        raise HTTPException(status_code=403, detail="Forbidden for this store")


def isEmail(value: str) -> bool:
    return "@" in value and "." in value.rsplit("@", 1)[-1]


def getUniqueActiveUserByIdentifier(db: Session, identifier: str) -> User:
    value = identifier.strip()
    users = db.query(User).filter(
        User.isActive == True,
        or_(User.username == value, User.email == value),
    ).all()
    if len(users) == 0:
        raise HTTPException(status_code=404, detail="User with this login or email not found")
    if len(users) > 1:
        raise HTTPException(status_code=409, detail="Login or email is not unique across stores")
    return users[0]


@router.get("/smtp-debug", response_model=SmtpDebugResponse)
def smtpDebug():
    return SmtpDebugResponse(
        smtpHost=settings.smtpHost,
        smtpPort=settings.smtpPort,
        smtpUsername=settings.smtpUsername,
        smtpFrom=settings.smtpFrom,
        smtpPasswordIsSet=bool(settings.smtpPassword),
    )


@router.get("/captcha", response_model=CaptchaCreateResponse)
def getCaptcha(db: Session = Depends(getDb)):
    captchaId, question, ttl = createCaptcha(db)
    return CaptchaCreateResponse(captchaId=captchaId, question=question, expiresInSeconds=ttl)


@router.post("/send-code", response_model=ApiMessage)
def sendVerificationCode(payload: SendCodeRequest, db: Session = Depends(getDb)):
    if not verifyCaptcha(db, payload.captchaId, payload.captchaAnswer):
        raise HTTPException(status_code=400, detail="Invalid captcha")

    targetEmail = payload.email.strip()
    if payload.purpose == "resetPassword":
        targetEmail = getUniqueActiveUserByIdentifier(db, payload.email).email
    elif not isEmail(targetEmail):
        raise HTTPException(status_code=422, detail="Invalid email")

    sendCode(db, targetEmail, payload.purpose)
    return ApiMessage(message="Code sent")


@router.post("/verify-code", response_model=ApiMessage)
def verifyVerificationCode(payload: VerifyCodeRequest, db: Session = Depends(getDb)):
    if not verifyCode(db, str(payload.email), payload.purpose, payload.code):
        raise HTTPException(status_code=400, detail="Invalid or expired code")
    return ApiMessage(message="Code valid")


@router.post("/reset-password", response_model=ApiMessage)
def resetPassword(payload: ResetPasswordRequest, db: Session = Depends(getDb)):
    user = getUniqueActiveUserByIdentifier(db, payload.email)

    if not verifyCode(db, user.email, "resetPassword", payload.code):
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    user.passwordHash = hashPassword(payload.newPassword)
    db.commit()
    return ApiMessage(message="Password updated")


@router.post("/register-store", response_model=ApiMessage)
def registerStore(payload: RegisterStoreRequest, db: Session = Depends(getDb)):
    if not verifyCode(db, str(payload.ownerEmail), "register", payload.ownerVerificationCode):
        raise HTTPException(status_code=400, detail="Invalid owner verification code")

    existsStore = db.query(Store).filter(Store.name == payload.storeName).first()
    if existsStore is not None:
        raise HTTPException(status_code=409, detail="Store already exists")

    store = Store(name=payload.storeName, ownerEmail=str(payload.ownerEmail))
    db.add(store)
    db.commit()
    db.refresh(store)

    owner = User(
        storeId=store.id,
        branchId=None,
        fullNameEncrypted=encryptText(payload.ownerFullName),
        username=payload.ownerUsername,
        email=str(payload.ownerEmail),
        passwordHash=hashPassword(payload.ownerPassword),
        role="owner",
        isActive=True,
    )
    db.add(owner)
    db.commit()

    return ApiMessage(message="Store and owner created")


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(getDb)):
    identifier = payload.username.strip()
    store = None
    if payload.storeName:
        store = db.query(Store).filter(Store.name == payload.storeName).first()
        if store is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        user = db.query(User).filter(
            User.storeId == store.id,
            User.isActive == True,
            or_(User.username == identifier, User.email == identifier),
        ).first()
    else:
        users = db.query(User).filter(
            User.isActive == True,
            or_(User.username == identifier, User.email == identifier),
        ).all()
        if len(users) == 0:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if len(users) > 1:
            raise HTTPException(status_code=409, detail="Login or email is not unique across stores")
        user = users[0]
        store = db.query(Store).filter(Store.id == user.storeId).first()

    if user is None or not verifyPassword(user.passwordHash, payload.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = createAccessToken(str(user.id), user.storeId, user.role)
    return TokenResponse(accessToken=token, role=user.role, username=user.username, userId=user.id, storeId=store.id)


@router.post("/branch", response_model=ApiMessage)
def createBranch(payload: CreateBranchRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    store = db.query(Store).filter(Store.id == payload.storeId).first()
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")

    branch = Branch(storeId=payload.storeId, name=payload.branchName, addressEncrypted=encryptText(payload.branchAddress))
    db.add(branch)
    db.commit()

    return ApiMessage(message="Branch created")


@router.post("/employee", response_model=ApiMessage)
def createEmployee(payload: CreateEmployeeRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    store = db.query(Store).filter(Store.id == payload.storeId).first()
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found")

    user = User(
        storeId=payload.storeId,
        branchId=payload.branchId,
        fullNameEncrypted=encryptText(payload.fullName),
        username=payload.username,
        email=str(payload.email),
        passwordHash=hashPassword(payload.password),
        role=payload.role,
        isActive=True,
    )
    db.add(user)
    db.commit()

    return ApiMessage(message="Employee created")


@router.get("/users/me/{storeId}", response_model=UserProfileResponse)
def getMyProfile(storeId: int, username: str, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    user = db.query(User).filter(User.storeId == storeId, User.username == username).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    from app.services.crypto_service import decryptText
    store = db.query(Store).filter(Store.id == storeId).first()
    return UserProfileResponse(fullName=decryptText(user.fullNameEncrypted), storeName=store.name if store else "", role=user.role)


@router.get("/employees/{storeId}", response_model=EmployeeListResponse)
def getEmployees(storeId: int, role: str, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    users = db.query(User).filter(User.storeId == storeId, User.role == role).order_by(User.id.asc()).all()
    from app.services.crypto_service import decryptText
    items = [
        EmployeeItem(
            fullName=decryptText(user.fullNameEncrypted),
            username=user.username,
            email=user.email,
            role=user.role,
        )
        for user in users
    ]
    return EmployeeListResponse(items=items)


@router.get("/categories/{storeId}", response_model=CategoryListResponse)
def getCategories(storeId: int, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    categories = db.query(Category).filter(Category.storeId == storeId).order_by(Category.name.asc()).all()
    return CategoryListResponse(items=[CategoryItem(id=category.id, name=category.name) for category in categories])


@router.post("/categories/upsert", response_model=ApiMessage)
def upsertCategory(payload: UpsertCategoryRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    name = payload.name.strip()
    originalName = payload.originalName.strip() if payload.originalName else None
    if not name:
        raise HTTPException(status_code=400, detail="Category name is required")

    duplicate = db.query(Category).filter(Category.storeId == payload.storeId, Category.name == name).first()
    if duplicate and duplicate.name != originalName:
        raise HTTPException(status_code=409, detail="Category already exists")

    if originalName:
        category = db.query(Category).filter(Category.storeId == payload.storeId, Category.name == originalName).first()
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found")
        category.name = name
        db.commit()
        return ApiMessage(message="Category updated")

    if duplicate:
        raise HTTPException(status_code=409, detail="Category already exists")

    db.add(Category(storeId=payload.storeId, name=name))
    db.commit()
    return ApiMessage(message="Category created")


@router.post("/categories/delete", response_model=ApiMessage)
def deleteCategory(payload: DeleteCategoryRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    category = db.query(Category).filter(Category.storeId == payload.storeId, Category.name == payload.name).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    hasProducts = db.query(Product).filter(Product.storeId == payload.storeId, Product.categoryId == category.id).first()
    if hasProducts:
        raise HTTPException(status_code=409, detail="Category has products and cannot be deleted")

    db.delete(category)
    db.commit()
    return ApiMessage(message="Category deleted")


@router.post("/employees/create", response_model=ApiMessage)
def createEmployeeLegacy(payload: CreateEmployeeLegacyRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    from app.services.crypto_service import encryptText, decryptText

    existsUsername = db.query(User).filter(User.storeId == payload.storeId, User.username == payload.username).first()
    if existsUsername:
        raise HTTPException(status_code=409, detail="Username already exists")

    existsEmail = db.query(User).filter(User.storeId == payload.storeId, User.email == str(payload.email)).first()
    if existsEmail:
        raise HTTPException(status_code=409, detail="Email already exists")

    for user in db.query(User).filter(User.storeId == payload.storeId).all():
        if decryptText(user.fullNameEncrypted) == payload.fullName:
            raise HTTPException(status_code=409, detail="Full name already exists")

    if not verifyCode(db, str(payload.email), "register", payload.verificationCode):
        raise HTTPException(status_code=400, detail="Invalid employee verification code")

    user = User(
        storeId=payload.storeId,
        branchId=None,
        fullNameEncrypted=encryptText(payload.fullName),
        username=payload.username,
        email=str(payload.email),
        passwordHash=hashPassword(payload.password),
        role=payload.role,
        isActive=True,
    )
    db.add(user)
    db.commit()
    return ApiMessage(message="Employee created")


@router.post("/employees/delete", response_model=ApiMessage)
def deleteEmployee(payload: DeleteEmployeeRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    from app.services.crypto_service import decryptText
    users = db.query(User).filter(User.storeId == payload.storeId).all()
    target = None
    for user in users:
        if decryptText(user.fullNameEncrypted) == payload.fullName:
            target = user
            break
    if target is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.delete(target)
    db.commit()
    return ApiMessage(message="Employee deleted")


@router.get("/products/{storeId}", response_model=ProductListResponse)
def getProducts(storeId: int, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    rows = (
        db.query(Product, Category)
        .outerjoin(Category, Product.categoryId == Category.id)
        .filter(Product.storeId == storeId)
        .order_by(Product.name.asc())
        .all()
    )

    items = [
        ProductItem(
            id=product.id,
            name=product.name,
            category=category.name if category else "",
            barcode=product.barcode,
            quantity=product.quantity,
            price=float(product.price),
        )
        for product, category in rows
    ]
    return ProductListResponse(items=items)


@router.post("/products/upsert", response_model=ApiMessage)
def upsertProduct(payload: UpsertProductRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    category = db.query(Category).filter(Category.storeId == payload.storeId, Category.name == payload.category).first()
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    duplicateBarcode = (
        db.query(Product)
        .filter(
            Product.storeId == payload.storeId,
            Product.barcode == payload.barcode,
            Product.name != (payload.originalName or payload.name),
        )
        .first()
    )
    if duplicateBarcode:
        raise HTTPException(status_code=409, detail="Product with this barcode already exists")

    if payload.originalName:
        product = db.query(Product).filter(Product.storeId == payload.storeId, Product.name == payload.originalName).first()
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        product.name = payload.name
        product.categoryId = category.id
        product.barcode = payload.barcode
        product.quantity = payload.quantity
        product.price = payload.price
        db.commit()
        return ApiMessage(message="Product updated")

    exists = db.query(Product).filter(Product.storeId == payload.storeId, Product.name == payload.name).first()
    if exists:
        raise HTTPException(status_code=409, detail="Product already exists")

    product = Product(
        storeId=payload.storeId,
        categoryId=category.id,
        name=payload.name,
        barcode=payload.barcode,
        quantity=payload.quantity,
        price=payload.price,
    )
    db.add(product)
    db.commit()
    return ApiMessage(message="Product added")


@router.post("/products/delete", response_model=ApiMessage)
def deleteProduct(payload: DeleteProductRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    product = db.query(Product).filter(Product.storeId == payload.storeId, Product.name == payload.name).first()
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    hasSales = db.query(Sale).filter(Sale.storeId == payload.storeId, Sale.productId == product.id).first()
    if hasSales:
        raise HTTPException(status_code=409, detail="Product has sales and cannot be deleted")

    db.delete(product)
    db.commit()
    return ApiMessage(message="Product deleted")


@router.get("/reports/totals/{storeId}", response_model=ReportTotalsResponse)
def getReportTotals(storeId: int, startDate: str, endDate: str, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    start = datetime.fromisoformat(startDate)
    end = datetime.fromisoformat(endDate)
    totalSold, totalPrice = (
        db.query(func.coalesce(func.sum(Sale.quantitySold), 0), func.coalesce(func.sum(Sale.totalPrice), 0))
        .join(Receipt, Sale.receiptId == Receipt.id)
        .filter(Sale.storeId == storeId, Receipt.saleDate >= start, Receipt.saleDate <= end)
        .first()
    )
    return ReportTotalsResponse(totalItems=int(totalSold or 0), totalPrice=float(totalPrice or 0))


@router.get("/reports/by-product/{storeId}", response_model=ReportPeriodResponse)
def getReportByProduct(storeId: int, startDate: str, endDate: str, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    start = datetime.fromisoformat(startDate)
    end = datetime.fromisoformat(endDate)
    rows = (
        db.query(
            Product.name,
            func.coalesce(func.sum(Sale.quantitySold), 0),
            func.coalesce(func.sum(Sale.totalPrice), 0),
        )
        .join(Sale, Sale.productId == Product.id)
        .join(Receipt, Sale.receiptId == Receipt.id)
        .filter(Sale.storeId == storeId, Receipt.saleDate >= start, Receipt.saleDate <= end)
        .group_by(Product.name)
        .order_by(Product.name.asc())
        .all()
    )
    items = [ReportPeriodItem(name=name, quantitySold=int(quantity), totalPrice=float(total)) for name, quantity, total in rows]
    totalItems = sum(x.quantitySold for x in items)
    totalPrice = sum(x.totalPrice for x in items)
    return ReportPeriodResponse(items=items, totalItems=totalItems, totalPrice=totalPrice)


@router.get("/sales/products/{storeId}", response_model=SaleProductListResponse)
def getSalesProducts(storeId: int, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(storeId, currentUser)
    rows = db.query(Product).filter(Product.storeId == storeId, Product.quantity > 0).order_by(Product.name.asc()).all()
    items = [
        SaleProductItem(
            productId=row.id,
            name=row.name,
            price=float(row.price),
            quantity=row.quantity,
        )
        for row in rows
    ]
    return SaleProductListResponse(items=items)


@router.post("/sales/checkout", response_model=CheckoutResponse)
def checkout(payload: CheckoutRequest, db: Session = Depends(getDb), currentUser: User = Depends(getCurrentUser)):
    ensureStoreAccess(payload.storeId, currentUser)
    if not payload.items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    totalPrice = 0.0
    products = {}
    for item in payload.items:
        product = db.query(Product).filter(Product.storeId == payload.storeId, Product.id == item.productId).first()
        if product is None:
            raise HTTPException(status_code=404, detail=f"Product not found: {item.productId}")
        if item.quantity <= 0 or item.quantity > product.quantity:
            raise HTTPException(status_code=409, detail=f"Insufficient stock for {product.name}")
        products[item.productId] = product
        totalPrice += float(product.price) * item.quantity

    receipt = Receipt(storeId=payload.storeId, saleDate=datetime.now(), totalPrice=totalPrice)
    db.add(receipt)
    db.commit()
    db.refresh(receipt)

    for item in payload.items:
        product = products[item.productId]
        lineTotal = float(product.price) * item.quantity
        sale = Sale(
            storeId=payload.storeId,
            receiptId=receipt.id,
            productId=product.id,
            quantitySold=item.quantity,
            totalPrice=lineTotal,
        )
        db.add(sale)
        product.quantity -= item.quantity

    db.commit()
    return CheckoutResponse(receiptId=receipt.id, totalPrice=totalPrice)
