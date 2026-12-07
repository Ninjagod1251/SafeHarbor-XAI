/*  hipaa.pl -- HIPAA Safe Harbor rules, 45 CFR 164.514(b)(2)(i)
    Owner: Chris

    Input:  field(Patient, FieldType, Value) facts, made by the parser
            (see docs/CONTRACT.md).
    Output: finding(Patient, Field, Value, Rule, Allowed)
              - which field breaks which rule, and the value Safe Harbor allows
            needs_review(Patient, Field, Value)
              - fields this knowledge base does not recognize

    Two conventions keep the proof traces readable (kb/explain.pl):
      * no cuts (!) in this file -- the tracer does not model them, so rules
        that must not overlap use explicit guards such as \+ instead
      * one idea per rule, so each trace line says one thing
*/

:- dynamic field/3.
:- discontiguous violation/4, allowed/4.

% ---------------------------------------------------------------------------
% Vocabulary: every field type the parser may emit is listed here.
% Anything else is unknown and gets flagged for review (closed world).
% ---------------------------------------------------------------------------

% identifier(FieldType, Rule): removed outright, whatever the value.
identifier(name,     hipaa_names).      % (A)
identifier(street,   hipaa_geo).        % (B) street address
identifier(city,     hipaa_geo).        % (B)
identifier(county,   hipaa_geo).        % (B)
identifier(phone,    hipaa_phone).      % (D)
identifier(fax,      hipaa_fax).        % (E)
identifier(email,    hipaa_email).      % (F)
identifier(ssn,      hipaa_ssn).        % (G)
identifier(mrn,      hipaa_mrn).        % (H) medical record number
identifier(url,      hipaa_url).        % (N)
identifier(other_id, hipaa_other_id).   % (R) any other unique identifying number

% Dates directly related to the patient: only the year may stay.  (C)
date_field(birth_date).
date_field(death_date).
date_field(encounter_date).
date_field(medication_date).                     % read by the parser since 5e326ce
date_field(procedure_date).
date_field(immunization_date).
date_field(result_date).

% Allowed as-is under Safe Harbor.
safe_field(state).
safe_field(gender).
safe_field(race).
safe_field(ethnicity).
safe_field(language).
safe_field(diagnosis).

known_field(F) :- identifier(F, _).
known_field(F) :- date_field(F).
known_field(zip).
known_field(age).
known_field(F) :- safe_field(F).

% ---------------------------------------------------------------------------
% Parameters of the conditional rules
% ---------------------------------------------------------------------------

age_threshold(89).          % ages over 89 become "90+"            (C)

% 3-digit ZIP areas with 20,000 or fewer people; they must become 000.  (B)
% HHS's published list, based on the 2000 Census.
restricted_zip3('036').  restricted_zip3('059').  restricted_zip3('063').
restricted_zip3('102').  restricted_zip3('203').  restricted_zip3('556').
restricted_zip3('692').  restricted_zip3('790').  restricted_zip3('821').
restricted_zip3('823').  restricted_zip3('830').  restricted_zip3('831').
restricted_zip3('878').  restricted_zip3('879').  restricted_zip3('884').
restricted_zip3('890').  restricted_zip3('893').

% ---------------------------------------------------------------------------
% Helper relations
% ---------------------------------------------------------------------------

age(P, A) :- field(P, age, A), integer(A).

over_age_limit(P) :- age(P, A), age_threshold(T), A > T.

zip3(Zip, Zip3) :- sub_atom(Zip, 0, 3, _, Zip3).

% A ZIP value is already compliant if it is 000, or 3 digits that are not
% a restricted area.
compliant_zip('000').
compliant_zip(Z) :- atom_length(Z, 3), \+ restricted_zip3(Z).

% Dates are 'YYYY-MM-DD' (or just 'YYYY' once generalized).
year_of(Date, Year) :- sub_atom(Date, 0, 4, _, Year).
finer_than_year(Date) :- atom_length(Date, L), L > 4.

% ---------------------------------------------------------------------------
% violation(Patient, Field, Value, Rule)
% ---------------------------------------------------------------------------

violation(P, F, V, Rule) :-                       % direct identifiers
    field(P, F, V),
    identifier(F, Rule).

violation(P, zip, Z, hipaa_zip3) :-               % ZIP: keep 3 digits at most
    field(P, zip, Z),
    \+ compliant_zip(Z).

violation(P, F, D, hipaa_dates) :-                % dates: keep the year only
    field(P, F, D),
    date_field(F),
    finer_than_year(D).

violation(P, age, A, hipaa_age_90) :-             % ages over 89
    age(P, A),
    age_threshold(T),
    A > T.

violation(P, birth_date, D, hipaa_age_90) :-      % birth date reveals age 90+
    field(P, birth_date, D),
    over_age_limit(P).

% The proposal's 3-argument form.
violation(P, F, Rule) :- violation(P, F, _, Rule).

% ---------------------------------------------------------------------------
% allowed(Patient, Field, Value, Allowed): what Safe Harbor lets you keep
% ---------------------------------------------------------------------------

allowed(_, F, _, removed) :-
    identifier(F, _).

allowed(_, zip, Z, '000') :-
    zip3(Z, Z3),
    restricted_zip3(Z3).
allowed(_, zip, Z, Z3) :-
    zip3(Z, Z3),
    \+ restricted_zip3(Z3).
allowed(_, zip, Z, '000') :-                      % malformed (under 3 chars)
    atom_length(Z, L),
    L < 3.

allowed(P, birth_date, _, removed) :-             % year too, when age is 90+
    over_age_limit(P).
allowed(P, birth_date, D, Year) :-
    \+ over_age_limit(P),
    year_of(D, Year).
allowed(_, F, D, Year) :-                         % other dates keep the year
    date_field(F),
    F \== birth_date,
    year_of(D, Year).

allowed(_, age, _, '90+').

% ---------------------------------------------------------------------------
% What the app asks for
% ---------------------------------------------------------------------------

finding(P, F, V, Rule, Allowed) :-
    violation(P, F, V, Rule),
    allowed(P, F, V, Allowed).

needs_review(P, F, V) :-                          % closed-world assumption:
    field(P, F, V),                               % unknown is not assumed safe
    \+ known_field(F).
