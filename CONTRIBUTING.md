# Contributing

Thank you for wanting to help. This repository shows how the plugin is built, so that a technical person can review it and a business with another bank can ask for, or volunteer, a bank profile. It holds no client data and it never will. Please read this page before you open an issue or a pull request.

## The one rule

Never post a real statement, a real row, a name, an account number, an amount or a narration (the description text a bank prints beside a row). Not in an issue, not in a pull request, not in a comment, not in a screenshot, and not with parts hidden, blacked out or blurred. Hidden parts are sometimes recoverable, and anything posted in public can be copied and kept even after you delete it.

## Adding a bank

A bank profile is built from the layout of a file, never from its rows. To ask for your bank, or to volunteer one, send these five things and nothing else:

1. The file type, for example PDF, Excel or CSV.
2. How many rows sit above the table of transactions. A number only.
3. The column headers exactly as the bank prints them, in the same order.
4. The date format as a pattern, with one invented example of the same shape. For example: the pattern is dd Mon yyyy and the invented example is 07 Mar 2031.
5. The rule for the opening and closing balance: where each one is stated in the file, or how it is worked out from the first and last row. Describe the rule in words. Give no figure.

Open an issue titled "Bank profile: <bank name>" and put the five items in it. Nothing in the title or the body may be a real row.

The maintainer builds the profile against that layout and tests it on invented data. If a question can only be answered by looking at a real row, the maintainer will ask you to describe its shape in words, for example "a number with commas for thousands and two decimals", and will not ask you to paste it.

## If you have real statements

Run the plugin on your own computer. Share only counts and a pass or fail for each check, for example "1,200 rows, 6 of 6 checks passed" or "check 3 failed". This is the same rule we follow for our own real runs. Do not share the plugin's output files, because they hold your rows.

## If a real row is posted by mistake

The maintainer will:

1. Close the issue or pull request at once.
2. Ask the person who posted it to delete it, and to remove its edit history if the platform allows.
3. Report it to the platform (GitHub) so that it can be removed.
4. Not quote it anywhere.

If the mistake is yours, say so quickly. It is much easier to put right when it is caught early.

## Other help

Fixes to wording and documentation, and tests that use invented data, are welcome as pull requests. Keep every example invented.
