Write a rota file: plain text, UTF-8, one arrangement per file.

How the constructs above are written:

| construct | in the file |
|---|---|
| Arrangement model | `arrangement <name> "<title>" { ... }` around everything else |
| Member | `member <name> "<label>";` |
| Duty | `duty <name> "<label>";` or with weekdays `duty <name> "<label>" on wednesday, saturday;` |
| Rotation with its Turn relations | `rotation <name> "<label>" { duties <duty>, ...; order <member>, ...; every <n> <unit> starting <YYYY-MM-DD>; }`; the order lists the members by position; the label is optional |
| ResponsibleIs to a Rotation | the duty is listed after `duties` in that rotation |
| ResponsibleIs to a Member | `assign <duty> to <member>;` |
| Absence with AbsenceOf | `absence <member> from <YYYY-MM-DD> to <YYYY-MM-DD>;` |
| Cover with During, CoverFor, CoveredBy | inside the block of its absence: `absence <member> from ... to ... { cover <rotation or duty> by <member>; }` |

Grammar (EBNF, terminals in quotes, `{ }` repeat, `[ ]` optional, `|` alternative):

```
model         = "arrangement" , IDENT , STRING , "{" , { statement } , "}" ;
statement     = member | duty | rotation | assignment | absence ;
member        = "member" , IDENT , STRING , ";" ;
duty          = "duty" , IDENT , STRING , [ "on" , weekday , { "," , weekday } ] , ";" ;
rotation      = "rotation" , IDENT , [ STRING ] , "{" ,
                  "duties" , ident_list , ";" ,
                  "order" , ident_list , ";" ,
                  "every" , POSINT , unit , "starting" , DATE , ";" ,
                "}" ;
assignment    = "assign" , IDENT , "to" , IDENT , ";" ;
absence       = "absence" , IDENT , "from" , DATE , "to" , DATE , ( ";" | "{" , { cover } , "}" ) ;
cover         = "cover" , IDENT , "by" , IDENT , ";" ;
ident_list    = IDENT , { "," , IDENT } ;
unit          = "day" | "days" | "week" | "weeks" | "month" | "months" ;
weekday       = "monday" | "tuesday" | "wednesday" | "thursday" | "friday" | "saturday" | "sunday" ;
```

Lexical rules:

- IDENT: a lower-case letter, then lower-case letters, digits or `_` (`flat_04`). No capitals, hyphens or
  umlauts. Keywords cannot be names: `arrangement member duty rotation duties order every starting
  assign to absence from cover by on`, the units and the weekdays.
- Names of the arrangement, members, duties and rotations are unique together.
- STRING: in double quotes, at least one character, no line break; `\"` and `\\` are the only escapes.
- POSINT: `1`, `2`, ... without leading zero. DATE: `YYYY-MM-DD`, a real calendar date.
- `#` starts a comment to the end of the line. Whitespace and line breaks are free.
- The three clauses of a rotation come in the order `duties`, `order`, `every`; the statements of the
  arrangement may come in any order, usual is members, duties, rotations, assignments, absences.
