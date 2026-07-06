
import user_service_pb2
import user_service_pb2_grpc

import os
import sys
import grpc
from concurrent import futures

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import order_service_pb2
import order_service_pb2_grpc
import book_service_pb2
import book_service_pb2_grpc

class OrderService(order_service_pb2_grpc.OrderServiceServicer):
    def CreateOrder(self, request, context):
        
        with grpc.insecure_channel('book_service:50051') as channel:
            stub = book_service_pb2_grpc.BookServiceStub(channel)
            availability = stub.CheckAvailability(
                book_service_pb2.BookRequest(book_id=request.book_id))
            
            if not availability.is_available:
                return order_service_pb2.OrderResponse(
                    success=False,
                    message="Книга временно недоступна"
                )
        try:
            return order_service_pb2.OrderResponse(
                success=True,
                message="Заказ успешно оформлен"
            )
        except Exception as e:
            context.abort(grpc.StatusCode.INTERNAL, f"Error creating order: {str(e)}")
def GetUserOrders(self, request, context):
    
    return order_service_pb2.UserOrdersResponse(
        orders=[
            order_service_pb2.OrderInfo(
                book_id="1",
                order_date="2023-01-01"
            )
        ]
    )
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    order_service_pb2_grpc.add_OrderServiceServicer_to_server(OrderService(), server)
    server.add_insecure_port('[::]:50053')
    print("OrderService started on port 50053")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()