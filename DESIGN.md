# Recount interface notes

Task: a student or reviewer opens a report and sees which reported statistics do not add up, where they are, and why.
What a judge should see in 3 minutes: the flagged rows with the original sentence and the recomputed p-value, next to what the same model claimed when asked to find the errors by itself.

Starting point: a review tool in the spirit of a marking pen on a printed paper, laid out like a working app (Stripe dashboard tables), not a landing page.

- Type: IBM Plex Sans 400/500/600 for text, IBM Plex Mono 400/500 for every number (tabular, right-aligned). Four sizes: 13, 15, 19, 28 px.
- Colour: ink #1B1F2A (text, left rail), paper #F4F2EC (page), white #FFFFFF (table surface), rule #DAD6CC.
  Accent: red pen #B3261E for "does not add up". Green #2F6B4F for "adds up". Grey #6B6F7A for "not checked".
  States also carry a word and a mark, never colour alone.
- Radius: 4 px (controls), 8 px (panels). Spacing: 4, 8, 12, 16, 24, 32.
- Layout: left rail (documents and "check your own"), main table, right column "the model on its own". Below 900 px the rail becomes a select and the right column moves under the table.
- Synthetic data is labelled in three places: the top bar, the sample list, and the document header.
