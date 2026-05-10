from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from models import Product, ProductUpdate, UserRegister, UserLogin
from database import read_json, write_json, PRODUCTS_FILE, USERS_FILE, LOGS_FILE
from auth import hash_password, verify_password, create_access_token, decode_token
from datetime import datetime
import uuid

app = FastAPI(title="E-Commerce API")
security = HTTPBearer()

# ── LOGGING MIDDLEWARE ─────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    logs = read_json(LOGS_FILE)
    logs.append({
        "timestamp": datetime.utcnow().isoformat(),
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "ip": request.client.host
    })
    write_json(LOGS_FILE, logs)
    return response

# ── AUTH HELPER ────────────────────────────────────────────
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    username = decode_token(token)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username

# ── AUTH ENDPOINTS ─────────────────────────────────────────
@app.post("/auth/register", status_code=201)
def register(user: UserRegister):
    users = read_json(USERS_FILE)
    if any(u["username"] == user.username for u in users):
        raise HTTPException(status_code=400, detail="Username already exists")
    users.append({"username": user.username, "password": hash_password(user.password)})
    write_json(USERS_FILE, users)
    return {"message": f"User '{user.username}' registered successfully"}

@app.post("/auth/login")
def login(user: UserLogin):
    users = read_json(USERS_FILE)
    db_user = next((u for u in users if u["username"] == user.username), None)
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}

# ── PRODUCT ENDPOINTS ──────────────────────────────────────
@app.get("/products")
def get_products():
    return read_json(PRODUCTS_FILE)

@app.get("/products/{product_id}")
def get_product(product_id: str):
    products = read_json(PRODUCTS_FILE)
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@app.post("/products", status_code=201)
def create_product(product: Product, username: str = Depends(get_current_user)):
    products = read_json(PRODUCTS_FILE)
    new_product = product.dict()
    new_product["id"] = str(uuid.uuid4())
    products.append(new_product)
    write_json(PRODUCTS_FILE, products)
    return new_product

@app.put("/products/{product_id}")
def update_product(product_id: str, update: ProductUpdate, username: str = Depends(get_current_user)):
    products = read_json(PRODUCTS_FILE)
    for i, p in enumerate(products):
        if p["id"] == product_id:
            updated = {**p, **{k: v for k, v in update.dict().items() if v is not None}}
            products[i] = updated
            write_json(PRODUCTS_FILE, products)
            return updated
    raise HTTPException(status_code=404, detail="Product not found")

@app.delete("/products/{product_id}")
def delete_product(product_id: str, username: str = Depends(get_current_user)):
    products = read_json(PRODUCTS_FILE)
    new_list = [p for p in products if p["id"] != product_id]
    if len(new_list) == len(products):
        raise HTTPException(status_code=404, detail="Product not found")
    write_json(PRODUCTS_FILE, new_list)
    return {"message": "Product deleted successfully"}

@app.get("/logs")
def get_logs(username: str = Depends(get_current_user)):
    return read_json(LOGS_FILE)