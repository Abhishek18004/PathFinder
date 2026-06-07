import streamlit as st


def inject_ui_styles():
    st.markdown(
        """
        <style>
        :root {
            --pf-primary: #a0632b;
            --pf-secondary: #ffe2a2;
            --pf-accent: #8B6B4A;
        }

        /* ========================================= */
        /* REDUCE PAGE PADDING (TOP & BOTTOM SPACE)  */
        /* ========================================= */
        div.block-container {
            padding-top: 0rem !important;
            padding-bottom: -1rem !important;
        }

        /* Pulls the main title closer to the logo */
        .stApp > header {
            display: none !important;
        }
        /* ========================================= */

        /* Normal text, paragraphs, and lists */
        .stMarkdown p,
        .stMarkdown li,
        .stText {
            font-size: 1.2rem !important;
        }

        /* Headers */
        .stMarkdown h1 {
            font-size: 2.8rem !important;
            margin-top: -10px !important;
        }
        .stMarkdown h2 {
            font-size: 2.2rem !important;
        }
        .stMarkdown h3 {
            font-size: 1.6rem !important;
        }

        .stRadio > label {
            font-size: 1.8rem !important;
            font-weight: 600;
        }

        /* Info / alert blocks */
        div[data-testid="stAlert"] {
            background-color: var(--pf-primary) !important;
        }
        div[data-testid="stAlert"] p,
        div[data-testid="stAlert"] span,
        div[data-testid="stAlert"] div,
        div[data-testid="stAlert"] {
            color: #ffffff !important;
        }
        div[data-testid="stAlert"] svg {
            fill: #ffffff !important;
        }

        /* Buttons */
        div[data-testid="stButton"] > button {
            background-color: #ffffff !important;
            border: none !important;
            padding: 0.85rem 1.5rem !important;
            margin-top: 28px;
        }

        div[data-testid="stButton"] > button p,
        div[data-testid="stButton"] > button * {
            color: #000000 !important;
            font-weight: 900 !important;
            font-size: 1.2rem !important;
        }

        div[data-testid="stButton"] > button:hover {
            background-color: #f0f0f0 !important;
        }

        /* Home page / primary brown buttons */
        div[data-testid="stButton"] > button {
            background-color: var(--pf-primary) !important;
            border: 2px solid var(--pf-primary) !important;
        }

        div[data-testid="stButton"] > button:hover,
        div[data-testid="stButton"] > button:active,
        div[data-testid="stButton"] > button:focus {
            background-color: var(--pf-primary) !important;
            border: 2px solid var(--pf-primary) !important;
        }

        div[data-testid="stButton"] > button,
        div[data-testid="stButton"] > button *,
        div[data-testid="stButton"] > button p {
            color: #ffffff !important;
        }

        /* Sidebar buttons */
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
            background-color: #000000 !important;
            margin-top: 10px !important;
            border: none !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button p,
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button * {
            color: #ffffff !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
            background-color: #333333 !important;
        }

        /* Balloons */
        div[data-testid="stBalloons"] {
            filter: grayscale(100%) sepia(80%) brightness(130%) contrast(80%) !important;
        }

        .decision-box {
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin-bottom: 10px;
        }

        .discovery-card {
            padding: 10px 0;
        }

        .study-finished-box {
            margin-top: 24px;
            padding: 18px;
            border-radius: 16px;
            background: #f8fbff;
            font-weight: 700;
            text-align: center;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
        }

        /* Checkboxes */
        div[data-testid="stCheckbox"] {
            margin-top: 2px;
        }

        div[data-testid="stCheckbox"] label {
            padding: 0 !important;
        }

        div[data-testid="stCheckbox"] input[type="checkbox"] {
            width: 25px;
            height: 25px;
            accent-color: var(--pf-secondary) !important;
        }

        /* Select / dropdowns */
        div[data-baseweb="select"] > div {
            background-color: var(--pf-primary) !important;
        }

        div[role="listbox"] {
            background-color: var(--pf-primary) !important;
        }

        div[role="listbox"] li {
            background-color: var(--pf-primary) !important;
        }

        div[data-baseweb="select"] span,
        div[role="listbox"] li {
            color: #ffffff !important;
        }

        /* Text area label size */
        div[data-testid="stTextArea"] label p {
            font-size: 1.5rem !important;
            font-weight: 700 !important;
        }

        /* Bigger Study Mode dropdown titles */
        [data-testid="stExpander"] summary {
            font-size: 1.35rem !important;
            font-weight: 700 !important;
        }

        /* Radio buttons */
        div[role="radiogroup"] label {
            color: #ffffff !important;
        }

        div[role="radiogroup"] input[type="radio"] {
            accent-color: var(--pf-secondary) !important;
        }

        /* Progress bar */
        [data-testid="stProgressBar"] > div > div {
            background-color: var(--pf-secondary) !important;
        }

        /* Home page buttons are just normal Streamlit buttons now.
           The old invalid CSS comment and unreliable scoping were removed. */
        </style>
        """,
        unsafe_allow_html=True,
    )