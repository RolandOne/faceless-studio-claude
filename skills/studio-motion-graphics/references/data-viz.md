# Data visualisation

## Before drawing

- Record the dataset in `facts.md`: publisher, table or series, date, units, licence. Save the exact values used as `assets/data.json` and add it to the rights ledger.
- Decide the one comparison the chart exists to show. Remove series that do not serve it.

## Choosing a form

| The point is | Use |
| --- | --- |
| Change over time | Line, or bars for few periods |
| Ranking | Horizontal bars, sorted |
| Part of a whole | Stacked bar or a simple proportion grid; avoid pies with many slices |
| Relationship | Scatter |
| A single striking number | Big figure with one line of context |

## Honest charts

- Bar charts start at zero. If a line chart's axis does not, show the break.
- Keep the scale fixed while the chart animates, unless the change of scale is the story and is shown.
- Label units on the axis and the source on screen or in the description.
- Do not smooth, extrapolate or round in a way that changes the reading.

## Building with the narration

- Draw the axes first, then reveal each series or bar on the word that names it.
- Animate a value by growing from the baseline with easing; count a number up over the same frames.
- Highlight the bar or point being discussed and dim the rest.
- Hold the finished chart for at least a second and a half before the next beat.

## Legibility at phone size

- Few tick labels. Large type. Direct labels beside lines instead of a legend.
- Colours from the channel palette, with enough contrast between series; do not rely on red versus green alone.
- Check a still at phone width before rendering.

## Check

Compare every plotted value in a still against `assets/data.json`. A chart that looks right can still be wrong by a row.
