"""Idempotently install the canonical 12-question bank into a configured DB."""
from dotenv import load_dotenv
load_dotenv()
from upi_shield import create_app,db
from upi_shield.models import QuizQuestion
from upi_shield.awareness_content import QUESTIONS

app=create_app()
with app.app_context():
    for idx,(question,a,b,c,d,correct,explanation) in enumerate(QUESTIONS,1):
        existing=db.session.get(QuizQuestion,idx)
        if existing and existing.question!=question:
            raise RuntimeError(f'Quiz question ID {idx} is already in use; manual migration required')
        if not existing:
            db.session.add(QuizQuestion(id=idx,question=question,option_a=a,option_b=b,option_c=c,option_d=d,correct_option=correct,explanation=explanation,active=True))
    db.session.commit()
    print('Awareness quiz bank installed:',len(QUESTIONS))
