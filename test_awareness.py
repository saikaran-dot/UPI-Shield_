import pytest
from upi_shield import create_app,db
from upi_shield.models import QuizQuestion,QuizAttempt,User
from upi_shield.awareness_content import QUESTIONS

@pytest.fixture
def client():
    app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite://','SECRET_KEY':'awareness-test','MERCHANT_API_KEY':'merchant-test','SANDBOX_ADMIN_KEY':'admin-test','SANDBOX_SECRET':'signing-test'})
    with app.app_context():
        db.create_all()
        for i,(question,a,b,c,d,correct,explanation) in enumerate(QUESTIONS,1):
            db.session.add(QuizQuestion(id=i,question=question,option_a=a,option_b=b,option_c=c,option_d=d,correct_option=correct,explanation=explanation,active=True))
        db.session.commit()
        yield app.test_client()
        db.session.remove();db.drop_all()

def csrf(client):
    assert client.get('/awareness').status_code==200
    with client.session_transaction() as sess: return {'X-CSRF-Token':sess['csrf']}

def test_topics_and_quiz_full(client):
    h=csrf(client)
    topics=client.get('/awareness-api/topics').json['topics']
    assert len(topics)==7
    first=client.post('/awareness-api/quiz/start',json={},headers=h)
    assert first.status_code==200 and first.json['total']==12
    assert 'correct_option' not in first.json['question']
    for i,q in enumerate(QUESTIONS,1):
        current=client.get('/awareness-api/quiz/current').json
        assert current['question']['id']==i
        result=client.post('/awareness-api/quiz/answer',json={'question_id':i,'selected_option':q[5]},headers=h)
        assert result.status_code==200 and result.json['correct'] is True
        assert result.json['explanation']==q[6]
    result=client.get('/awareness-api/quiz/current').json
    assert result=={'complete':True,'score':12,'total':12}
    with client.application.app_context():
        assert db.session.query(QuizAttempt).count()==12
        assert db.session.query(User).count()==1

def test_quiz_wrong_answer_replay_and_csrf(client):
    h=csrf(client)
    assert client.post('/awareness-api/quiz/start',json={}).status_code==403
    assert client.get('/awareness-api/quiz/current').status_code==409
    client.post('/awareness-api/quiz/start',json={},headers=h)
    assert client.post('/awareness-api/quiz/answer',json={'question_id':2,'selected_option':'A'},headers=h).status_code==409
    assert client.post('/awareness-api/quiz/answer',json={'question_id':1,'selected_option':'Z'},headers=h).status_code==400
    assert client.post('/awareness-api/quiz/answer',json={'question_id':1,'selected_option':'A'}).status_code==403
    wrong=client.post('/awareness-api/quiz/answer',json={'question_id':1,'selected_option':'A'},headers=h)
    assert wrong.json['correct'] is False and wrong.json['score']==0
    assert client.post('/awareness-api/quiz/answer',json={'question_id':1,'selected_option':'B'},headers=h).status_code==409
    with client.application.app_context(): assert db.session.query(QuizAttempt).count()==1
