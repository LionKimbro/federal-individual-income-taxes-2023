Create a complete, self-contained Python script using only Tkinter and Canvas (no HTML, no external libs beyond standard library) that generates a rich, professional infographic: "Who Pays U.S. Federal Individual Income Tax? — Tax Year 2023".

Requirements:
- Window size around 1200x900 or larger, with clean white/very light background.
- **Center**: A prominent donut chart (or pie with hole) showing the four groups with exact percentages. Use solid colors only (no gradients within segments): Top 1% deep navy blue (#1e3a8a), Next 9% bright blue (#3b82f6), Next 40% teal (#10b981), Bottom 50% light green (#4ade80). Large bold percentage labels inside or beside segments. Title above: "Share of total federal individual income tax revenue".
- **Top section**: Main title in large bold font. Subtitle. Total revenue callout: "$2.18 Trillion".
- **Historical trend**: Small line chart (Top 1% share 2003–2023) placed nicely (e.g. bottom left or right), with clear points and labels showing increase over time.
- **Main table** or detailed labels below/aside the donut: Group, % of Tax Revenue, AGI Threshold (where applicable), brief description.
- **Draggable call-outs / annotations**: Implement simple mouse-drag functionality on text boxes or labels for:
  - Top 1% details box
  - Bottom 50% details box
  - Note: "$400k+ is not the same as Top 1%"
  - Other context boxes you think improve clarity
- Strong footnotes at bottom with full sources.
- Additional context boxes: Effective tax rate hints if space, AGI share comparison, etc.
- Overall layout: Balanced, professional, easy to screenshot. Plenty of white space. High contrast, readable fonts. No overlapping elements by default.
- Title the window appropriately. Add a "Save Screenshot" button if easy, but main goal is beautiful on-screen rendering.

Use the following exact data:

[main-breakdown-data.json]
[historical-1-percent-trend.json]
[additional-context-table-data.json]

Make the code well-commented and easy to run with `python infographic.py`. Prioritize aesthetic excellence and clarity for an X infographic.
