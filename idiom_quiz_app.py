import streamlit as st
from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv
import sqlite3
import datetime
import random

load_dotenv()

class MultipleChoiceQuestion(BaseModel):
    question: str
    options: list[str]
    correct_answer: str
    explanation: str
    story: str

class ReverseIdiomQuestion(BaseModel):
    question: str
    idiom_options: list[str]
    correct_idiom: str
    explanation: str
    story: str

client = OpenAI()

def init_database():
    conn = sqlite3.connect('idiom_quiz.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS quiz_history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  question TEXT,
                  correct_answer TEXT,
                  user_answer TEXT,
                  is_correct BOOLEAN,
                  quiz_type TEXT,
                  timestamp DATETIME,
                  explanation TEXT,
                  story TEXT)''')
    conn.commit()
    conn.close()

def save_quiz_result(question, correct_answer, user_answer, quiz_type, explanation, story):
    conn = sqlite3.connect('idiom_quiz.db')
    c = conn.cursor()
    is_correct = user_answer == correct_answer
    c.execute('''INSERT INTO quiz_history 
                 (question, correct_answer, user_answer, is_correct, quiz_type, timestamp, explanation, story)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (question, correct_answer, user_answer, is_correct, quiz_type, datetime.datetime.now(), explanation, story))
    conn.commit()
    conn.close()

def get_practice_questions():
    conn = sqlite3.connect('idiom_quiz.db')
    c = conn.cursor()
    c.execute('''SELECT question, correct_answer, explanation, story, 
                        SUM(CASE WHEN is_correct = 0 THEN 1 ELSE 0 END) as wrong_count,
                        COUNT(*) as total_attempts
                 FROM quiz_history 
                 GROUP BY question, correct_answer 
                 HAVING total_attempts > 0
                 ORDER BY wrong_count DESC, total_attempts ASC''')
    results = c.fetchall()
    conn.close()
    return results

init_database()

st.title("🎯 English Idiom Quiz Generator 📚")

tab1, tab2, tab3, tab4 = st.tabs(["✏️ Custom Idiom", "🎲 Random Idiom", "🔄 Reverse Lookup", "📝 Practice Mode"])

with tab1:
    st.write("💭 Enter an English idiom and get a multiple choice question about its meaning!")
    
    idiom = st.text_input("🗨️ Enter an English idiom:", placeholder="e.g., 'Break a leg'")

    if st.button("🚀 Generate Quiz", key="custom_generate") and idiom:
        with st.spinner("Generating quiz question..."):
            try:
                response = client.responses.parse(
                    model="gpt-4.1-mini",
                    input=[
                        {"role": "system", "content": "Create a multiple choice question about the meaning of the given English idiom. Provide 4 options where only one is correct. Include an explanation of the correct answer and a short story (5 sentences) that illustrates how the idiom is used in context."},
                        {"role": "user", "content": f"Create a quiz question for this idiom: '{idiom}'"}
                    ],
                    temperature=0.7,
                    text_format=MultipleChoiceQuestion,
                )
                
                st.session_state.custom_quiz = response.output_parsed
                st.session_state.custom_show_result = False
                    
            except Exception as e:
                st.error(f"Error generating quiz: {str(e)}")

    if "custom_quiz" in st.session_state:
        quiz = st.session_state.custom_quiz
        
        st.subheader("❓ Quiz Question:")
        st.write(quiz.question)
        
        user_answer = st.radio("🤔 Select your answer:", quiz.options, key="custom_quiz_answer")
        
        if st.button("✅ Check Answer", key="custom_check"):
            st.session_state.custom_show_result = True
            st.session_state.custom_user_answer = user_answer
        
        if st.session_state.get("custom_show_result", False):
            if st.session_state.custom_user_answer == quiz.correct_answer:
                st.success("🎉 Correct!")
            else:
                st.error(f"❌ Incorrect. The correct answer is: {quiz.correct_answer}")
            
            save_quiz_result(quiz.question, quiz.correct_answer, st.session_state.custom_user_answer, 
                           "custom", quiz.explanation, quiz.story)
            
            st.info(f"💡 Explanation: {quiz.explanation}")
            st.write("**📖 Story Example:**")
            st.write(quiz.story)

with tab2:
    st.write("🎲 Get a quiz for a randomly generated English idiom!")
    
    if st.button("🎯 Generate Random Idiom Quiz", key="random_generate"):
        with st.spinner("Generating random idiom quiz..."):
            try:
                response = client.responses.parse(
                    model="gpt-4.1-mini",
                    input=[
                        {"role": "system", "content": "Generate a random English idiom and create a multiple choice question about its meaning. Choose from a wide variety of idioms, not just common ones. Provide 4 options where only one is correct. Include an explanation of the correct answer and a short story (5 sentences) that illustrates how the idiom is used in context."},
                        {"role": "user", "content": f"Generate a completely random English idiom (avoid 'bite the bullet') and create a quiz question for it. Pick something unique and different each time."}
                    ],
                    temperature=0.9,
                    top_p=0.9,
                    text_format=MultipleChoiceQuestion,
                )
                
                st.session_state.random_quiz = response.output_parsed
                st.session_state.random_show_result = False
                    
            except Exception as e:
                st.error(f"Error generating quiz: {str(e)}")

    if "random_quiz" in st.session_state:
        quiz = st.session_state.random_quiz
        
        st.subheader("❓ Quiz Question:")
        st.write(quiz.question)
        
        user_answer = st.radio("🤔 Select your answer:", quiz.options, key="random_quiz_answer")
        
        if st.button("✅ Check Answer", key="random_check"):
            st.session_state.random_show_result = True
            st.session_state.random_user_answer = user_answer
        
        if st.session_state.get("random_show_result", False):
            if st.session_state.random_user_answer == quiz.correct_answer:
                st.success("🎉 Correct!")
            else:
                st.error(f"❌ Incorrect. The correct answer is: {quiz.correct_answer}")
            
            save_quiz_result(quiz.question, quiz.correct_answer, st.session_state.random_user_answer, 
                           "random", quiz.explanation, quiz.story)
            
            st.info(f"💡 Explanation: {quiz.explanation}")
            st.write("**📖 Story Example:**")
            st.write(quiz.story)

with tab3:
    st.write("🔄 Enter a phrase describing what an idiom means, and choose the correct idiom!")
    
    phrase = st.text_input("💬 Enter a phrase that describes an idiom's meaning:", placeholder="e.g., 'to wish someone good luck'")

    if st.button("🔍 Generate Reverse Quiz", key="reverse_generate") and phrase:
        with st.spinner("Generating reverse quiz question..."):
            try:
                response = client.responses.parse(
                    model="gpt-4.1-mini",
                    input=[
                        {"role": "system", "content": "Based on the given phrase that describes an idiom's meaning, create a multiple choice question with 4 English idioms as options where only one correctly matches the meaning. Include an explanation of why the correct idiom matches and a short story (5 sentences) that illustrates how the correct idiom is used in context."},
                        {"role": "user", "content": f"Create a reverse idiom quiz for this meaning: '{phrase}'"}
                    ],
                    temperature=0.7,
                    text_format=ReverseIdiomQuestion,
                )
                
                st.session_state.reverse_quiz = response.output_parsed
                st.session_state.reverse_show_result = False
                    
            except Exception as e:
                st.error(f"Error generating quiz: {str(e)}")

    if "reverse_quiz" in st.session_state:
        quiz = st.session_state.reverse_quiz
        
        st.subheader("❓ Quiz Question:")
        st.write(quiz.question)
        
        user_answer = st.radio("🎯 Select the correct idiom:", quiz.idiom_options, key="reverse_quiz_answer")
        
        if st.button("✅ Check Answer", key="reverse_check"):
            st.session_state.reverse_show_result = True
            st.session_state.reverse_user_answer = user_answer
        
        if st.session_state.get("reverse_show_result", False):
            if st.session_state.reverse_user_answer == quiz.correct_idiom:
                st.success("🎉 Correct!")
            else:
                st.error(f"❌ Incorrect. The correct answer is: {quiz.correct_idiom}")
            
            save_quiz_result(quiz.question, quiz.correct_idiom, st.session_state.reverse_user_answer, 
                           "reverse", quiz.explanation, quiz.story)
            
            st.info(f"💡 Explanation: {quiz.explanation}")
            st.write("**📖 Story Example:**")
            st.write(quiz.story)

with tab4:
    st.write("📝 Practice with questions you've answered before, with focus on incorrect ones!")
    
    practice_questions = get_practice_questions()
    
    if not practice_questions:
        st.info("🎯 No practice questions available yet. Try answering some questions in the other tabs first!")
    else:
        if st.button("🔄 Get Practice Question", key="practice_generate"):
            # Weight selection towards questions with more wrong answers
            weights = []
            for _, _, _, _, wrong_count, total_attempts in practice_questions:
                # Weight = (wrong_count * 2) + 1, so questions with more wrong answers are more likely
                weight = (wrong_count * 2) + 1
                weights.append(weight)
            
            # Randomly select based on weights
            selected_question = random.choices(practice_questions, weights=weights, k=1)[0]
            
            # Create options from stored data and add some random wrong options
            question_text, correct_answer, explanation, story, _, _ = selected_question
            
            # For practice mode, we'll create simple options
            st.session_state.practice_question = {
                'question': question_text,
                'correct_answer': correct_answer,
                'explanation': explanation,
                'story': story,
                'options': [correct_answer]  # We'll need to generate more options
            }
            st.session_state.practice_show_result = False
        
        if "practice_question" in st.session_state:
            pq = st.session_state.practice_question
            
            st.subheader("❓ Practice Question:")
            st.write(pq['question'])
            
            # For now, just show the correct answer as the only option
            st.write(f"🎯 The correct answer was: {pq['correct_answer']}")
            
            if st.button("📚 Show Explanation", key="practice_explain"):
                st.info(f"💡 Explanation: {pq['explanation']}")
                st.write("**📖 Story Example:**")
                st.write(pq['story'])