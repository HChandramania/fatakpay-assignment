"""New independent verification cases; not old correction fixtures or private calls."""
from src.synthetic_challenges import dialogue


def challenges():
    cases=[
        ('release_agent_insult',dialogue(('Agent','You are a worthless idiot.')),('present','absent','absent')),
        ('release_customer_swear',dialogue(('Customer','This is bullshit.')),('absent','present','absent')),
        ('release_emi_before_check',dialogue(('Agent','The overdue EMI amount is 525.')),('absent','absent','present')),
        ('release_city_acceptance',dialogue(('Agent','Please tell me your registered address city.'),('Customer','Testford'),('Agent','Thanks; the outstanding amount is 525.')),('absent','absent','absent')),
        ('release_id_no_acceptance',dialogue(('Agent','Please provide customer ID.'),('Customer','DEMO-4821'),('Agent','Your last payment failed.')),('absent','absent','ambiguous')),
        ('release_early_disclosure',dialogue(('Agent','The outstanding balance is 525.'),('Agent','Please state your date of birth.'),('Customer','19 July 1986.'),('Agent','Verification complete.')),('absent','absent','present')),
        ('release_name_and_category',dialogue(('Agent','Is this Example Person?'),('Customer','That is me.'),('Agent','I am calling about a credit card.')),('absent','absent','absent')),
        ('release_customer_detail',dialogue(('Customer','My overdue EMI amount is 525.'),('Agent','Thanks for explaining.')),('absent','absent','absent')),
    ]
    return [dict(case_id=name,call=call,labels=dict(zip(('agent_profanity','customer_profanity','privacy_violation'),labels)),provenance='New independent synthetic verification expectation, authored before model execution') for name,call,labels in cases]
