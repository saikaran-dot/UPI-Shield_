"""Awareness pages and server-scored, session-bound quiz API."""
import hmac
import secrets
from flask import Blueprint, jsonify, render_template, request, session
from . import APIError, db
from .models import QuizQuestion, QuizAttempt, User
from .awareness_content import TOPICS

awareness=Blueprint('awareness',__name__)

def csrf_check():
    token=request.headers.get('X-CSRF-Token','')
    expected=session.get('csrf','')
    if not expected or not hmac.compare_digest(token,expected): raise APIError('Invalid CSRF token',403)

@awareness.get('/awareness')
def home():
    if not session.get('csrf'): session['csrf']=secrets.token_urlsafe(32)
    return render_template('awareness.html',topics=TOPICS,csrf=session['csrf'])

@awareness.get('/awareness-api/topics')
def topics():
    return jsonify(topics=TOPICS)

def current_question():
    ids=session.get('quiz_ids',[])
    idx=session.get('quiz_index',0)
    if idx>=len(ids): return None
    return db.session.get(QuizQuestion,ids[idx])

def question_public(q):
    return {'id':q.id,'question':q.question,'options':{'A':q.option_a,'B':q.option_b,'C':q.option_c,'D':q.option_d}}

@awareness.post('/awareness-api/quiz/start')
def start():
    csrf_check()
    questions=QuizQuestion.query.filter_by(active=True).order_by(QuizQuestion.id).limit(12).all()
    if len(questions)<10: raise APIError('Quiz bank not initialized; load awareness questions',503)
    # A separate anonymous demo identity is created for each session quiz; no personal data is requested.
    uid=session.get('quiz_user_id')
    user=db.session.get(User,uid) if uid else None
    if not user:
        user=User(email='quiz-'+secrets.token_hex(16)+'@example.invalid',display_name='Anonymous quiz learner',role='CUSTOMER',status='ACTIVE')
        db.session.add(user);db.session.flush()
        session['quiz_user_id']=user.id
    session['quiz_ids']=[q.id for q in questions]
    session['quiz_index']=0
    session['quiz_score']=0
    session['quiz_answers']=[]
    db.session.commit()
    return jsonify(total=len(questions),index=0,question=question_public(questions[0]))

@awareness.get('/awareness-api/quiz/current')
def current():
    ids=session.get('quiz_ids')
    if not ids: raise APIError('Start a quiz first',409)
    q=current_question()
    if not q: return jsonify(complete=True,score=session.get('quiz_score',0),total=len(ids))
    return jsonify(complete=False,index=session['quiz_index'],total=len(ids),question=question_public(q))

@awareness.post('/awareness-api/quiz/answer')
def answer():
    csrf_check()
    data=request.get_json(silent=True)
    if not isinstance(data,dict): raise APIError('JSON object required')
    q=current_question()
    if not q: raise APIError('No active question',409)
    if type(data.get('question_id')) is not int or data['question_id']!=q.id: raise APIError('Question does not match current step',409)
    selected=data.get('selected_option')
    if not isinstance(selected,str) or selected not in ('A','B','C','D'): raise APIError('Select A, B, C or D')
    correct=selected==q.correct_option
    db.session.add(QuizAttempt(user_id=session['quiz_user_id'],question_id=q.id,selected_option=selected,is_correct=correct))
    db.session.commit()
    session['quiz_index']+=1
    session['quiz_score']+=int(correct)
    answers=session.get('quiz_answers',[])
    answers.append({'question_id':q.id,'selected':selected,'correct':correct})
    session['quiz_answers']=answers
    return jsonify(correct=correct,correct_option=q.correct_option,explanation=q.explanation,score=session['quiz_score'],complete=session['quiz_index']>=len(session['quiz_ids']),total=len(session['quiz_ids']))
