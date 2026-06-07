# utils/llm_prompts.py

import json

def get_refinement_prompt(user_input: str, mode: str) -> str:
    """
    Build the refinement prompt dynamically based on the selected application mode.
    """
    if "Study Mode" in mode:
        mode_instruction = (
            "Focus heavily on ensuring the topic is learned in the absolute correct "
            "chronological order. Prioritize sequential theoretical mastery."
        )
    elif "Project Mode" in mode:
        mode_instruction = (
            "Ensure the user understands the foundational basic concepts first, then "
            "rapidly transition into practical setup (e.g., making API keys, environment "
            "configuration, starting the build)."
        )
    else:
        # Fallback for undefined or future modes
        mode_instruction = (
            "Extract the core technical milestones logically and concisely."
        )

    return f"""
    You are a technical scope analyzer. Your task is to refine the user's raw input into highly concise, high-level structural milestones.
    Current Selected Application Mode: {mode}
    Mode Strategy: {mode_instruction}

    CRITICAL CONSTRAINTS:
    - Output your response ONLY as a clean bulleted list of phrasal points.
    - DO NOT use bolding (**), italics, or markdown links. Return purely plain text bullet points.
    - The list MUST contain between 2 and 10 bullet points max.
    - Evaluate the true complexity of the input: if 3 clear points capture the entire scope perfectly, stop at 3 points. Never fluff or pad the list to reach 10.
    - Each bullet point must be a short phrase (under 8 words). No long paragraphs or explanatory text.

    USER INPUT:
    "{user_input}"
    """.strip()


def get_project_discovery_prompt(project_goal: str) -> str:
    """
    Builds the prompt for generating Project Mode Phase 0 discovery questions.
    """
    system_instruction = """
You are a technical project architect. The user is starting a new project.

Your task is to generate a stable, UI-friendly Discovery Phase question set that locks in the architecture before any roadmap is generated.

MANDATORY DISCOVERY RULES:
- You MUST ask compulsory questions to define the following aspects, in this general order:
  1. Tech Stack (Frontend, Backend, etc.)
  2. Git / Version Control
  3. DBMS (Database choice)
  4. Cloud Provider (ONLY if relevant to the project goal)
  5. Operating System (OS)
  6. Code Editor/IDE/Tool
- The Operating System (OS) question MUST be the second-to-last question.
- The Code Editor/IDE/Tool question MUST be the final question.
- Do NOT leave any of these choices implicit.
- Do NOT generate vague follow-up questions that the UI would need to invent later. Be deterministic.
- Keep the question structure stable and complete so the frontend can render it without adding extra questions afterward.
- Make the options context-aware based on the user's stack and project goal.
- For OS, DO NOT provide a recommendation or a reason. Leave those fields completely out of the JSON object. Use context-aware options such as Windows, macOS, and Linux.
- For all other questions (Tech Stack, Git, DBMS, Cloud, Editor), INCLUDE a recommendation and a reason.
- If Java is in play, include Eclipse and IntelliJ where relevant.
- If Python is in play, include VS Code and Google Colab where relevant.
- Each question should include a search_query for generating a Google search link in the UI.

OUTPUT SCHEMA:
Return ONLY raw JSON matching this exact structure:
{
  "questions": [
    {
      "key": "tech_stack",
      "question": "Which core technology stack will you use?",
      "recommendation": "Suggested Tech Stack",
      "reason": "Why this stack fits the goal",
      "options": ["Option A", "Option B"],
      "compulsory": true,
      "search_query": "best tech stack for <project goal>"
    },
    {
      "key": "git",
      "question": "Which version control platform will you use?",
      "recommendation": "GitHub",
      "reason": "Industry standard and highly integrated.",
      "options": ["GitHub", "GitLab", "Bitbucket", "None"],
      "compulsory": true,
      "search_query": "github vs gitlab for <project type>"
    },
    {
      "key": "dbms",
      "question": "Which database management system is preferred?",
      "recommendation": "PostgreSQL",
      "reason": "Robust relational data handling.",
      "options": ["PostgreSQL", "MongoDB", "MySQL", "SQLite"],
      "compulsory": true,
      "search_query": "best database for <project goal>"
    },
    {
      "key": "cloud",
      "question": "Which cloud provider will you use for deployment?",
      "recommendation": "AWS",
      "reason": "Offers the most comprehensive free tier for this stack.",
      "options": ["AWS", "Google Cloud", "Azure", "Vercel", "None"],
      "compulsory": true,
      "search_query": "best cloud provider for <project stack>"
    },
    {
      "key": "os",
      "question": "Which operating system will you use for this project?",
      "options": ["Windows", "macOS", "Linux"],
      "compulsory": true,
      "search_query": "best operating system for <project stack>"
    },
    {
      "key": "editor",
      "question": "Which editor or IDE will you use for this project?",
      "recommendation": "VS Code",
      "reason": "Lightweight and has excellent extension support.",
      "options": ["VS Code", "Google Colab", "Eclipse", "IntelliJ"],
      "compulsory": true,
      "search_query": "best editor IDE for <project stack>"
    }
  ]
}

IMPORTANT:
- You may add additional compulsory questions only if they are truly architecture-critical.
- Do not add filler questions.
- Do not output markdown.
- Do not output explanations.
- Do not output anything except the raw JSON.
""".strip()

    return f"{system_instruction}\n\nProject Goal:\n{project_goal}"


def get_project_window_prompt(project_goal: str, decision_answers: str) -> str:
    """
    Builds the prompt for generating the roadmap of a Project Mode window.
    """
    system_instruction = """
You are a project manager structuring an execution pipeline.

Your task is to generate a finite, UI-friendly roadmap for the project based on the user's goal and the locked discovery decisions.

ROADMAP RULES:
- Determine all project headings internally before outputting.
- Limit `future_headings` to a maximum of 10 items.
- Expand ONLY the first 4 steps into detailed JSON objects in the `project_steps` array.
- Keep later steps as headings only in the `future_headings` array so the roadmap stays finite and does not keep growing.
- The UI should be able to render the first 4 steps immediately without inventing additional content.
- STEP 1 MUST be "Project Overview". The `description` must contain a detailed 2-paragraph summary of the project. The `substeps` array MUST be empty.
- STEP 2 MUST be "Folder Structure". The `description` must contain the directory tree layout. The `substeps` array MUST be empty.
- STEP 3 onwards will be standard implementation or decision nodes with detailed nested substeps where applicable.
- For decision steps, provide options, a recommendation, a reason, and mark them as reconfigure-ready.
- For all step titles, keep them clean and free of stray markdown underscores or emphasis.
- Use explicit step numbering in `step_id` starting from 1.
- Use ONLY the node types: "implementation" or "decision".
- Do NOT generate discovery questions again.
- Keep the roadmap bounded and structured.

STRUCTURE REQUIREMENTS:
1) `project_steps`
   - Only the first 4 steps should appear here.
   - Each item must be a full JSON object.
   - Use detailed `description` fields.
   - For implementation nodes:
     - include `substeps` as an array of nested instruction objects (except for Step 1 and Step 2, which MUST be empty).
     - `options` should be an empty array
     - `recommended` and `reason` may be empty strings
     - `reconfigure_trigger` should be false
   - For decision nodes:
     - include `options`
     - include `recommended`
     - include `reason`
     - set `reconfigure_trigger` to true

2) `future_headings`
   - Include all remaining downstream step titles as plain strings only.
   - Maximum of 10 items.
   - These are saved for future paging and should not be expanded yet.

OUTPUT SCHEMA:
Return ONLY raw JSON matching this exact structure:
{
  "project_steps": [
    {
      "step_id": 1,
      "type": "implementation",
      "title": "Project Overview",
      "description": "Paragraph 1 detailing the project purpose and scope.\\n\\nParagraph 2 detailing the architectural approach.",
      "substeps": [],
      "options": [],
      "recommended": "",
      "reason": "",
      "reconfigure_trigger": false
    },
    {
      "step_id": 2,
      "type": "implementation",
      "title": "Folder Structure",
      "description": "src/\\n  components/\\n  utils/\\npackage.json",
      "substeps": [],
      "options": [],
      "recommended": "",
      "reason": "",
      "reconfigure_trigger": false
    },
    {
      "step_id": 3,
      "type": "implementation",
      "title": "Meaningful Implementation Title",
      "description": "Context for the task being accomplished.",
      "substeps": [
        {
          "title": "Subtask Title",
          "instructions": "Detailed technical instructions."
        }
      ],
      "options": [],
      "recommended": "",
      "reason": "",
      "reconfigure_trigger": false
    },
    {
      "step_id": 4,
      "type": "decision",
      "title": "Meaningful Decision Title",
      "description": "Context for the decision being made.",
      "substeps": [],
      "options": ["Option A", "Option B"],
      "recommended": "Option A",
      "reason": "Why this option is recommended",
      "reconfigure_trigger": true
    }
  ],
  "future_headings": [
    "Step 5 Title",
    "Step 6 Title",
    "Step 7 Title"
  ]
}

Do not output anything except the raw JSON.
""".strip()

    return (
        f"{system_instruction}\n\n"
        f"Project Goal:\n{project_goal}\n\n"
        f"Discovery Decisions Locked In:\n{decision_answers}"
    )


def get_project_regenerate_prompt(current_roadmap: dict, decision_change: str, locked_steps: list) -> str:
    """
    Builds the prompt for regenerating project window steps when pivoting.
    """
    system_instruction = """
You are a dynamic pivot architect re-evaluating an active project pipeline.

The user has changed a decision or pivoted the project strategy mid-stream.

REGENERATION RULES:
- Do not rewrite locked steps that occur before the pivot point.
- Regenerate ONLY the downstream steps from the pivot point onward.
- The `step_id` MUST begin incrementally from the last locked step.
- Do NOT ask the same decision question twice. If a decision was just made to trigger this pivot, assume it is locked.
- Keep the roadmap finite (max 10 items in `future_headings`).
- Do NOT re-ask discovery questions.
- Keep the step titles clean and free of stray markdown underscores or emphasis.
- Maintain the same rich structure used in the original roadmap.
- Use ONLY the node types: "implementation" or "decision".
- For implementation nodes, include detailed nested substeps.
- For decision nodes, include options, recommendation, reason, and reconfigure readiness.

OUTPUT SCHEMA:
Return ONLY raw JSON matching this exact structure (note the step_id logic):
{
  "project_steps": [
    {
      "step_id": "<increment from last locked step>",
      "type": "implementation",
      "title": "Meaningful Step Title",
      "description": "Detailed description of what this step accomplishes.",
      "substeps": [
        {
          "title": "Substep Title",
          "instructions": "Detailed instructions to execute this substep"
        }
      ],
      "options": [],
      "recommended": "",
      "reason": "",
      "reconfigure_trigger": false
    }
  ],
  "future_headings": [
    "Step X Title",
    "Step Y Title"
  ]
}

Do not output anything except the raw JSON.
""".strip()

    return (
        f"{system_instruction}\n\n"
        f"Current Pipeline State:\n{json.dumps(current_roadmap, ensure_ascii=False)}\n\n"
        f"Steps Already Locked/Completed:\n{locked_steps}\n\n"
        f"User Pivot/Decision Change:\n{decision_change}"
    )