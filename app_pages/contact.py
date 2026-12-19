"""Contact page: opens a pre-filled GitHub issue, plus FAQ."""

from urllib.parse import quote

import streamlit as st

from app_pages.common import goto, page_header

REPO_URL = "https://github.com/Manimohan05/Fuzzy_Invasive_Species_Risk_Assessment_Tool"
PAPER_URL = ("https://www.researchgate.net/publication/317406162_Novel_Fuzzy_Linguistic_based_"
             "Mathematical_model_to_assess_risk_of_Invasive_alien_plant_species")
CITATION = ("Peiris, Chakraverty, Perera and Ranwala (2017). Novel fuzzy linguistic based "
            "mathematical model to assess risk of invasive alien plant species. "
            "Applied Soft Computing, 59, 326–339.")


def render():
    page_header("Contact and questions", eyebrow="Help", lede=
                "Questions about the tool, a problem to report, or an idea for collaboration.")

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown(f"""
        ### Source code
        The code, issue tracker and discussions are in the
        [project's GitHub repository]({REPO_URL}).

        Bug reports, feature requests and pull requests are welcome.
        """)
    with col2:
        st.markdown(f"""
        ### Research paper
        {CITATION}

        [Read the paper on ResearchGate]({PAPER_URL})
        """)

    st.markdown("## Send a message")
    st.caption("This app has no mail server. Your message opens as a **public GitHub issue** on the "
               "project repository (a free GitHub account is needed), so do not include private "
               "information.")

    subject = st.selectbox(
        "Subject",
        ["Technical support", "Bug report", "Feature request", "Research collaboration",
         "General inquiry", "Feedback", "Other"],
    )
    title = st.text_input("Title", placeholder="Short summary of your message")
    message = st.text_area(
        "Message",
        placeholder="Describe your question or the problem in detail",
        height=150,
        help="Files can be attached on GitHub after the issue is opened.",
    )

    issue_url = (
        f"{REPO_URL}/issues/new"
        f"?title={quote(f'[{subject}] {title}'.strip())}&body={quote(message)}"
    )
    if title.strip() and message.strip():
        st.link_button("Open as a GitHub issue", issue_url, type="primary")
    else:
        st.caption("Enter a title and a message to continue.")

    st.markdown("## Frequently asked questions")

    with st.expander("How accurate are the risk assessments?"):
        st.markdown("""
        The tool implements the peer-reviewed models published in *Applied Soft Computing* (2017).
        In the paper, Model II matched the expert ratings of Sri Lanka's National Risk Assessment
        (NRA) for 25 of the 27 species used to build it, and for 8 of the 10 species held back for
        validation (see the Published results page). It has not been tested against field data or
        outside Sri Lanka; the Batch assessment page can compare the models with your own known
        ratings.

        The result supports a decision; it should be combined with expert judgement and local
        ecological knowledge.
        """)

    with st.expander("Can I use this tool for commercial purposes?"):
        st.markdown("Please ask the authors through the GitHub repository before any commercial or "
                    "institutional use.")

    with st.expander("How do I cite this research?"):
        st.code(CITATION, language=None)

    st.divider()
    if st.button("Back to home"):
        goto("home")
