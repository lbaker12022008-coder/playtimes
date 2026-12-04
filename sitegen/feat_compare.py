"""Owner's Dec 2026 redesign, compare part. New CSS for this feature goes in COMPARE_CSS,
which page() writes into every page head after the main stylesheet. New helpers and
browser JavaScript for this feature live here too, so parallel work never collides."""

COMPARE_CSS = """
/* /compare draws its two games as one line graph (dayGraph with a second series).
   The box holds the graph's own shape before data.json lands, so nothing under it
   jumps when the lines arrive; dayGraph's viewBox is 720x320. */
#cmp #bars{aspect-ratio:720/320;margin-top:10px}
#cmp .legend{margin-top:12px}
/* The readout is the hour plus one line per game, so it keeps room for all three
   from the start and does not grow when the resting text is written. */
#cmp #readout{min-height:4.9em;font-size:.98rem;line-height:1.6}
/* Chrome draws its focus ring on a clicked SVG even though :focus-visible is false,
   so a mouse drag left a box round the graph. Only the keyboard gets the ring. */
#cmp .graph:focus{outline:none}
#cmp .graph:focus-visible{outline:3px solid var(--acc);outline-offset:3px;border-radius:6px}
.cmpk{display:block}
.cmpk i{display:inline-block;width:14px;height:10px;border-radius:3px;margin-right:7px}
.chtip .cmpk{display:block}
/* A phone has room for the share but not the words around it; the note under the
   answer already says what 100% means. */
@media(max-width:620px){#cmp #readout{min-height:4.9em;font-size:.92rem}.cmpk .cmpw{display:none}}
"""
