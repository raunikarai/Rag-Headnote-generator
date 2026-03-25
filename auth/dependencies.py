from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from auth.firebase import verify_firebase_token

# This is what Swagger uses to show the lock icon
security = HTTPBearer()

async def get_current_user(cred = Depends(security)):
    # cred.credentials extracts ONLY the token part, 
    # even if Swagger/Client sends "Bearer <token>"
    token = cred.credentials 
    
    try:
        user = verify_firebase_token(token)
        return user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired Firebase token: {str(e)}",
        )