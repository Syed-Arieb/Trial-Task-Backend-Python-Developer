from fastapi import APIRouter, HTTPException
from app.database import supabase
from app.services.llm import generate_chapter_with_context

router = APIRouter(prefix="/chapters", tags=["Chapter Generation"])


@router.post("/generate-next/{book_id}")
def generate_next_chapter(book_id: str):
    # Retrieve the book record
    book = supabase.table("books").select("*").eq("id", book_id).single().execute().data
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Verify that the outline has passed the editor review stage
    if book["status_outline_notes"] != "no_notes_needed":
        return {
            "status": "paused",
            "message": "Outline needs approval before generating chapters.",
        }

    # Calculate the next sequential chapter number based on existing chapters
    existing_chapters = (
        supabase.table("chapters")
        .select("chapter_number", "summary")
        .eq("book_id", book_id)
        .order("chapter_number")
        .execute()
        .data
    )
    next_chap_num = len(existing_chapters) + 1

    # Build the context string by aggregating summaries from all preceding chapters
    context_summaries = "\n".join(
        [f"Chap {c['chapter_number']}: {c['summary']}" for c in existing_chapters]
    )

    # Request the chapter content from the LLM using the outline and previous summaries as context
    raw_output = generate_chapter_with_context(
        title=book["title"],
        outline=book["outline"],
        chapter_num=next_chap_num,
        previous_summaries=context_summaries,
    )

    # Parse the generated output to separate the chapter text from the summary
    content_parts = raw_output.split("[SUMMARY]")
    chapter_content = content_parts[0].strip()
    chapter_summary = (
        content_parts[1].strip()
        if len(content_parts) > 1
        else "Summary generation failed."
    )

    # Store the new chapter and set its status to require an editor review
    new_chapter = {
        "book_id": book_id,
        "chapter_number": next_chap_num,
        "content": chapter_content,
        "summary": chapter_summary,
        "chapter_notes_status": "yes",  # Pending editor review
    }

    supabase.table("chapters").insert(new_chapter).execute()

    return {
        "chapter_number": next_chap_num,
        "message": f"Chapter {next_chap_num} generated. Paused for editor review.",
        "summary": chapter_summary,
    }
