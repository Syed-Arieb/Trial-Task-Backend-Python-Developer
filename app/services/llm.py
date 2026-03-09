from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()


def generate_text_with_gemini(prompt: str):
    """Sends a synchronous request to the Gemini API and returns the generated text."""
    try:
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
        )
        return response.text
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return None


def generate_outline_from_llm(title: str, notes: str):
    prompt = f"""
    You are an expert book strategist. 
    Create a structured outline for a book titled: '{title}'.
    User Instructions/Themes: {notes}
    
    Format Requirements:
    - Provide a high-level summary.
    - List 5 to 8 Chapters.
    - For each chapter, provide a 2-sentence description of the goal.
    """
    return generate_text_with_gemini(prompt)


def generate_chapter_with_context(
    title: str,
    outline: str,
    chapter_num: int,
    previous_summaries: str,
    chapter_notes: str = "",
):
    """
    Generates a single book chapter, maintaining continuity by using 
    summaries from all preceding chapters as context.
    """
    prompt = f"""
    Title: {title}
    Full Outline: {outline}
    
    Context from Previous Chapters:
    {previous_summaries if previous_summaries else "This is the first chapter."}
    
    Task: Write Chapter {chapter_num}.
    Editor's Specific Notes for this Chapter: {chapter_notes if chapter_notes else "None"}
    
    Instructions:
    1. Write the full chapter content in an engaging style.
    2. At the very end, provide a brief summary of this chapter inside [SUMMARY] tags.
    3. Use Markdown formatting for headings, bold, and italics. Chapter title should be in H1 format.
    """
    return generate_text_with_gemini(prompt)
