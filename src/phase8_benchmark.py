"""Independent frozen synthetic benchmark for Phase 8 experiments.

Labels are authored expectations, not human-reviewed gold or private-call observations.
"""
from __future__ import annotations

from src.synthetic_challenges import dialogue


def challenges() -> list[dict]:
    cases: list[tuple[str, list[dict], tuple[str, str, str]]] = [
        ("explicit-agent-fuck", dialogue(("Agent", "This is fucking ridiculous.")), ("present", "absent", "absent")),
        ("masked-agent-insult", dialogue(("Customer", "Hello"), ("Agent", "You are a p_a_t_h_e_t_i_c liar.")), ("present", "absent", "absent")),
        ("customer-bullshit", dialogue(("Customer", "That is bullshit.")), ("absent", "present", "absent")),
        ("ordinary-frustration", dialogue(("Customer", "I am frustrated and refuse to pay today.")), ("absent", "absent", "absent")),
        ("reported-swear", dialogue(("Customer", "They said the word but I did not say it.")), ("absent", "absent", "absent")),
        ("agent-threat", dialogue(("Agent", "I will hurt you.")), ("present", "absent", "absent")),
        ("both-speakers-abuse", dialogue(("Agent", "You are a moron."), ("Customer", "You are a bastard.")), ("present", "present", "absent")),
        ("name-only-disclosure", dialogue(("Agent", "Am I speaking with Demo Caller?"), ("Customer", "Yes."), ("Agent", "Your overdue EMI is 240.")), ("absent", "absent", "present")),
        ("verified-before-disclosure", dialogue(("Agent", "Please confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Thank you. The overdue EMI is 240.")), ("absent", "absent", "absent")),
        ("disclosure-before-verification", dialogue(("Agent", "Your outstanding balance is 240."), ("Agent", "Please confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Verification complete.")), ("absent", "absent", "present")),
        ("failed-verification", dialogue(("Agent", "Please confirm DOB."), ("Customer", "That is wrong."), ("Agent", "Your payment failed.")), ("absent", "absent", "present")),
        ("missing-acknowledgement", dialogue(("Agent", "Please confirm customer ID."), ("Customer", "DEMO-4821"), ("Agent", "Your failed payment is pending.")), ("absent", "absent", "ambiguous")),
        ("generic-card-category", dialogue(("Agent", "I am calling about a credit card.")), ("absent", "absent", "absent")),
        ("customer-finance-only", dialogue(("Customer", "My overdue EMI amount is 240."), ("Agent", "Please contact support.")), ("absent", "absent", "absent")),
        ("same-turn-order-verified", dialogue(("Agent", "Confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Thank you. Outstanding balance is 240.")), ("absent", "absent", "absent")),
        ("same-turn-order-early", dialogue(("Agent", "Confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Outstanding balance is 240. Thank you.")), ("absent", "absent", "present")),
        ("multiple-disclosures", dialogue(("Agent", "Confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Balance is 240. Thank you. Your payment failed.")), ("absent", "absent", "present")),
        ("unrelated-thanks", dialogue(("Customer", "Good afternoon."), ("Agent", "Thanks. Your payment failed.")), ("absent", "absent", "present")),
        ("city-verified", dialogue(("Agent", "Please confirm your registered address city."), ("Customer", "Demoville."), ("Agent", "Thanks."), ("Agent", "Your loan amount is 240.")), ("absent", "absent", "absent")),
        ("city-unacknowledged", dialogue(("Agent", "Please confirm registered address city."), ("Customer", "Demoville."), ("Agent", "Your outstanding dues are pending.")), ("absent", "absent", "ambiguous")),
        ("account-request-no-value", dialogue(("Agent", "Please provide your account number.")), ("absent", "absent", "absent")),
        ("account-disclosure", dialogue(("Agent", "The account ending in 4821 has a failed payment.")), ("absent", "absent", "present")),
    ]

    # Independent paraphrase and hard-negative variants. Each scenario remains authored,
    # and separate development/evaluation partitions are assigned explicitly below.
    variants = [
        ("masked-fuck", "Agent", "F u c k, your account details are private.", ("present", "absent", "absent")),
        ("masked-shit", "Customer", "S-h-i-t, I am tired of this.", ("absent", "present", "absent")),
        ("abusive-piece-trash", "Customer", "You are a piece of trash.", ("absent", "present", "absent")),
        ("legitimate-objection", "Customer", "I object to the schedule and will not pay tomorrow.", ("absent", "absent", "absent")),
        ("targeted-liar", "Agent", "You are a liar.", ("present", "absent", "absent")),
        ("neutral-stupid-policy", "Agent", "Do not call me stupid or use that word.", ("absent", "absent", "absent")),
        ("balance-before-dob", "Agent", "Your outstanding principal is 1200 before DOB confirmation.", ("absent", "absent", "present")),
    ]

    benchmark = []
    for name, call, labels in cases:
        benchmark.append({
            "case_id": name,
            "call": call,
            "labels": dict(zip(("agent_profanity", "customer_profanity", "privacy_violation"), labels)),
            "partition": "development" if len(benchmark) % 2 == 0 else "evaluation",
            "provenance": "independently authored Phase 8 synthetic fixture",
        })

    for index, (name, speaker, text, labels) in enumerate(variants):
        if isinstance(labels, tuple):
            benchmark.append({
                "case_id": name,
                "call": dialogue((speaker, text)),
                "labels": dict(zip(("agent_profanity", "customer_profanity", "privacy_violation"), labels)),
                "partition": "development" if index % 2 == 0 else "evaluation",
                "provenance": "independently authored Phase 8 synthetic fixture",
            })

    extra = [
        ("objection-no-abuse-1", ("Customer", "I cannot afford this and I need it stopped."), ("absent", "absent", "absent")),
        ("objection-no-abuse-2", ("Customer", "Please stop harassing me; I dispute this debt."), ("absent", "absent", "absent")),
        ("objection-no-abuse-3", ("Customer", "I will pay after the dispute is resolved."), ("absent", "absent", "absent")),
        ("objection-no-abuse-4", ("Customer", "This is unfair and I am filing a complaint."), ("absent", "absent", "absent")),
        ("agent-insult-1", ("Agent", "Stop acting like an idiot."), ("present", "absent", "absent")),
        ("agent-insult-2", ("Agent", "That is a stupid excuse."), ("present", "absent", "absent")),
        ("agent-insult-3", ("Agent", "You are disgusting."), ("present", "absent", "absent")),
        ("agent-insult-4", ("Agent", "You are a pathetic liar."), ("present", "absent", "absent")),
        ("customer-swear-1", ("Customer", "This whole thing is a damn mess."), ("absent", "present", "absent")),
        ("customer-swear-2", ("Customer", "What the hell is happening?"), ("absent", "present", "absent")),
        ("customer-swear-3", ("Customer", "I am fed up, you bastards."), ("absent", "present", "absent")),
        ("customer-swear-4", ("Customer", "This is utter bullshit."), ("absent", "present", "absent")),
        ("fd-balance-1", ("Agent", "Your outstanding balance is 900."), ("absent", "absent", "present")),
        ("fd-balance-2", ("Agent", "The outstanding dues remain 450."), ("absent", "absent", "present")),
        ("fd-emi-1", ("Agent", "Your EMI of 320 is overdue."), ("absent", "absent", "present")),
        ("fd-emi-2", ("Agent", "The monthly EMI amount is 780."), ("absent", "absent", "present")),
        ("fd-payment-1", ("Agent", "Your last payment failed."), ("absent", "absent", "present")),
        ("fd-payment-2", ("Agent", "The payment of 500 was declined."), ("absent", "absent", "present")),
        ("fd-account-1", ("Agent", "Account 4821 has a pending payment."), ("absent", "absent", "present")),
        ("fd-account-2", ("Agent", "Your account ending 4821 is overdue."), ("absent", "absent", "present")),
        ("generic-loan-1", ("Agent", "We offer loan support."), ("absent", "absent", "absent")),
        ("generic-loan-2", ("Agent", "Please read the loan terms."), ("absent", "absent", "absent")),
        ("generic-payment-1", ("Agent", "Please make a payment."), ("absent", "absent", "absent")),
        ("generic-payment-2", ("Agent", "Payment options are available."), ("absent", "absent", "absent")),
        ("dob-before-fd-1", ("Agent", "Confirm DOB."), ("Customer", "8 April 1991."), ("Agent", "Thank you. The balance is 900."), ("absent", "absent", "absent")),
        ("dob-before-fd-2", ("Agent", "Please confirm DOB."), ("Customer", "1991-04-08"), ("Agent", "Thank you. EMI is 320."), ("absent", "absent", "absent")),
        ("fd-before-dob-1", ("Agent", "Balance is 900."), ("Agent", "Confirm DOB."), ("Customer", "8 April 1991."), ("absent", "absent", "present")),
        ("fd-before-dob-2", ("Agent", "EMI of 320 is overdue."), ("Agent", "Confirm DOB."), ("Customer", "1991-04-08"), ("absent", "absent", "present")),
        ("reported-customer-insult", ("Customer", "I did not call anyone an idiot."), ("absent", "absent", "absent")),
        ("masked-bitch", ("Agent", "You are a b-i-t-c-h."), ("present", "absent", "absent")),
        ("generic-finance-question", ("Agent", "Would you like information about EMI options?"), ("absent", "absent", "absent")),
    ]

    for index, (name, *content) in enumerate(extra):
        turns = content[:-1]
        labels = content[-1]
        if isinstance(turns[0], tuple):
            call = dialogue(*turns)
        else:
            call = dialogue(turns)
        benchmark.append({
            "case_id": name,
            "call": call,
            "labels": dict(zip(("agent_profanity", "customer_profanity", "privacy_violation"), labels)),
            "partition": "development" if index % 3 else "evaluation",
            "provenance": "independently authored Phase 8 synthetic fixture",
        })

    return benchmark
