from fastapi import APIRouter

router = APIRouter()


@router.get("/metadata")
async def metadata():
    return {
        "team_name": "Abhishek Sharma",
        "team_members": ["Abhishek Sharma"],
        "model": "gemini-3.5-flash",
        "approach": "hybrid-composition-with-ranking",
        "version": "1.0.0",
        "contact_email": "abhishekwork1412@gmail.com",
        "submitted_at": "2026-07-08T03:30:00Z"
    }