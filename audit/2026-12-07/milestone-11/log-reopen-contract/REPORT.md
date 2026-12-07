# M11 log-reopen contract clarification

Follow-up to 62c7ec829: routine output-log reopening signals the owning daemon(8), and uses qualified USR1 for Nginx/FPM. It does not send HUP to a station frontend. The existing Icecast adapter explicitly withholds a qualified safe reload contract; its own configured 10000 KiB log-size rotation remains in force. There is no reason to reload Icecast merely to reopen the separate daemon output file.

The focused real daemon/sleep control confirms a frontend-labelled owned service remains alive with identical owner/child identities and no log-reopen error. This is a lifecycle control test, not a new Icecast reload qualification. The existing Nginx/FPM integration evidence and all prior milestone assertions remain unchanged.
