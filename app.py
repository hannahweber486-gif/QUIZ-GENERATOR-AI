import os
import json
import gradio as gr
from groq import Groq
from dotenv import load_dotenv

# Load the API key from the .env file
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "GROQ_API_KEY is missing. Add it to a .env file in the project folder."
    )

client = Groq(api_key=api_key)

# Check Groq's current model availability if this model is unavailable.
MODEL = "openai/gpt-oss-20b"


def generate_quiz(topic, difficulty, num_questions):
    if not topic or not topic.strip():
        return "Please enter a quiz topic.", ""

    prompt = f"""
Create an educational multiple-choice quiz with these settings:
- Topic: {topic.strip()}
- Difficulty: {difficulty}
- Number of questions: {int(num_questions)}

Requirements:
- Generate exactly {int(num_questions)} distinct questions.
- Each question must have exactly four options.
- Ensure there is exactly one correct answer per question.
- Include a concise explanation.
- Return valid JSON only, with no Markdown fences or extra text.

Use this JSON structure:
{{
  "title": "Quiz title",
  "questions": [
    {{
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Exact text of the correct option",
      "explanation": "Why this answer is correct"
    }}
  ]
}}
"""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You create accurate educational quizzes. "
                        "Follow the requested JSON schema exactly."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
            max_completion_tokens=4000,
        )

        content = response.choices[0].message.content or ""
        start = content.find("{")
        end = content.rfind("}") + 1

        if start < 0 or end <= start:
            return "The AI did not return valid JSON. Please try again.", ""

        quiz_data = json.loads(content[start:end])
        questions = quiz_data.get("questions", [])

        if len(questions) != int(num_questions):
            return (
                f"The AI returned {len(questions)} questions instead of "
                f"{int(num_questions)}. Please try again.",
                "",
            )

        quiz_text = f"# {quiz_data.get('title', 'Your AI-Generated Quiz')}\n\n"
        answer_text = "# Answer Key\n\n"

        for index, question in enumerate(questions, start=1):
            quiz_text += f"## Question {index}\n\n"
            quiz_text += f"{question['question']}\n\n"

            for option_index, option in enumerate(question["options"]):
                letter = chr(65 + option_index)
                quiz_text += f"- **{letter}.** {option}\n"

            quiz_text += "\n---\n\n"

            answer_text += f"### Question {index}\n"
            answer_text += f"**Correct answer:** {question['correct_answer']}\n\n"
            answer_text += f"**Explanation:** {question['explanation']}\n\n"

        return quiz_text, answer_text

    except json.JSONDecodeError:
        return "The AI returned invalid JSON. Please try again.", ""
    except Exception as error:
        return f"Something went wrong: {error}", ""


with gr.Blocks(
    theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="blue")
) as demo:
    gr.Markdown(
        """
        # 🧠 AI Quiz Generator
        Create a multiple-choice quiz on almost any learning topic.
        """
    )

    with gr.Row():
        with gr.Column():
            topic = gr.Textbox(
                label="Quiz topic",
                placeholder="For example: Biology, Python, or World Geography",
            )
            difficulty = gr.Dropdown(
                choices=["Easy", "Medium", "Hard"],
                value="Medium",
                label="Difficulty",
            )
            num_questions = gr.Slider(
                minimum=1,
                maximum=20,
                value=5,
                step=1,
                label="Number of questions",
            )
            generate_button = gr.Button("✨ Generate quiz", variant="primary")

    gr.Markdown("## 📝 Quiz")
    quiz_output = gr.Markdown()

    gr.Markdown("## ✅ Answers and explanations")
    answer_output = gr.Markdown()

    generate_button.click(
        fn=generate_quiz,
        inputs=[topic, difficulty, num_questions],
        outputs=[quiz_output, answer_output],
    )

    gr.Markdown("---\nPowered by Groq AI")


if __name__ == "__main__":
    demo.launch()
