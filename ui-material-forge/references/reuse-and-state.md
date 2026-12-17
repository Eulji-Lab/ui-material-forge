# Reuse across screens and states

Start with the decision a player makes. In a shop, they compare offers. In an inventory, they find the equipped item. In an upgrade dialog, they confirm the target and cost. Keep familiar frame construction, light direction and type roles while moving emphasis to the relevant decision.

## Choose the smallest useful change

| Need | Try first | Check before sharing |
| --- | --- | --- |
| A longer label | Same family, wider node, adjusted text slot | Cap proportions, safe padding, translated text, focus ring |
| A larger panel | Same 9-slice family with fresh content bounds | Clear interior, undistorted corners, readable visual hierarchy |
| A themed surface | Same base with local face and rim parameters | Contrast, unchanged gems and icons, consistent grain scale |
| A unique identity | Add a separate crest, illustration or header | Remove it once and compare what players lose |
| A distinct interaction state | Pair visual emphasis with a meaningful symbol or label | Selection, ownership, availability and focus remain distinguishable |

Use the same family identifier across scenes for changes that should propagate together. A similar appearance alone is weak evidence for sharing. If two elements must evolve independently, keep distinct semantics even when their underlying pixels can share atlas storage.

## Keep data out of the art

Record the parent control, local bounds and meaning of each price, count, icon and text field. The engine supplies the value, localized font, interaction and accessible name. A disabled purchase button can preserve the frame and price while explaining why the action is unavailable. A selection outline should remain visible over every rarity decoration. Reserve room for focus and press feedback outside the text area.

Review a real path from selection to confirmation, cancellation and return. Check that the highlighted item matches the action target, that a repeated click cannot duplicate a transaction and that theme changes preserve the selection and balance. Only report behavior exercised in the target runtime.

## Prove a shared edit

Read `comparison.json` for the scenes that use a family. Keep a baseline, change one shared layer, remeasure affected coordinates and record the new layer hash in a separate recipe. Rebuild all declared scenes. Compare every expected instance and inspect the union of their bounds for unintended changes outside the affected parts. Restore the previous recipe and art, rebuild and compare pixels. Include the untouched screen or region as a control. A shared family saves maintenance only if this check is reliable.
