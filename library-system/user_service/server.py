from concurrent import futures
import grpc
import user_service_pb2
import user_service_pb2_grpc
from uuid import uuid4

users_db = {
    "1": {
        "name": "Admin",
        "email": "admin@library.com",
        "status": "active"
    }
}

class UserService(user_service_pb2_grpc.UserServiceServicer):
    
    def CreateUser(self, request, context):
        
        try:
            
            user_id = str(uuid4())
            
            
            if not request.name or not request.email:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "имя и почта требуются")
            
            if "@" not in request.email:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "неправельный формат")
            
            
            for uid, user in users_db.items():
                if user["email"] == request.email:
                    context.abort(grpc.StatusCode.ALREADY_EXISTS, "Почта уже зарегестрированна")
            
            
            users_db[user_id] = {
                "name": request.name,
                "email": request.email,
                "status": "active"
            }
            
            return user_service_pb2.UserResponse(
                user_id=user_id,
                name=request.name,
                email=request.email,
                status="active"
            )
            
        except Exception as e:
            context.abort(grpc.StatusCode.INTERNAL, f"Server error: {str(e)}")
    
    def GetUserInfo(self, request, context):
        
        try:
            if request.user_id not in users_db:
                context.abort(grpc.StatusCode.NOT_FOUND, "не найден")
            
            user = users_db[request.user_id]
            
            return user_service_pb2.UserResponse(
                user_id=request.user_id,
                name=user["name"],
                email=user["email"],
                status=user["status"]
            )
            
        except Exception as e:
            context.abort(grpc.StatusCode.INTERNAL, f"Server error: {str(e)}")

    def GetUserByEmail(self, request, context):
        for user_id, user in users_db.items():
            if user["email"] == request.email:
                return user_service_pb2.UserResponse(
                    user_id=user_id,
                    name=user["name"],
                    email=user["email"]
                )
        context.abort(grpc.StatusCode.NOT_FOUND, "не найден")

def serve():
    
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    user_service_pb2_grpc.add_UserServiceServicer_to_server(UserService(), server)
    server.add_insecure_port("[::]:50052")
    print("UserService started on port 50052")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()