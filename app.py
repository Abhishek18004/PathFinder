# app.py
import streamlit as st
import copy
import sys
import os
import urllib.parse
import re

# Add parent directory to path to allow importing core modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from core.llm_engine import (
    refine_goal, 
    generate_study_roadmap, 
    recalculate_roadmap,
    recalculate_roadmap_targeted,
    generate_project_discovery,
    generate_project_window,
    regenerate_project_window
)
from core.search_rag import fetch_raw_links, validate_resources
from utils.ui_styles import inject_ui_styles

st.set_page_config(page_title="PathFinder", layout="wide")
inject_ui_styles()

# --- CUSTOM CENTERED TOP BAR LOGO ---
# Adjust the middle number (e.g., from 3 to 4) to make the logo wider/bigger
topbar_col1, topbar_col2, topbar_col3 = st.columns([3, 2.5, 3]) 
with topbar_col2:
    st.image("assets/pathfinder-header-wide.png", use_container_width=True)

# Dashboard Sidebar for Logo
# 1. Create three columns inside the sidebar
left_co, cent_co, right_co = st.sidebar.columns([1, 4, 1])

# 2. Place the image strictly in the center column
with cent_co:
    st.image("assets/pathfinder-sidebar-square.png", width=120)

# Initialize state management keys early
if "navigation_mode" not in st.session_state:
    st.session_state.navigation_mode = None
if "history_stack" not in st.session_state:
    st.session_state.history_stack = []
if "messy_input" not in st.session_state:
    st.session_state.messy_input = ""
if "refined_goal" not in st.session_state:
    st.session_state.refined_goal = ""
if "goal_approved" not in st.session_state:
    st.session_state.goal_approved = False
if "roadmap_json" not in st.session_state:
    st.session_state.roadmap_json = None
if "task_checkboxes" not in st.session_state:
    st.session_state.task_checkboxes = {}
if "discovery_phase_active" not in st.session_state:
    st.session_state.discovery_phase_active = False
if "discovery_questions" not in st.session_state:
    st.session_state.discovery_questions = ""
if "discovery_answers_dict" not in st.session_state:
    st.session_state.discovery_answers_dict = {}
if "visible_steps" not in st.session_state:
    st.session_state.visible_steps = 4  # Start by showing only the first 4 steps

def merge_project_steps(old_roadmap, regenerated_roadmap, pivot_index):
    """
    Keep existing steps up to the pivot step, then append regenerated downstream steps.
    """
    if not isinstance(old_roadmap, dict) or not isinstance(regenerated_roadmap, dict):
        return regenerated_roadmap

    old_steps = old_roadmap.get("project_steps", [])
    new_steps = regenerated_roadmap.get("project_steps", [])

    if isinstance(old_steps, list) and isinstance(new_steps, list) and old_steps:
        regenerated_roadmap["project_steps"] = old_steps[:pivot_index + 1] + new_steps

    return regenerated_roadmap

def white_box(message: str):
    st.markdown(
        f"""
        <div style="
            background: #ffffff;
            color: #111111;
            border: 1px solid #dddddd;
            border-radius: 12px;
            padding: 12px 14px;
            margin: 8px 0;
        ">
            {message}
        </div>
        """,
        unsafe_allow_html=True
    )

# --- INPUT & APPROVAL FLOW ---
if not st.session_state.goal_approved:
    st.markdown("### Select Your Pathway Mode")

    mode_col1, mode_col2 = st.columns(2, gap="large")

    with mode_col1:
        if st.button("Study Mode", key="study_mode_btn", use_container_width=True):
            st.session_state.navigation_mode = "Study Mode"
            st.session_state.goal_approved = False
            st.rerun()

    with mode_col2:
        if st.button("Project Mode", key="project_mode_btn", use_container_width=True):
            st.session_state.navigation_mode = "Project Mode"
            st.session_state.goal_approved = False
            st.rerun()

    if st.session_state.navigation_mode is None:
        st.markdown("### Please select either Study Mode or Project Mode above to initialize your environment.")
        st.stop()

    col_input, col_button = st.columns([5, 1])
    
    with col_input:
        user_input = st.text_area(
            f"What { 'technical skill' if st.session_state.navigation_mode == 'Study Mode' else 'project goal' } are you looking to target?",
            value=st.session_state.messy_input,
            height=120
        )
    
    with col_button:
        if st.button("Refine Goal", use_container_width=True):
            if user_input.strip():
                with st.spinner("Analyzing and structuring your technical goals..."):
                    st.session_state.messy_input = user_input
                    st.session_state.refined_goal = refine_goal(user_input, st.session_state.navigation_mode)
            else:
                st.warning("Please enter a goal statement first.")

    if st.session_state.refined_goal:
        st.markdown("### Proposed Structured Milestones")
        st.info(st.session_state.refined_goal)
        
        if st.button("Approve & Generate Roadmap"):
            st.session_state.goal_approved = True
            if st.session_state.navigation_mode == "Study Mode":
                with st.spinner("Building interactive dynamic syllabus..."):
                    st.session_state.task_checkboxes = {}
                    st.session_state.roadmap_json = generate_study_roadmap(st.session_state.refined_goal)
                st.rerun()
            elif st.session_state.navigation_mode == "Project Mode":
                with st.spinner("Generating project discovery phase..."):
                    st.session_state.discovery_phase_active = True
                    st.session_state.discovery_questions = generate_project_discovery(st.session_state.refined_goal)
                    st.session_state.visible_steps = 4 # Reset pagination for new project
                st.rerun()

# --- ROADMAP UI & PIVOT CONTROL ---
else:
    st.sidebar.header("")
    # Added use_container_width=True here to stretch the button across the sidebar
    if st.sidebar.button("Home Page", use_container_width=True):
        st.session_state.navigation_mode = None
        st.session_state.goal_approved = False
        st.session_state.refined_goal = ""
        st.session_state.roadmap_json = None
        st.session_state.task_checkboxes = {}
        st.session_state.history_stack = []
        st.session_state.discovery_phase_active = False
        st.session_state.discovery_questions = ""
        st.session_state.discovery_answers_dict = {}
        st.session_state.visible_steps = 4
        st.rerun()

    st.markdown(f"## {st.session_state.navigation_mode}")
    
    # ----------------------------------------
    # PROJECT MODE: DISCOVERY PHASE INTERCEPT
    # ----------------------------------------
    if st.session_state.navigation_mode == "Project Mode" and st.session_state.discovery_phase_active:
        st.markdown("### Discovery Phase")
        st.info("Answer the following discovery questions to tailor your project roadmap.")
        
        # Safely parse discovery questions
        discovery_data = st.session_state.discovery_questions
        raw_questions = []
        if isinstance(discovery_data, dict) and "questions" in discovery_data:
            raw_questions = discovery_data["questions"]
        elif isinstance(discovery_data, list):
            raw_questions = discovery_data

        # Organize questions: OS and Tool/Editor go last
        os_qs = []
        tool_qs = []
        regular_qs = []

        for raw_q in raw_questions:
            q = raw_q if isinstance(raw_q, dict) else {"question": str(raw_q)}
            q_text_lower = q.get("question", "").lower()
            if re.search(r'\b(os|operating system)\b', q_text_lower):
                os_qs.append(q)
            elif re.search(r'\b(tool|editor|ide)\b', q_text_lower):
                tool_qs.append(q)
            else:
                regular_qs.append(q)

        questions_list = regular_qs + os_qs + tool_qs

        all_required_answered = True

        for idx, q in enumerate(questions_list):
            q_text = q.get("question", f"Question {idx+1}")
            question_key = str(q.get("question_id", q.get("id", idx)))
            is_os = q in os_qs

            with st.expander(f"**Question {idx+1}:** {q_text}", expanded=True):
                col1, col2 = st.columns([5, 1])
                with col1:
                    if not is_os:
                        if "recommendation" in q:
                            st.write(f"**Recommendation:** {q.get('recommendation')}")
                        if "reason" in q:
                            st.write(f"**Reason:** {q.get('reason')}")
                with col2:
                    search_query = urllib.parse.quote(f"{q_text} {' '.join(q.get('options', []))}")
                    st.markdown(f"[🔍 Google this](https://www.google.com/search?q={search_query})")

                options = q.get("options", [])
                ans_key = f"disc_ans_{question_key}"

                if options:
                    selected = st.radio("Select an option:", options, index=None, key=ans_key)
                    st.session_state.discovery_answers_dict[question_key] = selected
                    if not selected:
                        all_required_answered = False
                else:
                    entered = st.text_input("Your answer:", key=ans_key)
                    st.session_state.discovery_answers_dict[question_key] = entered
                    if not entered.strip():
                        all_required_answered = False

        discovery_remarks = st.text_area("Additional Remarks (Optional):")

        if not all_required_answered:
            white_box("Please answer all discovery questions to proceed.")

        if st.button("Generate Project Roadmap", disabled=not all_required_answered):
            # Combine the structured answers and remarks into a payload
            combined_answers = {
                "structured_answers": st.session_state.discovery_answers_dict,
                "additional_remarks": discovery_remarks
            }
            with st.spinner("Building project architecture..."):
                st.session_state.roadmap_json = generate_project_window(
                    st.session_state.refined_goal, 
                    str(combined_answers)
                )
                st.session_state.discovery_phase_active = False
            st.rerun()

    elif st.session_state.roadmap_json:
        # ----------------------------------------
        # STUDY MODE RENDERING PIPELINE
        # ----------------------------------------
        if st.session_state.navigation_mode == "Study Mode":
            roadmap_data = st.session_state.roadmap_json

            if not isinstance(roadmap_data, dict) or "curriculum" not in roadmap_data:
                st.error("Error loading study roadmap schema.")
                st.stop()

            modules = roadmap_data.get("curriculum", [])
            if not isinstance(modules, list):
                modules = []

            default_subtopics = ["Read official documentation", "Complete implementation exercise"]

            # Calculate Percentage Progress based on Level 2 subtopic checkboxes
            total_subtopics = 0
            completed_subtopics = 0

            for m_idx, m in enumerate(modules):
                if not isinstance(m, dict):
                    continue

                module_id = str(m.get("module_id", f"module_{m_idx + 1}"))
                action_items = m.get("action_items", [])
                if not isinstance(action_items, list):
                    action_items = []

                for task_idx, task in enumerate(action_items):
                    if not isinstance(task, dict):
                        continue

                    task_id_raw = str(task.get("id", f"task_{task_idx + 1}"))
                    subtopics = task.get("sub_steps", default_subtopics)
                    if not isinstance(subtopics, list) or not subtopics:
                        subtopics = default_subtopics

                    for idx in range(len(subtopics)):
                        total_subtopics += 1
                        subtopic_key = f"{module_id}_{task_id_raw}_sub_{idx}"
                        if st.session_state.task_checkboxes.get(subtopic_key, False):
                            completed_subtopics += 1

            if total_subtopics > 0:
                progress_pct = completed_subtopics / total_subtopics
                st.progress(progress_pct, text=f"Overall Completion: {int(progress_pct * 100)}%")

                if progress_pct >= 1:
                    st.markdown(
                        """
                        <div class="study-finished-box" style="color: black;">
                            100% Finished
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    st.balloons()

            task_counter = 1
            prefix_word = "Part"

            for m_idx, m in enumerate(modules):
                if not isinstance(m, dict):
                    continue

                module_id = str(m.get("module_id", f"module_{m_idx + 1}"))
                action_items = m.get("action_items", [])
                if not isinstance(action_items, list):
                    action_items = []

                for task_idx, task in enumerate(action_items):
                    if not isinstance(task, dict):
                        continue

                    task_id_raw = str(task.get("id", f"task_{task_idx + 1}"))
                    task_id = f"{module_id}_{task_id_raw}"
                    subtopics = task.get("sub_steps", default_subtopics)
                    if not isinstance(subtopics, list) or not subtopics:
                        subtopics = default_subtopics

                    all_inner_checked = True
                    for idx in range(len(subtopics)):
                        if not st.session_state.task_checkboxes.get(f"{task_id}_sub_{idx}", False):
                            all_inner_checked = False
                            break

                    if len(subtopics) > 0:
                        st.session_state.task_checkboxes[task_id] = all_inner_checked

                    task_description = str(task.get("description", f"Task {task_counter}"))
                    expander_title = f"**{prefix_word} {task_counter}:** {task_description}"
                    with st.expander(expander_title, expanded=False):

                        st.markdown("<br>", unsafe_allow_html=True)

                        for idx, subtopic in enumerate(subtopics):
                            subtopic_text = str(subtopic)
                            subtopic_key = f"{task_id}_sub_{idx}"

                            sub_col1, sub_col2 = st.columns([1, 19])
                            with sub_col1:
                                current_inner_val = st.session_state.task_checkboxes.get(subtopic_key, False)
                                inner_clicked = st.checkbox("", value=current_inner_val, key=f"cb_{subtopic_key}")
                                if inner_clicked != current_inner_val:
                                    st.session_state.task_checkboxes[subtopic_key] = inner_clicked
                                    st.rerun()

                            with sub_col2:
                                with st.expander(subtopic_text, expanded=False):
                                    search_keywords = m.get("search_keywords", [])
                                    if not isinstance(search_keywords, list):
                                        search_keywords = []

                                    if search_keywords:
                                        resource_key = f"resources_{subtopic_key}"
                                        attempt_key = f"attempt_{resource_key}"

                                        if resource_key not in st.session_state:
                                            if attempt_key not in st.session_state:
                                                with st.spinner(f"Fetching study materials for {subtopic_text}..."):
                                                    query_keywords = search_keywords + [subtopic_text]
                                                    raw_results = fetch_raw_links(query_keywords)

                                                    validated_links = validate_resources(raw_results, subtopic_text)

                                                    if not validated_links:
                                                        raw_results = fetch_raw_links([subtopic_text])
                                                        validated_links = validate_resources(raw_results, subtopic_text)

                                                    st.session_state[attempt_key] = True

                                                    if validated_links:
                                                        st.session_state[resource_key] = validated_links
                                                    st.rerun()
                                            else:
                                                st.write("*No specific resources found for this subtopic.*")
                                                if st.button("Retry Search", key=f"retry_{resource_key}"):
                                                    del st.session_state[attempt_key]
                                                    st.rerun()
                                        else:
                                            links = st.session_state[resource_key]
                                            for link in links:
                                                url = link.get('url', '#')
                                                title = link.get('title', 'Resource')

                                                source_type = "YouTube Video" if "youtube.com" in url.lower() or "youtu.be" in url.lower() else "Website"

                                                st.markdown(f"- {title} ({source_type}) - [Link]({url})")

                    task_counter += 1

        # ----------------------------------------
        # PROJECT MODE RENDERING PIPELINE
        # ----------------------------------------
        elif st.session_state.navigation_mode == "Project Mode" and "project_steps" in st.session_state.roadmap_json:
            project_steps = st.session_state.roadmap_json["project_steps"]
            
            # --- TOP NAVIGATION & UNDO CONTROLS ---
            nav_col1, nav_spacer, nav_col2 = st.columns([1, 6, 1])
            with nav_col1:
                if st.button("Back to Discovery", help="Return to discovery phase without losing inputs"):
                    st.session_state.roadmap_json = None
                    st.session_state.discovery_phase_active = True
                    st.rerun()
                    
            with nav_col2:
                # Global Undo Pivot Control
                if len(st.session_state.history_stack) > 0:
                    if st.button("Undo Last Edit", type="primary"):
                        previous_state = st.session_state.history_stack.pop()
                        st.session_state.roadmap_json = previous_state["roadmap"]
                        st.session_state.task_checkboxes = previous_state["checkboxes"]
                        st.session_state.visible_steps = previous_state.get("visible_steps", 4)
                        st.rerun()
            
            # Paging setup
            visible_steps_list = project_steps[:st.session_state.visible_steps]
            
            for step_idx, step in enumerate(visible_steps_list):
                step_type = step.get("type", "node")
                step_id = str(step.get("step_id", step_idx + 1))
                step_uid = f"{step_idx}_{step_id}"

                step_title = step.get("title", "Action Step").replace('_', '')
                step_description = step.get("description", "").replace('_', '')
                
                # Explicit step numbering global to the roadmap
                if step_type == "decision":
                    expander_title = f"❓ **Step {step_idx + 1}: {step_title}**"
                else:
                    expander_title = f"**Step {step_idx + 1}: {step_title}**"
                
                with st.expander(expander_title, expanded=False):
                    
                    if step_type == "implementation":
                        if step_idx == 0 or step_title.lower() == "project overview":
                            st.markdown(f"### {step_title}")
                            st.markdown(step_description.replace('\\n', '\n'))
                            
                        elif step_idx == 1 or step_title.lower() == "folder structure":
                            formatted_description = step_description.replace('\\n', '\n')
                            
                            st.markdown(f"### {step_title}")
                            st.code(formatted_description, language="text")
                            st.markdown("**AI Helper Prompt (Copy to use with your preferred LLM):**")
                            st.code(
                                f"Please help me implement the initial setup and the following folder structure.\n\nHere is the layout:\n{formatted_description}",
                                language="markdown"
                            )

                            
                        else:
                            st.markdown(f"*{step_description}*")
                            
                            substeps = step.get("substeps", [])
                            for sub_idx, sub in enumerate(substeps):
                                # Level 2: Substep expanders
                                sub_title = sub.get("title", f"Substep {sub_idx+1}").replace('_', '')
                                
                                with st.expander(f"{sub_title}", expanded=False):
                                    # Level 3: Pointwise detailed markdown
                                    st.markdown(sub.get("instructions", "No instructions available."))
                                    
                                    # Code-prompt helper block
                                    st.markdown("**AI Helper Prompt (Copy to use with your preferred LLM):**")
                                    st.code(f"Please help me implement the following step for my project: '{sub_title}'. \n\nHere are the specific requirements and constraints I need to follow:\n{sub.get('instructions', '')}", language="markdown")

                        # Contextual per-step reconfiguration control
                        reconf_toggle_key = f"toggle_reconf_{step_uid}"
                        if reconf_toggle_key not in st.session_state:
                            st.session_state[reconf_toggle_key] = False

                        col_action_btn, col_action_inp, col_action_submit = st.columns([1.5, 3, 1.5])

                        with col_action_btn:
                            if st.button("Suggest a Change", key=f"btn_reconf_{step_uid}"):
                                st.session_state[reconf_toggle_key] = not st.session_state[reconf_toggle_key]
                                st.rerun()

                        if st.session_state[reconf_toggle_key]:
                            with col_action_inp:
                                pivot_request = st.text_input(
                                    "Modification request:",
                                    placeholder="E.g. Change database to PostgreSQL",
                                    key=f"input_reconf_{step_uid}",
                                    label_visibility="collapsed"
                                )
                            with col_action_submit:
                                if st.button("Reconfigure", key=f"submit_reconf_{step_uid}"):
                                    if pivot_request.strip():
                                        checkpoint = {
                                            "roadmap": copy.deepcopy(st.session_state.roadmap_json),
                                            "checkboxes": copy.deepcopy(st.session_state.task_checkboxes),
                                            "visible_steps": st.session_state.visible_steps
                                        }
                                        st.session_state.history_stack.append(checkpoint)

                                        with st.spinner(f"Pivoting project architecture from Step {step_idx + 1}."):
                                            old_roadmap = copy.deepcopy(st.session_state.roadmap_json)
                                            regenerated = regenerate_project_window(
                                                old_roadmap,
                                                f"At Step {step_idx + 1} ({step_title}): {pivot_request}",
                                                []
                                            )
                                            st.session_state.roadmap_json = merge_project_steps(
                                                old_roadmap,
                                                regenerated,
                                                step_idx
                                            )

                                        st.session_state[reconf_toggle_key] = False
                                        st.rerun()
                                    else:
                                        st.warning("Enter a change request first.")

                    elif step_type == "decision":
                        st.markdown('<div class="decision-box">', unsafe_allow_html=True)
                        st.markdown(f"**{step_description or 'Make a decision for this node.'}**")

                        # Keep this stable across reruns so the chosen state survives refreshes.
                        dec_state_key = f"decision_made_{step_id}"

                        if dec_state_key in st.session_state:
                            selected_choice = st.session_state[dec_state_key]["choice"]
                            choice_reason = st.session_state[dec_state_key]["reason"]

                            white_box(f"<strong>User chose:</strong> {selected_choice}")

                            st.markdown("##### Change Decision")
                            options = step.get("options", [])
                            if options:
                                default_idx = options.index(selected_choice) if selected_choice in options else 0
                                updated_choice = st.radio(
                                    "Available Options:",
                                    options,
                                    key=f"dec_change_opt_{step_uid}",
                                    index=default_idx
                                )
                            else:
                                updated_choice = selected_choice

                            updated_reason = st.text_input(
                                "Reason for your change (Optional):",
                                value=choice_reason or "",
                                key=f"dec_change_rem_{step_uid}"
                            )

                            if st.button("Change Decision & Regenerate", key=f"change_dec_{step_uid}"):
                                checkpoint = {
                                    "roadmap": copy.deepcopy(st.session_state.roadmap_json),
                                    "checkboxes": copy.deepcopy(st.session_state.task_checkboxes),
                                    "visible_steps": st.session_state.visible_steps
                                }
                                st.session_state.history_stack.append(checkpoint)

                                pivot_text = f"User changed the decision to: {updated_choice}."
                                if updated_reason:
                                    pivot_text += f" Context/Reason: {updated_reason}"

                                with st.spinner("Reconfiguring downstream steps based on your decision..."):
                                    old_roadmap = copy.deepcopy(st.session_state.roadmap_json)
                                    regenerated = regenerate_project_window(
                                        old_roadmap,
                                        f"At Step {step_idx + 1} ({step_title}): {pivot_text}",
                                        []
                                    )
                                    
                                    # Prevent duplicate step insertion by popping the regenerated decision node
                                    if regenerated.get("project_steps") and len(regenerated["project_steps"]) > 0:
                                        first_step_title = regenerated["project_steps"][0].get("title", "").replace('_', '')
                                        if regenerated["project_steps"][0].get("type") == "decision" or first_step_title == step_title:
                                            regenerated["project_steps"].pop(0)

                                    st.session_state.roadmap_json = merge_project_steps(
                                        old_roadmap,
                                        regenerated,
                                        step_idx
                                    )

                                st.session_state[dec_state_key] = {
                                    "choice": updated_choice,
                                    "reason": updated_reason
                                }
                                st.rerun()
                        else:
                            if "recommended" in step:
                                st.markdown(f"**Recommended:** {step.get('recommended')}")
                            if "reason" in step:
                                st.markdown(f"**Reason:** {step.get('reason')}")

                            options = step.get("options", [])
                            if options:
                                choice = st.radio("Available Options:", options, key=f"dec_opt_{step_uid}", index=0)
                            else:
                                choice = "Proceed"

                            reason_input = st.text_input(
                                "Reason for your choice (Optional):",
                                key=f"dec_rem_{step_uid}"
                            )

                            if st.button("Confirm Decision", key=f"confirm_dec_{step_uid}"):
                                st.session_state[dec_state_key] = {
                                    "choice": choice,
                                    "reason": reason_input
                                }

                                checkpoint = {
                                    "roadmap": copy.deepcopy(st.session_state.roadmap_json),
                                    "checkboxes": copy.deepcopy(st.session_state.task_checkboxes),
                                    "visible_steps": st.session_state.visible_steps
                                }
                                st.session_state.history_stack.append(checkpoint)

                                pivot_text = f"User selected option: {choice}."
                                if reason_input:
                                    pivot_text += f" Context/Reason: {reason_input}"

                                with st.spinner("Reconfiguring downstream steps based on your decision..."):
                                    old_roadmap = copy.deepcopy(st.session_state.roadmap_json)
                                    regenerated = regenerate_project_window(
                                        old_roadmap,
                                        f"At Step {step_idx + 1} ({step_title}): {pivot_text}",
                                        []
                                    )
                                    
                                    # Prevent duplicate step insertion by popping the regenerated decision node
                                    if regenerated.get("project_steps") and len(regenerated["project_steps"]) > 0:
                                        first_step_title = regenerated["project_steps"][0].get("title", "").replace('_', '')
                                        if regenerated["project_steps"][0].get("type") == "decision" or first_step_title == step_title:
                                            regenerated["project_steps"].pop(0)

                                    st.session_state.roadmap_json = merge_project_steps(
                                        old_roadmap,
                                        regenerated,
                                        step_idx
                                    )

                                st.rerun()

                        st.markdown("</div>", unsafe_allow_html=True)

            # End-of-roadmap indicator
            if st.session_state.visible_steps >= len(project_steps):
                st.markdown(
                    """
                    <div style="
                        border: 2px solid #666;
                        border-radius: 12px;
                        padding: 16px 20px;
                        margin-top: 16px;
                        text-align: center;
                        font-weight: 700;
                        font-size: 1.1rem;
                        background: rgba(128, 128, 128, 0.08);
                    ">
                        End Of Steps
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                    
            # Paging Control
            if st.session_state.visible_steps < len(project_steps):
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(
                    """
                    <style>
                    .sparkle-button button {
                        --active: 0;
                        background: radial-gradient(40% 50% at center 100%, hsl(270 calc(var(--active) * 97%) 72% / var(--active)), transparent),
                                    radial-gradient(80% 100% at center 120%, hsl(260 calc(var(--active) * 97%) 70% / var(--active)), transparent),
                                    hsl(260 calc(var(--active) * 97%) calc((var(--active) * 44%) + 12%));
                        font-size: 1.2rem;
                        font-weight: 500;
                        border: 0;
                        cursor: pointer;
                        padding: 1em 1em;
                        border-radius: 100px;
                        transition: .3s;
                    }
                    </style>
                    """,
                    unsafe_allow_html=True
                )

                if st.button("Load Next Steps", use_container_width=True, key="load_more_steps"):
                    st.session_state.visible_steps += 4
                    st.rerun()

        else:
            st.error("Error loading roadmap schema.")
    else:
        st.error("Error loading roadmap schema.")