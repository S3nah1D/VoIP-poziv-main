# Interaktivne skripte (koriste input() pri uvozu) i zastarjeli testovi
# koji zavise od modula koji nisu u repozitorijumu ne smiju se skupljati.
collect_ignore = [
    "test_accept_reject.py",
    "test_call.py",
    "test_call_sa_registrom.py",
    "test_end_call.py",
    "test_hold_resume.py",
]
