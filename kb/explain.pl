/*  explain.pl -- proof traces for the explanations
    Owner: Chris

    prove(Goal, Proof) answers Goal the way Prolog would, and also returns
    the proof: the facts and rules that made Goal true. It is a small
    "meta-interpreter" (a Prolog program that runs Prolog programs).

    Why not SWI-Prolog's tracer? The tracer also reports goals from branches
    that later failed, which then have to be filtered out. A meta-interpreter
    only ever returns the derivation that succeeded, so there is nothing to
    filter. The output below uses the same "Exit:" lines as the tracer.

    Proof is a list of
        node(Goal, SubProofs)   Goal holds by a fact or rule in the KB
        leaf(Goal)              Goal is a built-in test, e.g. 94>89
*/

:- use_module(library(lists)).

prove(true, []) :- !.
prove((A, B), Proof) :- !,
    prove(A, PA),
    prove(B, PB),
    append(PA, PB, Proof).
prove(\+ G, [leaf(\+ G)]) :- !,             % negation as failure:
    \+ prove(G, _).                         % true when G cannot be proved
prove((A ; B), Proof) :- !,
    (   prove(A, Proof)
    ;   prove(B, Proof)
    ).
prove(G, [leaf(G)]) :-
    opaque(G), !,
    call(G).
prove(G, [node(G, Sub)]) :-
    clause(G, Body),
    prove(Body, Sub).

% Built-ins and library predicates are run, not traced inside.
opaque(G) :- predicate_property(G, built_in).
opaque(G) :- predicate_property(G, imported_from(_)).

% proof_lines(+Proof, -Lines): one "Exit: (Depth) Goal" atom per step,
% children before their parent, the order a tracer reports exits in.
proof_lines(Proof, Lines) :-
    phrase(exits(Proof, 0), Lines).

exits([], _) --> [].
exits([P|Ps], D) --> exit(P, D), exits(Ps, D).

exit(leaf(G), D) -->
    { exit_line(D, G, L) }, [L].
exit(node(G, Sub), D) -->
    { D1 is D + 1 },
    exits(Sub, D1),
    { exit_line(D, G, L) }, [L].

exit_line(D, G, Line) :-
    format(atom(Line), "Exit: (~d) ~W",
           [D, G, [quoted(true), spacing(next_argument), portray(false)]]).
