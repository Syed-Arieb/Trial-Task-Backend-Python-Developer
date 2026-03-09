from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import supabase
from app.services.llm import generate_outline_from_llm
from app.services.notifications import send_email_notification

router = APIRouter(prefix="/outline", tags=["Outline Stage"])


class CreateBookRequest(BaseModel):
    title: str
    notes_on_outline_before: str


@router.post("/generate")
def create_outline(request: CreateBookRequest, editor_email: str):
    # Ensure the editor provided notes before generating the outline
    if not request.notes_on_outline_before:
        raise HTTPException(
            status_code=400, detail="notes_on_outline_before is mandatory."
        )

    # Request the initial outline draft from the LLM
    generated_outline = generate_outline_from_llm(
        request.title, request.notes_on_outline_before
    )

    # Persist the book details and the generated outline to the database
    data = {
        "title": request.title,
        "notes_on_outline_before": request.notes_on_outline_before,
        "outline": generated_outline,
        "status_outline_notes": "no",  # Pending editor review
        "book_output_status": "paused_outline",
    }

    response = supabase.table("books").insert(data).execute()

    send_email_notification(
        recipient_email=editor_email,
        subject="Action Required: Book Outline Ready",
        body=f"The outline for '{request.title}' is ready for your review in the database.",
    )

    return {
        "message": "Outline generated and stored. Waiting for editor review.",
        "data": response.data,
    }


@router.post("/approve/{book_id}")
def approve_outline(book_id: str):
    # Confirm the book record is valid before approving
    book_response = supabase.table("books").select("*").eq("id", book_id).single().execute()
    if not book_response.data:
        raise HTTPException(status_code=404, detail="Book not found")

    # Mark the outline as approved so chapter generation can begin
    update_response = (
        supabase.table("books")
        .update({"status_outline_notes": "no_notes_needed"})
        .eq("id", book_id)
        .execute()
    )

    return {
        "message": "Outline approved successfully. Ready for chapter generation.",
        "data": update_response.data,
    }
