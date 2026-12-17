"""Observed public website colours and separate prototype design choices."""

from pathlib import Path

NAVY = "#023B6A"
BLUE = "#243F74"
BACKGROUND = "#F4F7FB"
TEXT = "#17263C"
BORDER = "#DCE3ED"
CHART_COLOURS = (BLUE, "#007C83", "#876335", "#7154A1")
LOGO = Path("assets/branding/bluecrest-logo.gif").resolve()


def header(st):
    if LOGO.is_file():
        # The public raster is kept at its natural size; this scoped element does
        # not target Streamlit's generated classes or alter accessibility controls.
        import base64

        encoded = base64.b64encode(LOGO.read_bytes()).decode()
        # The GIF has transparent background pixels. The collapsed sidebar logo
        # otherwise puts its white lettering on the light application toolbar.
        badge = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="173" height="52" viewBox="0 0 173 52">'
            f'<rect width="173" height="52" rx="4" fill="{NAVY}"/>'
            f'<image href="data:image/gif;base64,{encoded}" width="173" height="52"/></svg>'
        )
        st.logo(str(LOGO), size="large", icon_image=badge)
        st.html(
            f'<header style="background:{NAVY};padding:16px 24px;border-radius:6px">'
            f'<img src="data:image/gif;base64,{encoded}" alt="BlueCrest Capital Management" '
            'style="max-width:100%;width:173px;height:auto"></header>'
        )
    st.title("BlueCrest Market Explorer")
    st.caption("Technical assessment prototype")
    st.caption("SYNTHETIC DATA · Educational technical assignment · No affiliation with BlueCrest")
