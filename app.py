import streamlit as st
from utils import (
    load_saved_quizzes,
    save_quizzes,
    load_attempts,
    save_attempts,
    chunk_text_nltk,
    retrieve_relevant,
    generate_questions_from_chunks,
    score_quiz,
)

# Ensure the 'punkt' tokenizer is available

st.set_page_config(page_title="Quiz Generator", layout="wide")
st.title("📘 Quiz Generator & Attempt App")

# Sidebar
st.sidebar.header("Settings")
num_questions = st.sidebar.slider("Number of Questions", 1, 10, 5)
format_type = st.sidebar.selectbox("Format", ["mcq", "short"])
settings = {"num_questions": num_questions, "format": format_type}

mode = st.sidebar.radio("Mode", ["Generate Quiz", "Take Quiz", "View Attempts"])

def refresh_state():
    if "current_quiz" not in st.session_state:
        st.session_state["current_quiz"] = None
    if "user_answers" not in st.session_state:
        st.session_state["user_answers"] = {}
    if "retrieved_chunks" not in st.session_state:
        st.session_state["retrieved_chunks"] = []

refresh_state()

# Generate Quiz Mode
if mode == "Generate Quiz":
    st.subheader("Upload Text for Quiz Generation")
    text_input = st.text_area("Paste study material:", height=200)
    query = st.text_input("Enter a topic or keyword to focus on:")
    if st.button("Retrieve Chunks"):
        if text_input.strip() and query.strip():
            chunks = chunk_text_nltk(text_input)
            retrieved = retrieve_relevant(chunks, query, top_n=3)
            st.session_state["retrieved_chunks"] = [r["chunk"] for r in retrieved]
            st.success("Relevant chunks retrieved!")
        else:
            st.warning("Please provide both text and a query.")
    if st.session_state["retrieved_chunks"]:
        st.write("### Retrieved Chunks")
        for ch in st.session_state["retrieved_chunks"]:
            st.info(ch["text"])

    if st.button("Generate Quiz from Retrieved Chunks"):
        if st.session_state["retrieved_chunks"]:
            quiz = generate_questions_from_chunks(st.session_state["retrieved_chunks"], settings)
            quizzes = load_saved_quizzes()
            quizzes.append(quiz)
            save_quizzes(quizzes)
            st.session_state["current_quiz"] = quiz
            st.success("Quiz generated and saved!")
        else:
            st.warning("Retrieve chunks first.")
    if st.session_state["current_quiz"]:
        st.write("### Preview Quiz")
        for q in st.session_state["current_quiz"]:
            st.markdown(f"**{q['prompt']}**")
            if q.get("options"):
                st.write("Options:", q["options"])
            st.write("---")

# Take Quiz Mode
elif mode == "Take Quiz":
    quizzes = load_saved_quizzes()
    if not quizzes:
        st.info("No saved quizzes available.")
    else:
        quiz_index = st.selectbox("Select Quiz", range(len(quizzes)))
        quiz = quizzes[quiz_index]
        st.session_state["current_quiz"] = quiz
        st.write("### Answer Quiz")
        for q in quiz:
            if q.get("options"):
                st.session_state["user_answers"][q["id"]] = st.radio(
                    q["prompt"], q["options"], key=q["id"]
                )
            else:
                st.session_state["user_answers"][q["id"]] = st.text_input(
                    q["prompt"], key=q["id"]
                )

        if st.button("Submit Answers"):
            correct, total = score_quiz(quiz, st.session_state["user_answers"])
            st.success(f"Your Score: {correct}/{total}")
            attempts = load_attempts()
            attempts.append(
                {
                    "quiz_index": quiz_index,
                    "answers": st.session_state["user_answers"],
                    "score": f"{correct}/{total}",
                }
            )
            save_attempts(attempts)

# View Attempts Mode
elif mode == "View Attempts":
    attempts = load_attempts()
    if not attempts:
        st.info("No attempts recorded.")
    else:
        for i, attempt in enumerate(attempts):
            st.write(f"### Attempt {i+1}")
            st.json(attempt)
            st.write("---")