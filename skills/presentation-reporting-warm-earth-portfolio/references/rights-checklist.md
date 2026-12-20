# Rights checklist for a portfolio

This Skill records what you declare about each work and stops when something is missing. It is a self-check, not legal advice, and it cannot read your contracts. Go through this list before you share the deck.

## Your own work

- You made it, and no employer or client contract assigns it to someone else: `own_work`.
- Work made as an employee often belongs to the employer. If you want to show it, ask, and treat it as `client_work` with a `permission_note`.

## Client work

- Find the clause or message that lets you show the work. Write who agreed and when in `permission_note`, for example "Email from the owner, 12 March 2025".
- Ask whether you may name the client. Only then add them to `record.clients` with `named_with_permission: true`.
- Show the released version. Leave out unreleased variants, prices, internal figures and anything marked confidential.

## Work under a confidentiality agreement

- Without written clearance, leave the work out. The run stops with `NDA_NOT_CLEARED`.
- With clearance, set `status` to `under_nda`, `nda_cleared` to `true` and describe the clearance in `permission_note`, including its limits (for example "photographs only, client not named").
- Keep to those limits in the text: do not name what you agreed not to name.

## Pictures

- Your own photographs and drawings: `source: own`.
- Pictures taken by someone else: `client_supplied` or `licensed`, with a `credit`.
- A recognisable person in a picture: get their consent first, then set `people: true` and `likeness_consent: true`. The same applies to your portrait if someone else could object to its use; set `consent: true`.
- Pictures made with an AI image tool: set `ai_generated: true` so that the slide says so. Do not present generated pictures as photographs of real work.

## Truthful content

- Titles, roles, dates, clients, exhibitions and awards must be true and checkable. State your actual role on team projects.
- An award belongs in `record.recognition` with its year and issuer.
- Describe the work, not your rank: wording such as "world's best" is refused.

## Before sending

- Open the audit report and read the rights ledger once more.
- Keep the written permissions where you can find them.
- If a permission is withdrawn later, remove the work and export again.
