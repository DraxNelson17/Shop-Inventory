import logging
import time
import uuid
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, text, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .config import Settings
from .db import Base, Order, Product

log = logging.getLogger("shop")


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price_cents: int = Field(gt=0)
    stock: int = Field(ge=0)
    reorder_level: int = Field(default=5, ge=0)


class OrderIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


def as_dict(row) -> dict:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
    log.setLevel(settings.log_level)

    engine = create_engine(settings.database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    app = FastAPI(title="Shop Inventory")
    app.state.engine = engine

    def get_session():
        with Session(engine) as session:
            yield session

    SessionDep = Annotated[Session, Depends(get_session)]

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id = uuid.uuid4().hex[:8]
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            log.exception("request_failed id=%s path=%s", request_id, request.url.path)
            raise
        ms = (time.perf_counter() - start) * 1000
        log.info("request id=%s method=%s path=%s status=%s ms=%.1f", request_id,
                 request.method, request.url.path, response.status_code, ms)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.get("/health/live")
    def live():
        return {"status": "ok", "version": settings.version}

    @app.get("/health/ready")
    def ready():
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError:
            log.exception("database_unreachable")
            raise HTTPException(503, "database unreachable")
        return {"status": "ready"}

    @app.post("/products", status_code=201)
    def add_product(data: ProductIn, session: SessionDep):
        product = Product(**data.model_dump())
        session.add(product)
        try:
            session.commit()
        except IntegrityError:
            raise HTTPException(409, "product already exists")
        return as_dict(product)

    @app.get("/products")
    def list_products(session: SessionDep, low_stock: bool = False):
        query = select(Product).order_by(Product.id)
        if low_stock:
            query = query.where(Product.stock <= Product.reorder_level)
        return [as_dict(p) for p in session.scalars(query)]

    @app.post("/orders", status_code=201)
    def place_order(data: OrderIn, session: SessionDep):
        product = session.get(Product, data.product_id)
        if product is None:
            raise HTTPException(404, "product not found")
        # One conditional UPDATE, so concurrent orders cannot oversell.
        result = session.execute(
            update(Product)
            .where(Product.id == data.product_id, Product.stock >= data.quantity)
            .values(stock=Product.stock - data.quantity)
        )
        if result.rowcount == 0:
            log.warning("insufficient_stock product_id=%s", data.product_id)
            raise HTTPException(409, "insufficient stock")
        order = Order(**data.model_dump(), total_cents=product.price_cents * data.quantity)
        session.add(order)
        session.commit()
        return as_dict(order)

    return app
