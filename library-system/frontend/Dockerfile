FROM python:3.9-slim

WORKDIR /app

RUN pip install --no-cache-dir protobuf==3.20.3 && \
    pip install --no-cache-dir grpcio==1.48.2 flask==2.2.3


COPY book_service/book_service_pb2.py .
COPY book_service/book_service_pb2_grpc.py .
COPY user_service/user_service_pb2.py .
COPY user_service/user_service_pb2_grpc.py .
COPY order_service/order_service_pb2.py .
COPY order_service/order_service_pb2_grpc.py .

COPY frontend/app.py .
COPY frontend/requirements.txt .
COPY frontend/templates/ ./templates/
COPY frontend/static/ ./static/

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 5000
CMD ["python", "app.py"]

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 5000
CMD ["python", "app.py"]