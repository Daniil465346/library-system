FROM python:3.9-slim

WORKDIR /app

RUN pip install --no-cache-dir protobuf==3.20.3 && \
    pip install --no-cache-dir grpcio==1.48.2


COPY book_service/book_service_pb2.py .
COPY book_service/book_service_pb2_grpc.py .
COPY user_service/user_service_pb2.py .
COPY user_service/user_service_pb2_grpc.py .
COPY order_service/order_service_pb2.py .
COPY order_service/order_service_pb2_grpc.py .

COPY order_service/server.py .
COPY order_service/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

HEALTHCHECK --interval=30s --timeout=3s \
    CMD python -c "import grpc; channel = grpc.insecure_channel('localhost:50053'); channel.close()" || exit 1

EXPOSE 50053
CMD ["python", "server.py"]