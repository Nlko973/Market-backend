from pydantic import BaseModel, EmailStr, Field


class CaptchaCreateResponse(BaseModel):
    captchaId: str
    question: str
    expiresInSeconds: int


class SendCodeRequest(BaseModel):
    email: str
    purpose: str = Field(pattern="^(register|resetPassword)$")
    captchaId: str
    captchaAnswer: str


class VerifyCodeRequest(BaseModel):
    email: EmailStr
    purpose: str = Field(pattern="^(register|resetPassword)$")
    code: str


class RegisterStoreRequest(BaseModel):
    storeName: str
    ownerEmail: EmailStr
    ownerFullName: str
    ownerUsername: str
    ownerPassword: str
    ownerVerificationCode: str


class LoginRequest(BaseModel):
    storeName: str | None = None
    username: str
    password: str


class CreateBranchRequest(BaseModel):
    storeId: int
    branchName: str
    branchAddress: str


class CreateEmployeeRequest(BaseModel):
    storeId: int
    branchId: int | None = None
    fullName: str
    username: str
    email: EmailStr
    password: str
    role: str


class TokenResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    role: str
    username: str
    userId: int
    storeId: int


class ApiMessage(BaseModel):
    message: str


class SmtpDebugResponse(BaseModel):
    smtpHost: str
    smtpPort: int
    smtpUsername: str
    smtpFrom: str
    smtpPasswordIsSet: bool


class ProductItem(BaseModel):
    id: int
    name: str
    category: str
    barcode: str
    quantity: int
    price: float


class ProductListResponse(BaseModel):
    items: list[ProductItem]


class CategoryItem(BaseModel):
    id: int
    name: str


class CategoryListResponse(BaseModel):
    items: list[CategoryItem]


class UpsertCategoryRequest(BaseModel):
    storeId: int
    originalName: str | None = None
    name: str


class DeleteCategoryRequest(BaseModel):
    storeId: int
    name: str


class UpsertProductRequest(BaseModel):
    storeId: int
    originalName: str | None = None
    name: str
    category: str
    barcode: str
    quantity: int
    price: float


class DeleteProductRequest(BaseModel):
    storeId: int
    name: str


class ReportTotalsResponse(BaseModel):
    totalItems: int
    totalPrice: float


class ReportPeriodItem(BaseModel):
    name: str
    quantitySold: int
    totalPrice: float


class ReportPeriodResponse(BaseModel):
    items: list[ReportPeriodItem]
    totalItems: int
    totalPrice: float


class EmployeeItem(BaseModel):
    fullName: str
    username: str
    email: str
    role: str


class EmployeeListResponse(BaseModel):
    items: list[EmployeeItem]


class CreateEmployeeLegacyRequest(BaseModel):
    storeId: int
    fullName: str
    username: str
    email: EmailStr
    password: str
    role: str
    verificationCode: str


class DeleteEmployeeRequest(BaseModel):
    storeId: int
    fullName: str


class UserProfileResponse(BaseModel):
    fullName: str
    storeName: str
    role: str


class SaleProductItem(BaseModel):
    productId: int
    name: str
    price: float
    quantity: int


class SaleProductListResponse(BaseModel):
    items: list[SaleProductItem]


class CheckoutItem(BaseModel):
    productId: int
    quantity: int


class CheckoutRequest(BaseModel):
    storeId: int
    items: list[CheckoutItem]


class CheckoutResponse(BaseModel):
    receiptId: int
    totalPrice: float


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    newPassword: str
