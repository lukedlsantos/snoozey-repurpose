# Voice log

Only the person's own words go in "Their words". A line the kit drafted is
never stored there, even after they approve it: approved drafts go under
"Approved wording", marked as drafted. Newest first in every table. Every
skill that writes in this voice reads this file; `brand.py check` warns when a
draft reuses rejected wording.

## Their words

Captions they wrote, transcripts of their videos or voice notes, things they
said on a call. Copied exactly, with where it came from.

| date | source | their words, exactly | language |
| --- | --- | --- | --- |

## What the words show

Patterns seen in "Their words", each with the entries it comes from. Update
this as entries arrive; it is what `brand.md` "How it sounds" is written from.

## Approved wording

| date | wording | drafted by | approved for |
| --- | --- | --- | --- |

## Rejected wording

One phrase per row, as it appeared. `brand.py check` matches the wording
column.

| date | wording | why |
| --- | --- | --- |

## Stories they've OK'd

Personal stories the person agreed to tell, and where.

| date | story | where it can be used | limits |
| --- | --- | --- | --- |
