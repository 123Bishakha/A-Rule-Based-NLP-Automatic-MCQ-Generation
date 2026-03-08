# Install in terminal one by one
# pip install flask-bootstrap
# pip install flask
# pip install spacy
# pip install PyPDF2

from flask import Flask, render_template, request,make_response
from flask_bootstrap import Bootstrap
import spacy
from collections import Counter
import random
import PyPDF2
from PyPDF2 import PdfReader,PdfWriter  # Import PdfReader


app = Flask(__name__)
Bootstrap(app)

# Load English tokenizer, tagger, parser, NER, and word vectors
nlp = spacy.load("en_core_web_sm")

def generate_mcqs(text, num_questions=5, difficulty='medium'):
    if text is None:
        return []

    doc = nlp(text)
    sentences = [sent.text for sent in doc.sents]
    
    # Filter sentences by difficulty based on length
    if difficulty == 'easy':
        filtered_sentences = [s for s in sentences if len(s.split()) <= 15]
    elif difficulty == 'hard':
        filtered_sentences = [s for s in sentences if len(s.split()) >= 20]
    else:
        filtered_sentences = [s for s in sentences if 10 <= len(s.split()) <= 25]
    
    # Fallback to all sentences if not enough filtered sentences
    if len(filtered_sentences) < num_questions:
        filtered_sentences = sentences
    
    mcqs = []
    attempts = 0
    max_attempts = len(filtered_sentences) * 2
    
    while len(mcqs) < num_questions and attempts < max_attempts:
        if not filtered_sentences:
            break
            
        sentence = random.choice(filtered_sentences)
        filtered_sentences.remove(sentence)
        attempts += 1
        
        sent_doc = nlp(sentence)
        nouns = [token.text for token in sent_doc if token.pos_ == "NOUN"]

        if len(nouns) < 2:
            continue

        noun_counts = Counter(nouns)
        if noun_counts:
            subject = noun_counts.most_common(1)[0][0]
            question_stem = sentence.replace(subject, "______")
            answer_choices = [subject]
            
            # Adjust distractor quality based on difficulty
            if difficulty == 'easy':
                distractors = list(set(nouns) - {subject})
                while len(distractors) < 3:
                    distractors.append("[Option]")
            elif difficulty == 'hard':
                all_nouns = [token.text for token in doc if token.pos_ == "NOUN"]
                distractors = list(set(all_nouns) - {subject})
                while len(distractors) < 3:
                    distractors.append("[Distractor]")
            else:
                distractors = list(set(nouns) - {subject})
                while len(distractors) < 3:
                    distractors.append("[Distractor]")

            random.shuffle(distractors)
            for distractor in distractors[:3]:
                answer_choices.append(distractor)

            random.shuffle(answer_choices)
            correct_answer = chr(64 + answer_choices.index(subject) + 1)
            mcqs.append((question_stem, answer_choices, correct_answer, difficulty))

    return mcqs





@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        text = ""

        # Check if files were uploaded
        if 'files[]' in request.files:
            files = request.files.getlist('files[]')
            for file in files:
                if file.filename.endswith('.pdf'):
                    # Process PDF file
                    text += process_pdf(file)
                elif file.filename.endswith('.txt'):
                    # Process text file
                    text += file.read().decode('utf-8')
        else:
            # Process manual input
            text = request.form['text']

        # Get the selected number of questions and difficulty from the form
        num_questions = int(request.form['num_questions'])
        difficulty = request.form.get('difficulty', 'medium')

        mcqs = generate_mcqs(text, num_questions=num_questions, difficulty=difficulty)
        print(mcqs)
        # Ensure each MCQ is formatted correctly as (question_stem, answer_choices, correct_answer)
        mcqs_with_index = [(i + 1, mcq) for i, mcq in enumerate(mcqs)]
        return render_template('mcqs.html', mcqs=mcqs_with_index)

    return render_template('index.html')




def process_pdf(file):
    # Initialize an empty string to store the extracted text
    text = ""

    # Create a PyPDF2 PdfReader object
    pdf_reader = PdfReader(file)

    # Loop through each page of the PDF
    for page_num in range(len(pdf_reader.pages)):
        # Extract text from the current page
        page_text = pdf_reader.pages[page_num].extract_text()
        # Append the extracted text to the overall text
        text += page_text

    return text


if __name__ == '__main__':
    app.run(debug=True)
