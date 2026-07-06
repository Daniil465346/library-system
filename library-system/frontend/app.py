from flask import Flask, render_template, request, redirect, url_for
import grpc
import book_service_pb2
import book_service_pb2_grpc
import user_service_pb2
import user_service_pb2_grpc
import order_service_pb2
import order_service_pb2_grpc
from datetime import datetime
import logging

app = Flask(__name__)
orders_db = []

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_books():
    
    try:
        with grpc.insecure_channel('book_service:50051') as channel:
            stub = book_service_pb2_grpc.BookServiceStub(channel)
            response = stub.GetAllBooks(book_service_pb2.Empty())
            return [book for book in response]
    except grpc.RpcError as e:
        logger.error(f"BookService error: {e.code().name} - {e.details()}")
        return []

@app.route('/')
def index():
    
    return render_template('index.html', books=get_books())

@app.route('/order', methods=['POST'])
def create_order():
    
    try:
        
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        book_id = request.form.get('book_id', '').strip()

        
        if not all([name, email, book_id]):
            return redirect(url_for('index'))

        user_id = None
        book_info = None
        book_reserved = False

        
        try:
            with grpc.insecure_channel('user_service:50052') as channel:
                stub = user_service_pb2_grpc.UserServiceStub(channel)
                
                
                try:
                    user_response = stub.GetUserByEmail(
                        user_service_pb2.UserEmailRequest(email=email)
                    )
                    user_id = user_response.user_id
                    logger.info(f"Found existing user: {user_id}")
                
                
                except grpc.RpcError as e:
                    if e.code() == grpc.StatusCode.NOT_FOUND:
                        user_response = stub.CreateUser(
                            user_service_pb2.CreateUserRequest(
                                name=name,
                                email=email
                            )
                        )
                        user_id = user_response.user_id
                        logger.info(f"Created new user: {user_id}")
                    else:
                        raise

        except grpc.RpcError as e:
            logger.error(f"UserService error: {e.code().name} - {e.details()}")
            return render_template('error.html',
                                message=f"Ошибка работы с пользователем: {e.details()}")

        
        try:
            with grpc.insecure_channel('book_service:50051') as channel:
                stub = book_service_pb2_grpc.BookServiceStub(channel)
                
        
                book_info = stub.GetBookInfo(book_service_pb2.BookRequest(book_id=book_id))
                
                
                reserve_response = stub.ReserveBook(
                    book_service_pb2.BookRequest(book_id=book_id)
                )
                
                if not reserve_response.is_available:
                    return render_template('error.html',
                                        message="Книга уже занята другим пользователем")
                
                book_reserved = True
                logger.info(f"Book {book_id} reserved")

        except grpc.RpcError as e:
            logger.error(f"BookService error: {e.code().name} - {e.details()}")
            return render_template('error.html',
                                message=f"Ошибка работы с книгой: {e.details()}")

        
        try:
            with grpc.insecure_channel('order_service:50053') as channel:
                stub = order_service_pb2_grpc.OrderServiceStub(channel)
                
                
                stub.CreateOrder(
                    order_service_pb2.OrderRequest(
                        user_id=user_id,
                        book_id=book_id
                    )
                )

                
                orders_db.append({
                    'user_name': name,
                    'user_email': email,
                    'book_title': book_info.title,
                    'book_id': book_id,
                    'order_date': datetime.now().strftime("%Y-%m-%d %H:%M")
                })
                
                return render_template('order_result.html',
                                    orders=orders_db,
                                    user_name=name,
                                    user_email=email)

        except grpc.RpcError as e:
            
            if book_reserved:
                try:
                    with grpc.insecure_channel('book_service:50051') as channel:
                        stub = book_service_pb2_grpc.BookServiceStub(channel)
                        stub.ReleaseBook(book_service_pb2.BookRequest(book_id=book_id))
                        logger.info(f"Book {book_id} released")
                except grpc.RpcError as release_error:
                    logger.error(f"Book release failed: {release_error.details()}")
            
            return render_template('error.html',
                                message=f"Ошибка оформления заказа: {e.details()}")

    except Exception as e:
        logger.exception("Unexpected error in order processing")
        return render_template('error.html',
                            message=f"Неизвестная ошибка: {str(e)}")

@app.route('/my_orders', methods=['GET', 'POST'])
def my_orders():
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        if not email:
            return redirect(url_for('index'))
        
        user_orders = [order for order in orders_db if order['user_email'] == email]
        return render_template('my_orders.html', 
                            orders=user_orders, 
                            email=email)
    
    return render_template('my_orders.html')

@app.route('/return_book', methods=['POST'])
def return_book():
    try:
        book_id = request.form.get('book_id')
        email = request.form.get('email')
        
        if not all([book_id, email]):
            return redirect(url_for('my_orders'))

        
        for order in orders_db:
            if order['book_id'] == book_id and order['user_email'] == email:
                order['returned'] = True  
                break

        
        with grpc.insecure_channel('book_service:50051') as channel:
            stub = book_service_pb2_grpc.BookServiceStub(channel)
            try:
                response = stub.ReturnBook(book_service_pb2.BookRequest(book_id=book_id))
                if not response.is_available:
                    raise RuntimeError("Ошибка возврата книги")
            except grpc.RpcError as e:
                return render_template('error.html',
                                    message=f"Ошибка возврата: {e.details()}")

        return redirect(url_for('my_orders'))

    except Exception as e:
        return render_template('error.html',
                            message=f"Ошибка возврата: {str(e)}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)