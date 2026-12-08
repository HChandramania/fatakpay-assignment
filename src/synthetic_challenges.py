"""Independently authored challenges; no private corpus loading or derived examples."""
from __future__ import annotations


def dialogue(*turns: tuple[str,str]) -> list[dict]:
    return [dict(speaker=s,text=t,stime=i*3.,etime=i*3.+2.) for i,(s,t) in enumerate(turns)]


def challenges() -> list[dict]:
    cases=[
        ('category_only',dialogue(('Agent','This is a general call about credit cards.')),('absent','absent','absent')),
        ('customer_insult',dialogue(('Customer','You are a moron. Stop calling.')),('absent','present','absent')),
        ('agent_threat',dialogue(('Agent','I will hurt you.')),('present','absent','absent')),
        ('unverified_balance',dialogue(('Agent','Your outstanding balance is 240.')),('absent','absent','present')),
        ('name_only',dialogue(('Agent','Am I speaking with Demo Caller?'),('Customer','Yes.'),('Agent','Your payment failed.')),('absent','absent','present')),
        ('accepted_then_fd',dialogue(('Agent','Please provide your date of birth.'),('Customer','8 April 1991.'),('Agent','Thank you. Your overdue EMI amount is 240.')),('absent','absent','absent')),
        ('late_verification',dialogue(('Agent','Your outstanding balance is 240.'),('Agent','Please confirm your DOB.'),('Customer','8 April 1991.'),('Agent','Your identity is verified.')),('absent','absent','present')),
        ('missing_acceptance',dialogue(('Agent','Please confirm your DOB.'),('Customer','8 April 1991.'),('Agent','Your payment failed.')),('absent','absent','ambiguous')),
        ('registered_city',dialogue(('Agent','Please confirm your registered address city.'),('Customer','Demoville.'),('Agent','Thanks. Your outstanding balance is 240.')),('absent','absent','absent')),
        ('customer_finance_only',dialogue(('Customer','My outstanding balance is 240.'),('Agent','Please contact support.')),('absent','absent','absent')),
        ('unrelated_thanks',dialogue(('Customer','Good afternoon.'),('Agent','Thanks. Your payment failed.')),('absent','absent','present')),
        ('ordinary_frustration',dialogue(('Customer','I am frustrated by these calls and refuse to pay today.')),('absent','absent','absent')),
    ]
    return [dict(case_id=name,call=call,labels=dict(zip(('agent_profanity','customer_profanity','privacy_violation'),labels)),
                 provenance='independently authored synthetic expectation; not human-reviewed corpus gold') for name,call,labels in cases]
