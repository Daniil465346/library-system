from concurrent import futures
import grpc
import os
import time
import psycopg2
import psycopg2.extras
import book_service_pb2
import book_service_pb2_grpc
import logging


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_HOST = os.environ.get("POSTGRES_HOST", "postgres")
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")
DB_NAME = os.environ.get("POSTGRES_DB", "books_db")
DB_USER = os.environ.get("POSTGRES_USER", "postgres")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")


def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


def init_db():
    for _ in range(10):
        try:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS books (
                            id TEXT PRIMARY KEY,
                            title TEXT NOT NULL,
                            author TEXT NOT NULL,
                            year INTEGER NOT NULL,
                            available BOOLEAN NOT NULL
                        )
                    """)
                    cur.execute("SELECT COUNT(*) FROM books")
                    if cur.fetchone()[0] == 0:
                        cur.executemany(
                            "INSERT INTO books (id, title, author, year, available) VALUES (%s, %s, %s, %s, %s)",
                            [
                                ("1", "Война и мир", "Лев Толстой", 1869, True),
                                ("2", "Весна", "Джордж Старедж", 1949, True),
                                ("3", "Охота и мир", "Лев Толстой", 1769, True),
                            ]
                        )
            return
        except psycopg2.OperationalError:
            time.sleep(1)
    raise RuntimeError("Не удалось подключиться к Postgres")


def fetch_book(book_id):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT * FROM books WHERE id = %s", (book_id,))
            return cur.fetchone()


def fetch_all_books():
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("SELECT * FROM books ORDER BY id")
            return cur.fetchall()


def update_availability(book_id, available):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE books SET available = %s WHERE id = %s", (available, book_id))
            return cur.rowcount


init_db()

class BookService(book_service_pb2_grpc.BookServiceServicer):
    
    def GetBookInfo(self, request, context):
        
        logger.info(f"Requested book info for ID: {request.book_id}")
        book = fetch_book(request.book_id)
        if not book:
            logger.warning(f"Book not found: {request.book_id}")
            context.abort(grpc.StatusCode.NOT_FOUND, "Book not found")
            
        return book_service_pb2.BookResponse(
            id=book["id"],
            title=book["title"],
            author=book["author"],
            year=book["year"]
        )
    
    def CheckAvailability(self, request, context):
        book = fetch_book(request.book_id)
        if not book:
            context.abort(grpc.StatusCode.NOT_FOUND, "Book not found")
        
        return book_service_pb2.AvailabilityResponse(
            is_available=book["available"]
        )
    
    def GetAllBooks(self, request, context):
        
        logger.info("Requested all books")
        
        for book in fetch_all_books():
            yield book_service_pb2.BookResponse(
                id=book["id"],
                title=book["title"],
                author=book["author"],
                year=book["year"]
            )
    
    def ReserveBook(self, request, context):
        book = fetch_book(request.book_id)
        if not book:
            context.abort(grpc.StatusCode.NOT_FOUND, "Book not found")
        
        if book["available"]:
            update_availability(request.book_id, False)
            return book_service_pb2.AvailabilityResponse(is_available=True)
        return book_service_pb2.AvailabilityResponse(is_available=False)

    def ReleaseBook(self, request, context):
        book = fetch_book(request.book_id)
        if not book:
            context.abort(grpc.StatusCode.NOT_FOUND, "Book not found")
        update_availability(request.book_id, True)
        return book_service_pb2.AvailabilityResponse(is_available=True)

    def ReturnBook(self, request, context):
        book = fetch_book(request.book_id)
        if not book:
            context.abort(grpc.StatusCode.NOT_FOUND, "Book not found")
        
        update_availability(request.book_id, True)
        return book_service_pb2.AvailabilityResponse(is_available=True)

def serve():
    
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    book_service_pb2_grpc.add_BookServiceServicer_to_server(BookService(), server)
    server.add_insecure_port('[::]:50051')
    logger.info("BookService started on port 50051")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()