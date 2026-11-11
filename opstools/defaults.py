"""Single source of truth for era / session defaults used across models, engines and the CLI.

The sample layout models October 1953 on the SP Coast Division. A layout YAML can override
``session_date``, ``division_name``, ``chief_dispatcher`` and ``dispatcher_name``; everything
that renders a date or dispatcher name should read from the ``Layout`` (falling back to these).
"""

DEFAULT_SESSION_DATE = "OCTOBER 15, 1953"   # long form: switch lists, manifests, dispatching forms
DEFAULT_ISSUE_DATE = "OCT 15 1953"          # short form: empty car bills, bad order slips
DEFAULT_WAYBILL_DATE = "OCT 14 1953"        # short form: loaded waybills (billed the day before)
DEFAULT_ERA = "October 1953"
DEFAULT_TIMETABLE_EFFECTIVE = "SUNDAY, OCTOBER 11, 1953 AT 12:01 A.M."
DEFAULT_DIVISION_NAME = "Coast Division"
DEFAULT_CHIEF_DISPATCHER = "J. B. Barnes"
