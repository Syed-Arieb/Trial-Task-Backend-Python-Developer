from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.services.notifications import send_email_notification
from docx import Document
import os
import re

router = APIRouter(prefix="/compile", tags=["Final Compilation"])


def _add_formatted_text(paragraph, text):
    """Helper to parse simple bold (**text**) and italic (*text*) markdown formatting."""
    # Split by bold tags
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        else:
            # Split remainder by italic tags
            subparts = re.split(r"(\*.*?\*)", part)
            for subpart in subparts:
                if subpart.startswith("*") and subpart.endswith("*"):
                    paragraph.add_run(subpart[1:-1]).italic = True
                else:
                    paragraph.add_run(subpart)


@router.post("/{book_id}")
def compile_book(book_id: str, recipient_email: str):
    # Load the book metadata and its corresponding chapters in order
    book = supabase.table("books").select("*").eq("id", book_id).single().execute().data
    chapters = (
        supabase.table("chapters")
        .select("*")
        .eq("book_id", book_id)
        .order("chapter_number")
        .execute()
        .data
    )

    if not book or not chapters:
        raise HTTPException(status_code=404, detail="Data missing for compilation.")

    # Ensure the book has passed the final editor review before compiling
    if book["final_review_notes_status"] == "no":
        return {
            "message": "Final compilation paused. Awaiting final_review_notes_status change."
        }

    # Build the Word document programmatically
    doc = Document()
    doc.add_heading(book["title"], 0)

    isFirst = True

    for chap in chapters:
        if isFirst:
            isFirst = False
        else:
            doc.add_page_break()

        lines = chap["content"].split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Map basic Markdown elements to native Word paragraph styles and heading levels
            if line.startswith("# "):
                doc.add_heading(line[2:].strip(), level=1)
            elif line.startswith("## "):
                doc.add_heading(line[3:].strip(), level=2)
            elif line.startswith("### "):
                doc.add_heading(line[4:].strip(), level=3)
            elif line.startswith("#### "):
                doc.add_heading(line[5:].strip(), level=4)
            elif line.startswith("- ") or line.startswith("* "):
                p = doc.add_paragraph(style="List Bullet")
                _add_formatted_text(p, line[2:].strip())
            else:
                p = doc.add_paragraph()
                _add_formatted_text(p, line)

    file_name = f"outputs/{book_id}.docx"
    os.makedirs("outputs", exist_ok=True)
    doc.save(file_name)

    # Mark the book output as ready and notify the editor
    supabase.table("books").update({"book_output_status": "ready"}).eq(
        "id", book_id
    ).execute()

    send_email_notification(
        recipient_email=recipient_email,
        subject=f"Book Complete: {book['title']}",
        body=f"The final draft for '{book['title']}' has been compiled and is ready for download.",
    )

    return {"status": "success", "file_path": file_name}
