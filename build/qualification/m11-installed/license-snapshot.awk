# Reference-bound canonicalization of pkg 2.9.2's installed-license group_concat.
# argv[1]: archive snapshot with separate, unambiguous license identifiers.
# argv[2]: archive or installed snapshot. No other metadata line is transformed.
BEGIN { FS = "|" }
function bad() { invalid = 1 }
FNR == NR {
    if ($1 == "license") {
        value = substr($0, 9)
        # A comma-bearing archive identifier cannot be distinguished from grouping.
        if (NF != 2 || value == "" || value ~ /,/ || value ~ /^[[:space:]]|[[:space:]]$/ || expected[value]++) bad()
        count++
    }
    next
}
$1 != "license" { print; next }
{
    rows++
    if (NF != 2) { bad(); next }
    value = substr($0, 9)
    if (value == "" && count == 0) { empty++; next }
    number = split(value, tokens, ", ")
    if (number > 1) grouped++
    for (i = 1; i <= number; i++) {
        token = tokens[i]
        if (!(token in expected) || actual[token]++) bad()
        found++
    }
}
END {
    if (count != found || (grouped && rows != 1) || (empty && rows != 1)) bad()
    if (invalid) {
        print "License metadata is ambiguous, incomplete or differs from the frozen archive." > "/dev/stderr"
        exit 1
    }
    for (value in expected) print "license|" value
}
