# Public branding provenance

Retrieved 2026-12-17 from BlueCrest Capital Management's public website:

- Website: https://www.bluecrestcapital.com/
- Original GIF: https://www.bluecrestcapital.com/images/logo_whitetext%20bluebackground.gif
- Stylesheet: https://www.bluecrestcapital.com/css/redress-secure.css
- Local unchanged asset: `assets/branding/bluecrest-logo.gif`.

The stylesheet was fetched during implementation. `.site-header`, `.site-menu`
and `.site-footer` use `#023B6A`; the body uses `#243F74` with `#FFFFFF` text.
These are observed public website colours, not an official brand manual.
The original GIF is 173×52 pixels and remains unchanged.
The logo is rendered locally with its original proportions, never hotlinked.
The collapsed-sidebar toolbar icon places those unchanged GIF bytes on a navy SVG
backing, so transparent pixels do not leave white lettering on the light toolbar.
This is display framing, not a redesigned or substituted logo asset.
The supported `st.logo` API supplies sidebar branding and a small scoped HTML
header repeats the original GIF without targeting generated framework classes.

Our prototype design choices are light surfaces `#F4F7FB`/`#FFFFFF`, text
`#17263C`, borders `#DCE3ED`, and a teal secondary chart series. These improve
chart readability and are not claimed as corporate branding. Tokens live in
`design.py`; supported Streamlit theme values live in `.streamlit/config.toml`.
Status words accompany colour; framework controls and errors remain visible.
The subtitle states “Technical assessment prototype” and the dashboard explicitly
identifies synthetic data and no affiliation. This interface makes no claim to
represent the company's internal systems.
