/*  cli.pl -- run the checker from the command line, print JSON

    swipl kb/cli.pl data/planted/planted.facts   # facts from a file
    swipl kb/cli.pl - < data/sample.facts        # facts on stdin (what Python uses)

    Fact files end in .facts, not .pl: swipl would load a .pl argument as a
    program before this script ever sees it.
*/

:- use_module(library(main)).
:- use_module(library(http/json)).
:- ensure_loaded(report).

:- initialization(main, main).

main(Argv) :-
    (   Argv = [File|_], File \== '-'
    ->  load_facts_file(File)
    ;   Argv == [], stream_property(user_input, tty(true))
    ->  format(user_error, "usage: swipl kb/cli.pl FILE.facts   (or - to read stdin)~n", []),
        halt(1)
    ;   set_stream(user_input, encoding(utf8)),
        load_facts_stream(user_input)
    ),
    report(Report),
    set_stream(user_output, encoding(utf8)),
    json_write_dict(user_output, Report, [width(0)]),
    nl.
