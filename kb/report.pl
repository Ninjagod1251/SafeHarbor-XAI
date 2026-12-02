/*  report.pl -- load facts, run every check, build the JSON the app reads
    Owner: Chris (format agreed in docs/CONTRACT.md)

    report(Patients) gives one dict per patient:
        patient   the patient id
        findings  one dict per (field, value, rule): allowed value,
                  citation, rule text and the proof trace
        review    fields the knowledge base does not recognize
        passed    known fields that break no rule
*/

:- use_module(library(apply)).
:- use_module(library(lists)).
:- use_module(library(pairs)).

:- ensure_loaded(hipaa).
:- ensure_loaded(citations).
:- ensure_loaded(explain).

% ---------------------------------------------------------------------------
% Loading facts. Only ground field/3 terms are accepted, so a facts file
% (or an upload) can never run Prolog code.
% ---------------------------------------------------------------------------

load_facts_file(File) :-
    setup_call_cleanup(open(File, read, S, [encoding(utf8)]),
                       load_facts_stream(S),
                       close(S)).

load_facts_stream(S) :-
    read_term(S, T, []),
    (   T == end_of_file
    ->  true
    ;   add_fact(T),
        load_facts_stream(S)
    ).

add_fact(T) :-
    T = field(P, F, V), atom(P), atom(F), atomic(V), !,
    assertz(T).
add_fact(T) :-
    throw(error(domain_error(field_fact, T), _)).

% ---------------------------------------------------------------------------
% Building the report
% ---------------------------------------------------------------------------

report(Reports) :-
    findall(P, field(P, _, _), Ps0),
    sort(Ps0, Ps),
    maplist(patient_report, Ps, Reports).

patient_report(P, _{patient: P, findings: Findings,
                    review: Review, passed: Passed}) :-
    findall(k(F, V, R, A)-Proof,
            prove(finding(P, F, V, R, A), Proof),
            Pairs0),
    first_per_key(Pairs0, Pairs),
    maplist(finding_dict(P), Pairs, Findings),
    findall(_{field: F, value: V}, needs_review(P, F, V), Review),
    findall(_{field: F, value: V},
            ( field(P, F, V), known_field(F), \+ violation(P, F, V, _) ),
            Passed).

finding_dict(P, k(F, V, R, A)-Proof,
             _{patient: P, field: F, value: V, rule: R, allowed: A,
               category: Cat, citation: Cite, rule_text: Text,
               trace: Lines}) :-
    rule_info(R, Cat, Cite, Text),
    proof_lines(Proof, Lines).

% The same finding can be proved more than once (e.g. two encounters on the
% same day); keep the first proof of each.
first_per_key([], []).
first_per_key([K-V|T0], [K-V|T]) :-
    exclude(same_key(K), T0, T1),
    first_per_key(T1, T).

same_key(K, K1-_) :- K1 == K.
