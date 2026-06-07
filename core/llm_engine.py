#llm_engine.py
import google.generativeai as genai
import json
import os
import sys
import re
import time
import hashlib

# Add the parent directory to the system path to allow importing from utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.configurations import GEMINI_API_KEY
from utils.llm_prompts import (
    get_refinement_prompt,
    get_project_discovery_prompt,
    get_project_window_prompt,
    get_project_regenerate_prompt,
)

# Configure the SDK
genai.configure(api_key=GEMINI_API_KEY)

# Centralize model selection
MODEL_NAME = "gemini-3.1-flash-lite"

# Initialize the model with a low temperature for strict formatting
generation_config = genai.types.GenerationConfig(
    temperature=0.2,
)

# Updated model for the chained workflow
model = genai.GenerativeModel(MODEL_NAME, generation_config=generation_config)

# --- CACHING & RETRY LOGIC ---
_PROMPT_CACHE = {}

def _get_cached_or_generate(prompt: str) -> str:
    """
    Executes the prompt against the model with caching and exponential backoff for 429 errors.
    Prevents duplicate API calls for identical prompts.
    """
    prompt_hash = hashlib.sha256(prompt.encode('utf-8')).hexdigest()
    if prompt_hash in _PROMPT_CACHE:
        return _PROMPT_CACHE[prompt_hash]

    max_retries = 4
    backoff_factor = 2

    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            safe_text = _get_safe_text(response)
            if safe_text:
                _PROMPT_CACHE[prompt_hash] = safe_text
            return safe_text
        except Exception as e:
            error_str = str(e).lower()
            if "429" in error_str or "quota" in error_str or "exhausted" in error_str:
                if attempt < max_retries - 1:
                    time.sleep(backoff_factor ** attempt)
                    continue
            raise e
    return ""


def _get_safe_text(response) -> str:
    """
    Safely extract text from the model response, avoiding accessor errors
    if the response candidate block is blocked or returned empty parts.
    """
    try:
        return response.text
    except ValueError:
        # Handles the "Invalid operation: The response.text quick accessor..." exception safely
        return ""
    except Exception as e:
        print(f"Warning: Failed to extract text from response. Error: {e}")
        return ""


def _strip_markdown_json(raw_text: str) -> str:
    """
    Remove markdown code fences if the model returns JSON wrapped in ```json blocks.
    """
    if not raw_text:
        return ""

    cleaned = raw_text.strip()

    if cleaned.startswith("```json"):
        cleaned = cleaned[7:].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:].strip()

    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()

    return cleaned


def _parse_json_response(response_text: str) -> dict:
    """
    Parse a JSON response safely and return a structured fallback on failure.
    """
    raw_text = _strip_markdown_json(response_text)

    if not raw_text:
        return {"error": "Empty response received.", "raw_output": ""}

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        return {"error": "Failed to parse JSON.", "raw_output": raw_text}


def _clean_title(value):
    """
    Remove markdown-style emphasis characters and trim stray whitespace.
    Keeps titles clean for direct UI rendering.
    """
    if not isinstance(value, str):
        return value

    cleaned = value.strip()
    cleaned = re.sub(r"^[\s*_`#-]+", "", cleaned)
    cleaned = re.sub(r"[\s*_`#-]+$", "", cleaned)
    cleaned = cleaned.replace("__", "_")
    cleaned = cleaned.replace("**", "")
    cleaned = cleaned.replace("*", "")
    cleaned = cleaned.replace("`", "")
    return cleaned.strip()


def _normalize_project_questions(data: dict) -> dict:
    """
    Normalize discovery questions so the UI gets a stable, direct-render shape.
    Enforces ordering so Editor and OS questions are always positioned last.
    Strips recommendation and reason from the OS question for cleaner UI rendering.
    """
    if not isinstance(data, dict):
        return data

    questions = data.get("questions")
    if isinstance(questions, list):
        other_questions = []
        editor_question = None
        os_question = None

        for question in questions:
            if not isinstance(question, dict):
                continue

            q_key = question.get("key", "")
            q_dict = {
                "key": q_key,
                "question": _clean_title(question.get("question", "")),
                "recommendation": _clean_title(question.get("recommendation", "")),
                "reason": _clean_title(question.get("reason", "")),
                "options": question.get("options", []) if isinstance(question.get("options", []), list) else [],
                "compulsory": bool(question.get("compulsory", False)),
                "search_query": _clean_title(question.get("search_query", "")),
            }

            lower_key = q_key.lower()

            if "os" in lower_key or "operating_system" in lower_key:
                q_dict["recommendation"] = ""
                q_dict["reason"] = ""
                os_question = q_dict
            elif "editor" in lower_key or "ide" in lower_key:
                editor_question = q_dict
            else:
                other_questions.append(q_dict)

        normalized_questions = other_questions
        if editor_question:
            normalized_questions.append(editor_question)
        if os_question:
            normalized_questions.append(os_question)

        data["questions"] = normalized_questions

    return data


def _normalize_project_steps(data: dict) -> dict:
    """
    Normalize roadmap steps so the UI can render them without extra cleanup.
    """
    if not isinstance(data, dict):
        return data

    project_steps = data.get("project_steps")
    if isinstance(project_steps, list):
        normalized_steps = []
        for step in project_steps:
            if not isinstance(step, dict):
                continue

            normalized_substeps = []
            substeps = step.get("substeps", [])
            if isinstance(substeps, list):
                for substep in substeps:
                    if not isinstance(substep, dict):
                        continue
                    normalized_substeps.append(
                        {
                            "title": _clean_title(substep.get("title", "")),
                            "instructions": substep.get("instructions", "") if isinstance(substep.get("instructions", ""), str) else str(substep.get("instructions", "")),
                        }
                    )

            step_id = step.get("step_id")
            if isinstance(step_id, str) and step_id.isdigit():
                step_id = int(step_id)

            normalized_steps.append(
                {
                    "step_id": step_id,
                    "type": _clean_title(step.get("type", "")),
                    "title": _clean_title(step.get("title", "")),
                    "description": step.get("description", "") if isinstance(step.get("description", ""), str) else str(step.get("description", "")),
                    "substeps": normalized_substeps,
                    "options": step.get("options", []) if isinstance(step.get("options", []), list) else [],
                    "recommended": _clean_title(step.get("recommended", "")),
                    "reason": step.get("reason", "") if isinstance(step.get("reason", ""), str) else str(step.get("reason", "")),
                    "reconfigure_trigger": bool(step.get("reconfigure_trigger", False)),
                }
            )
        data["project_steps"] = normalized_steps

    future_headings = data.get("future_headings")
    if isinstance(future_headings, list):
        data["future_headings"] = [
            _clean_title(item) if isinstance(item, str) else str(item)
            for item in future_headings
        ]

    return data


def _normalize_project_json(data: dict) -> dict:
    """
    Apply all project-mode cleanup rules in one place.
    """
    data = _normalize_project_questions(data)
    data = _normalize_project_steps(data)
    return data


def refine_goal(messy_input: str, mode: str) -> str:
    """
    Call 1: Generates the strict text bullets based on the selected mode.
    """
    prompt = get_refinement_prompt(messy_input, mode)
    try:
        safe_text = _get_cached_or_generate(prompt)

        if not safe_text:
            return "Error: Empty response from model. Please try again."

        return safe_text.strip()
    except Exception as e:
        return f"Error: Generation failed. Details: {e}"


def generate_study_roadmap(approved_goal: str) -> dict:
    """
    Call 2: Chains the approved bullets into the full JSON structure.
    """
    system_instruction = """
You are a technical curriculum architect. Create a structured study roadmap based exactly on the provided approved milestones.

You MUST return the output exclusively as a valid JSON object following this exact schema:
{
  "curriculum": [
    {
      "module_id": "M1",
      "title": "Module Title Here",
      "search_keywords": ["Keyword 1", "Keyword 2"],
      "action_items": [
        {
          "id": "task_1",
          "description": "Task description",
          "sub_steps": ["Subtopic 1", "Subtopic 2"]
        }
      ]
    }
  ]
}

Return ONLY the raw JSON.
""".strip()

    prompt = f"{system_instruction}\n\nApproved Milestones:\n{approved_goal}"

    try:
        safe_text = _get_cached_or_generate(prompt)
        return _parse_json_response(safe_text)
    except Exception as e:
        return {"error": f"Generation request failed: {str(e)}", "raw_output": ""}


# --- NEW PROJECT MODE GENERATORS ---

def generate_project_discovery(project_goal: str) -> dict:
    """
    Function 1: Project Mode Step 0
    Analyzes the project goal and produces architectural/design discovery questions.
    """
    prompt = get_project_discovery_prompt(project_goal)

    try:
        safe_text = _get_cached_or_generate(prompt)
        parsed = _parse_json_response(safe_text)
        return _normalize_project_json(parsed)
    except Exception as e:
        return {"error": f"Generation request failed: {str(e)}", "raw_output": ""}


def generate_project_window(project_goal: str, decision_answers: str) -> dict:
    """
    Function 2: Project Mode Window Generator
    Generates the roadmap steps based on the project goal and discovery decisions.
    """
    prompt = get_project_window_prompt(project_goal, decision_answers)

    try:
        safe_text = _get_cached_or_generate(prompt)
        parsed = _parse_json_response(safe_text)
        return _normalize_project_json(parsed)
    except Exception as e:
        return {"error": f"Generation request failed: {str(e)}", "raw_output": ""}


def regenerate_project_window(current_roadmap: dict, decision_change: str, locked_steps: list) -> dict:
    """
    Function 3: Project Mode Dynamic Pivot
    Generates replacement steps by preserving locked steps and plotting a new future course based on a pivot/change.
    """
    prompt = get_project_regenerate_prompt(current_roadmap, decision_change, locked_steps)

    try:
        safe_text = _get_cached_or_generate(prompt)
        parsed = _parse_json_response(safe_text)
        return _normalize_project_json(parsed)
    except Exception as e:
        return {"error": f"Generation request failed: {str(e)}", "raw_output": ""}


# --- EXISTING STUDY MODE PIVOT FUNCTIONS ---

def recalculate_roadmap_targeted(
    current_json: dict,
    user_change_request: str,
    pivot_instruction: str
) -> dict:
    """
    Dynamic pivot logic for targeted roadmap updates.
    """
    system_instruction = f"""
You are a curriculum engineering agent modifying an active track deployment layout.
The user is applying an inline adjustment: "{user_change_request}"
Additional instructions: "{pivot_instruction}"

CRITICAL LOCK DESIGN RULES:
- Parse instructions regarding pivot index targets.
- Maintain historical stability: retain names, IDs, structure layouts, and attributes for all target locked sections.
- Freely rebuild downstream tasks to introduce the new stack or structural shifts cleanly.
- Return strictly the updated JSON using the same schema.
""".strip()

    prompt = f"{system_instruction}\n\nCurrent Roadmap:\n{json.dumps(current_json, ensure_ascii=False)}"

    try:
        safe_text = _get_cached_or_generate(prompt)
        return _parse_json_response(safe_text)
    except Exception as e:
        return {"error": f"Generation request failed: {str(e)}", "raw_output": ""}


def recalculate_roadmap(
    current_json: dict,
    user_change_request: str,
    completed_tasks: list,
    pivot_mode: str
) -> dict:
    """
    Backward-compatible wrapper for recalculating the roadmap.

    - Complete Rewrite: rebuild the entire roadmap from scratch.
    - Otherwise: preserve completed tasks and adjust only the remaining path.
    """
    if pivot_mode == "Complete Rewrite":
        pivot_instruction = (
            "The user is completely pivoting their project and wants a fresh start. "
            "Disregard previous completions and restructure the entire syllabus to fit the new goal."
        )
    else:
        pivot_instruction = (
            "The user is pivoting their technological stack or project goals mid-way. "
            f"Preserve completed task IDs and do not alter completed work: {completed_tasks}. "
            "Rewrite and adjust only the uncompleted modules and tasks so the roadmap transitions smoothly."
        )

    return recalculate_roadmap_targeted(
        current_json=current_json,
        user_change_request=user_change_request,
        pivot_instruction=pivot_instruction,
    )