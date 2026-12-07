/*  tests.pl -- unit tests for the rules
    Run:  swipl -g run_tests -t halt kb/tests.pl

    Each test loads a few facts for patient p, then checks one rule.
    Add a test whenever you add or change a rule.
*/

:- use_module(library(plunit)).
:- ensure_loaded(report).

facts(Fs) :-
    retractall(field(_, _, _)),
    forall(member(F, Fs), assertz(F)).

:- begin_tests(safe_harbor).

% --- ages ------------------------------------------------------------------
test(age_89_passes, [setup(facts([field(p, age, 89)])), fail]) :-
    violation(p, age, _, hipaa_age_90).
test(age_90_flagged, [nondet, setup(facts([field(p, age, 90)])), true(A == '90+')]) :-
    finding(p, age, 90, hipaa_age_90, A).
test(birth_date_kept_as_year, [nondet, setup(facts([field(p, age, 46), field(p, birth_date, '1980-06-30')])),
                               true(A == '1980')]) :-
    finding(p, birth_date, '1980-06-30', hipaa_dates, A).
test(birth_date_removed_at_90, [nondet, setup(facts([field(p, age, 94), field(p, birth_date, '1932-04-15')])),
                                all(R-A == [hipaa_dates-removed, hipaa_age_90-removed])]) :-
    finding(p, birth_date, '1932-04-15', R, A).
test(birth_year_alone_still_reveals_90, [nondet, setup(facts([field(p, age, 94), field(p, birth_date, '1932')]))]) :-
    violation(p, birth_date, '1932', hipaa_age_90).
test(encounter_keeps_year_even_at_90, [nondet, setup(facts([field(p, age, 94), field(p, encounter_date, '2026-03-02')])),
                                       true(A == '2026')]) :-
    finding(p, encounter_date, '2026-03-02', hipaa_dates, A).
test(medication_date_keeps_year, [nondet, setup(facts([field(p, medication_date, '2025-05-01')])),
                                  true(A == '2025')]) :-
    finding(p, medication_date, '2025-05-01', hipaa_dates, A).
test(section_dates_are_known_fields, [setup(facts([field(p, medication_date, '2025-05-01'),
                                                   field(p, procedure_date, '2025-02-01'),
                                                   field(p, immunization_date, '2025-06-21'),
                                                   field(p, result_date, '2026-01-09')])), fail]) :-
    needs_review(p, _, _).

% --- ZIP codes ---------------------------------------------------------------
test(zip_cut_to_three, [nondet, setup(facts([field(p, zip, '92831')])), true(A == '928')]) :-
    finding(p, zip, '92831', hipaa_zip3, A).
test(zip_restricted_area, [nondet, setup(facts([field(p, zip, '03601')])), true(A == '000')]) :-
    finding(p, zip, '03601', hipaa_zip3, A).
test(zip_three_digits_ok, [setup(facts([field(p, zip, '928')])), fail]) :-
    violation(p, zip, _, _).
test(zip_three_digits_restricted, [nondet, setup(facts([field(p, zip, '036')])), true(A == '000')]) :-
    finding(p, zip, '036', hipaa_zip3, A).

% --- direct identifiers and the closed world --------------------------------
test(phone_removed, [nondet, setup(facts([field(p, phone, '714-555-0123')])), true(A == removed)]) :-
    finding(p, phone, '714-555-0123', hipaa_phone, A).
test(diagnosis_passes, [setup(facts([field(p, diagnosis, 'Hypertension')])), fail]) :-
    violation(p, diagnosis, _, _).
test(unknown_field_needs_review, [nondet, setup(facts([field(p, telecom_sip, 'sip:x@example.org')]))]) :-
    needs_review(p, telecom_sip, _).
test(known_field_no_review, [setup(facts([field(p, gender, 'F')])), fail]) :-
    needs_review(p, _, _).

% --- traces ------------------------------------------------------------------
test(age_trace_shows_threshold, [nondet, setup(facts([field(p, age, 94)]))]) :-
    prove(finding(p, age, 94, hipaa_age_90, _), Proof),
    proof_lines(Proof, Lines),
    memberchk('Exit: (2) age_threshold(89)', Lines),
    memberchk('Exit: (2) 94>89', Lines),
    last(Lines, 'Exit: (0) finding(p, age, 94, hipaa_age_90, \'90+\')').
test(zip_trace_shows_negation, [nondet, setup(facts([field(p, zip, '92831')]))]) :-
    prove(finding(p, zip, '92831', hipaa_zip3, _), Proof),
    proof_lines(Proof, Lines),
    memberchk('Exit: (2) \\+restricted_zip3(\'928\')', Lines).

:- end_tests(safe_harbor).
