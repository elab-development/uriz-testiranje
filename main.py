from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict


# ==================== MODELI ====================
class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    full_name: str
    email: str


class Book(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    book_id: str
    title: str
    total_copies: int
    borrowed_copies: int = 0


class Loan(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    loan_id: str
    user_id: str
    book_id: str
    loan_date: date
    due_date: date
    returned: bool = False


# ==================== BAZA PODATAKA ====================
DAILY_FINE = 200

USERS_DB = [
    User(user_id="U-1", full_name="Pera Peric", email="pera@peric.com"),
    User(user_id="U-2", full_name="Jovana Jovanovic", email="jovana@jovanovic.com"),
    User(user_id="U-3", full_name="Milos Milosevic", email="milos@milosevic.com"),
    User(user_id="U-4", full_name="Nikola Nikolic", email="nikola@nikolic.com"),
    User(user_id="U-5", full_name="Ivana Ivanovic", email="ivana@ivanovic.com"),
]

BOOKS_DB = [
    Book(book_id="B-1", title="Na Drini cuprija", total_copies=4),
    Book(book_id="B-2", title="Gorski vijenac", total_copies=5, borrowed_copies=5),
    Book(book_id="B-3", title="Hajduci", total_copies=2, borrowed_copies=1),
    Book(book_id="B-4", title="Orlovi rano lete", total_copies=1, borrowed_copies=1),
    Book(book_id="B-5", title="Zov divljine", total_copies=5),
    Book(book_id="B-6", title="Koreni", total_copies=5, borrowed_copies=3),
    Book(book_id="B-7", title="Seobe", total_copies=1, borrowed_copies=1),
    Book(book_id="B-8", title="Dervis i smrt", total_copies=3),
]

LOANS_DB = [
    Loan(loan_id="L-1", user_id="U-1", book_id="B-2", loan_date=date(2026, 4, 8), due_date=date(2026, 4, 18)),
    Loan(loan_id="L-2", user_id="U-2", book_id="B-3", loan_date=date(2026, 4, 7), due_date=date(2026, 4, 17)),
    Loan(loan_id="L-3", user_id="U-3", book_id="B-2", loan_date=date(2026, 4, 15), due_date=date(2026, 4, 25)),
    Loan(loan_id="L-4", user_id="U-4", book_id="B-2", loan_date=date(2026, 4, 16), due_date=date(2026, 4, 26)),
    Loan(loan_id="L-5", user_id="U-5", book_id="B-2", loan_date=date(2026, 4, 17), due_date=date(2026, 4, 27)),
    Loan(loan_id="L-6", user_id="U-2", book_id="B-2", loan_date=date(2026, 4, 19), due_date=date(2026, 4, 29)),
    Loan(loan_id="L-7", user_id="U-3", book_id="B-4", loan_date=date(2026, 4, 20), due_date=date(2026, 4, 30)),
    Loan(loan_id="L-8", user_id="U-4", book_id="B-6", loan_date=date(2026, 4, 21), due_date=date(2026, 5, 1)),
    Loan(loan_id="L-9", user_id="U-5", book_id="B-6", loan_date=date(2026, 4, 22), due_date=date(2026, 5, 2)),
    Loan(loan_id="L-10", user_id="U-1", book_id="B-6", loan_date=date(2026, 4, 23), due_date=date(2026, 5, 3)),
    Loan(loan_id="L-11", user_id="U-2", book_id="B-7", loan_date=date(2026, 4, 24), due_date=date(2026, 5, 4)),
]


# ==================== HELPER FUNKCIJE ====================
def get_all_users():
    return USERS_DB


def get_user_by_id(user_id: str):
    for user in USERS_DB:
        if user.user_id == user_id:
            return user
    return None


def get_all_books():
    return BOOKS_DB


def get_book_by_id(book_id: str):
    for book in BOOKS_DB:
        if book.book_id == book_id:
            return book
    return None


def get_all_loans():
    return LOANS_DB


def get_next_user_id():
    return f"U-{len(USERS_DB) + 1}"


def get_next_book_id():
    return f"B-{len(BOOKS_DB) + 1}"


def get_next_loan_id():
    return f"L-{len(LOANS_DB) + 1}"


def add_user(full_name: str, email: str):
    user = User(user_id=get_next_user_id(), full_name=full_name, email=email)
    USERS_DB.append(user)
    return user


def add_book(title: str, copies: int):
    book = Book(book_id=get_next_book_id(), title=title, total_copies=copies)
    BOOKS_DB.append(book)
    return book


def borrow_book(user_id: str, book_id: str, loan_date: date, due_date: date):
    book = get_book_by_id(book_id)
    book.borrowed_copies += 1
    loan = Loan(
        loan_id=get_next_loan_id(),
        user_id=user_id,
        book_id=book_id,
        loan_date=loan_date,
        due_date=due_date,
    )
    LOANS_DB.append(loan)
    return loan


def return_book(user_id: str, book_id: str):
    for loan in LOANS_DB:
        if loan.user_id == user_id and loan.book_id == book_id:
            loan.returned = True
            book = get_book_by_id(book_id)
            if book:
                book.borrowed_copies -= 1
            return


def calculate_fine(user_id: str, book_id: str, return_date: date):
    for loan in LOANS_DB:
        if loan.user_id == user_id and loan.book_id == book_id and not loan.returned:
            delta = (return_date - loan.due_date).days
            return delta * DAILY_FINE
    return 0.0


def get_loans_with_user_and_book():
    loans = []
    for loan in LOANS_DB:
        user = get_user_by_id(loan.user_id)
        book = get_book_by_id(loan.book_id)
        loans.append(
            {
                "loan_id": loan.loan_id,
                "user_id": loan.user_id,
                "user_name": user.full_name if user else loan.user_id,
                "user_email": user.email if user else "",
                "book_id": loan.book_id,
                "book_title": book.title if book else loan.book_id,
                "loan_date": loan.loan_date,
                "due_date": loan.due_date,
                "returned": loan.returned,
            }
        )
    return loans


# ==================== APLIKACIJA ====================
app = FastAPI(title="FONoteka", version="1.0.0")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


# ==================== HTML RUTE ====================
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "users": get_all_users(),
            "books": get_all_books(),
            "loans": get_loans_with_user_and_book(),
            "today": date.today().isoformat(),
            "daily_fine": DAILY_FINE,
        },
    )


@app.get("/users", response_class=HTMLResponse)
async def users_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="users.html",
        context={
            "request": request,
            "users": get_all_users(),
            "books": get_all_books(),
            "loans": get_loans_with_user_and_book(),
            "today": date.today().isoformat(),
            "daily_fine": DAILY_FINE,
        },
    )


@app.get("/books", response_class=HTMLResponse)
async def books_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="books.html",
        context={
            "request": request,
            "users": get_all_users(),
            "books": get_all_books(),
            "loans": get_loans_with_user_and_book(),
            "today": date.today().isoformat(),
            "daily_fine": DAILY_FINE,
        },
    )


@app.get("/loans", response_class=HTMLResponse)
async def loans_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="loans.html",
        context={
            "request": request,
            "users": get_all_users(),
            "books": get_all_books(),
            "loans": get_loans_with_user_and_book(),
            "today": date.today().isoformat(),
            "daily_fine": DAILY_FINE,
            "fine": None,
        },
    )


# ==================== API RUTE - KNJIGE ====================
@app.get("/api/users/", response_model=list[User])
async def list_users():
    return get_all_users()


@app.get("/api/users/{user_id}", response_model=User)
async def get_user(user_id: str):
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Korisnik nije pronadjen")
    return user


@app.post("/api/users/add")
async def add_user_api(full_name: str, email: str):
    user = add_user(full_name=full_name, email=email)
    return {"message": "Korisnik dodat", "user_id": user.user_id}


@app.get("/api/books/", response_model=list[Book])
async def list_books():
    return get_all_books()


@app.get("/api/books/{book_id}", response_model=Book)
async def get_book(book_id: str):
    book = get_book_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Knjiga nije pronadjena")
    return book


@app.get("/api/loans/", response_model=list[Loan])
async def list_loans():
    return get_all_loans()


@app.post("/api/books/add")
async def add_book_api(title: str, copies: int):
    book = add_book(title=title, copies=copies)
    return {"message": "Knjiga dodata", "book_id": book.book_id}


@app.post("/api/borrow")
async def borrow_book_api(user_id: str, book_id: str, loan_date: date, due_date: date):
    loan = borrow_book(user_id=user_id, book_id=book_id, loan_date=loan_date, due_date=due_date)
    return {"message": "Zaduzenje evidentirano", "loan": loan}


@app.post("/api/return")
async def return_book_api(user_id: str, book_id: str):
    return_book(user_id=user_id, book_id=book_id)
    return {"message": "Razduzenje evidentirano"}


@app.get("/api/fine")
async def get_fine(user_id: str, book_id: str, return_date: date):
    fine = calculate_fine(user_id=user_id, book_id=book_id, return_date=return_date)
    return {"fine": fine}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
