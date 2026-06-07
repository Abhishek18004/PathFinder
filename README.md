# PathFinder – AI Dynamic Roadmap Generator

**PathFinder** is an AI-driven technical learning assistant that turns a messy goal into a structured, interactive roadmap. It supports two modes: **Study Mode**, which builds a syllabus-like learning path with curated resources, and **Project Mode**, which acts like a technical mentor by generating step-by-step implementation guidance with dynamic pivots when project choices change.

## Features

* **Two Learning Modes**

  * **Study Mode**: builds a structured curriculum for technical learning
  * **Project Mode**: generates step-by-step project execution guidance

* **Goal Refinement**

  * Converts unstructured user input into concise, high-level milestones
  * Helps users clarify what they want before generating a roadmap

* **Discovery Phase for Project Mode**

  * Collects important architecture decisions early
  * Covers tech stack, Git/version control, DBMS, cloud, OS, and editor/tool choices when relevant

* **AI-Powered Roadmap Generation**

  * Produces structured JSON roadmaps for both modes
  * Supports expandable UI sections for clean navigation

* **Context-Aware Resource Retrieval**

  * Uses search and validation logic to fetch helpful learning resources
  * Filters results to reduce irrelevant links

* **Dynamic Pivoting in Project Mode**

  * Recalculates downstream steps when the user changes a decision mid-project
  * Keeps the roadmap flexible without losing structure

* **Progress Tracking**

  * Study Mode includes checkboxes and completion progress
  * Displays completion feedback when learning tasks are finished

* **Custom UI Styling**

  * Supports centered logos, themed buttons, styled dropdowns, and cleaner layout control
  * Uses separate CSS helpers for easier customization

## Tech Stack

* **Frontend**: Streamlit
* **Backend**: Python
* **AI Services**: Google Gemini API
* **Search / Resource Retrieval**: Tavily API
* **Utilities**: JSON prompting, roadmap parsing, Streamlit session state, custom CSS styling

## Getting Started

```bash
# 1. Clone the repository
cd PathFinder

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the Streamlit app
streamlit run app.py
```

## Screenshots

1. **Home Page** – initial screen before doing anything.
   ![Home Page](screenshots/homepage.png)

2. **After writing prompt** – mode selection and initial goal input.
   ![After writing prompt](screenshots/homepage_Prompt.png)

3. **Study Mode** – structured roadmap with expandable learning tasks.
   ![Study Mode](screenshots/study_mode.png)

5. **Study Completion State** – progress feedback when study Mode reaches 100%.
   ![S Completion State](screenshots/S_completion.png)

3. **Project Mode Discovery** – decision questions used to lock in the project setup.
   ![Discovery Phase](screenshots/discovery_phase.png)

4. **Project Mode Roadmap** – step-by-step project execution view.
   ![Project Mode](screenshots/project_mode.png)

5. **Project Completion State** – progress feedback when project Mode reaches 100%.
   ![P Completion State](screenshots/P_completion.png)

## Project Structure

```bash
PathFinder/
├── .gitignore
├── requirements.txt
├── README.md
├── app.py                 # Main Streamlit UI layout and state management
├── assets/                # Logos and visual assets
├── core/
│   ├── __init__.py
│   ├── llm_engine.py      # Gemini API configuration and JSON prompting
│   └── search_rag.py      # Tavily API calls and metadata validation pipeline
└── utils/
    ├── __init__.py
    ├── llm_prompts.py     # Prompt templates for Study Mode and Project Mode
    ├── ui_styles.py       # Shared UI styling and theme customization
    └── configurations.py  # API keys and environment setup
```

## Getting Started

### 1. Install Requirements

```bash
pip install -r requirements.txt
```

### 2. Add API Keys

Create your configuration file in `utils/configurations.py` and add:

```python
GEMINI_API_KEY = "your-gemini-api-key"
TAVILY_API_KEY = "your-tavily-api-key"
```

### 3. Run the Application

```bash
streamlit run app.py
```

### 4. Basic Use

```bash
# Start the app
streamlit run app.py

# Then choose one of the two modes:
# - Study Mode
# - Project Mode
```

## Future Work

* Add export to `.pdf` support
* Add collapse-all and expand-all controls
* Add better completion animations for Study Mode and Project Mode
* Improve resource ranking and filtering
* Add save/load support for roadmap history
* Add chat-style follow-up memory for project pivots
* Add more customizable themes and UI presets

## Made by Abhishek Karthik