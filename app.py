import streamlit as st
from scholarly import scholarly
import re

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------

def extract_user_id(url: str):
    """Extracts the Google Scholar user ID from a profile URL."""
    match = re.search(r"user=([\w-]+)", url)
    return match.group(1) if match else None


def fetch_profile_by_url(url: str):
    """Fetch an author profile using a Google Scholar URL."""
    user_id = extract_user_id(url)
    if not user_id:
        raise ValueError("Invalid Google Scholar profile URL.")

    return scholarly.search_author_id(user_id)


def fetch_profile_by_name(name: str):
    """Fetch the first matching Scholar profile for a given name."""
    search = scholarly.search_author(name)
    try:
        return next(search)
    except StopIteration:
        return None


def compute_kol_score(h_index, citations):
    """Simple KOL score based on h-index and total citations."""
    score = 0
    if h_index:
        score += min(h_index * 2, 60)
    if citations:
        score += min((citations ** 0.5), 40)  # sqrt scaling

    return min(int(score), 100)


# ---------------------------------------------------------
# Similar Academic Recommendation Engine
# ---------------------------------------------------------

def suggest_similar_academics(profile):
    """
    Suggests similar academics using:
    1. Co-authors (top 5)
    2. Topic-based author extraction via publication search (top 5)
    """

    suggestions = []

    # ---------------------------------------------------------
    # 1️⃣ Add Co-authors (most relevant)
    # ---------------------------------------------------------
    coauthors = profile.get("coauthors", [])
    for coauthor in coauthors[:5]:
        suggestions.append({
            "name": coauthor.get("name"),
            "affiliation": coauthor.get("affiliation", "Unknown"),
            "source": "Co-author"
        })

    # ---------------------------------------------------------
    # 2️⃣ Topic-based academic suggestions from publications
    # ---------------------------------------------------------
    interests = profile.get("interests", [])

    if interests:
        topic = interests[0]  # use the primary research area

        try:
            pub_search = scholarly.search_pubs(topic)
            count = 0

            for pub in pub_search:
                bib = pub.get("bib", {})
                authors_raw = bib.get("author", "")

                for name in authors_raw.split(","):
                    cleaned = name.strip()

                    # Avoid duplicates
                    if cleaned and cleaned not in {s["name"] for s in suggestions}:
                        suggestions.append({
                            "name": cleaned,
                            "affiliation": "Unknown",
                            "source": f"Topic match: {topic}"
                        })
                        count += 1

                        if count >= 5:
                            break

                if count >= 5:
                    break

        except Exception:
            pass  # Safe fail if topic search fails

    return suggestions[:10]


# ---------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------

st.title("📊 Academic KOL Checker (Google Scholar Version)")
st.write("Enter an academic's **name** OR **Google Scholar profile URL**.")

input_text = st.text_input("Name or Scholar URL")

# Main Action
if st.button("Analyse") and input_text.strip():
    try:
        # Decide whether input is a URL
        if "scholar.google.com" in input_text:
            author = fetch_profile_by_url(input_text)
        else:
            author = fetch_profile_by_name(input_text)

        if not author:
            st.error("No matching academic found. Try refining the name.")
            st.stop()

        # Load full profile
        profile = scholarly.fill(author)

        # Extract key fields
        name = profile.get("name", "Unknown")
        affiliation = profile.get("affiliation", "Unknown")
        h_index = profile.get("hindex")
        citations = profile.get("citedby", 0)
        interests = profile.get("interests", [])
        publications = profile.get("publications", [])[:5]

        # Compute KOL Score
        kol_score = compute_kol_score(h_index, citations)

        # ---------------------------------------------------------
        # Display Profile Information
        # ---------------------------------------------------------

        st.header(name)
        st.write(f"**Affiliation:** {affiliation}")
        st.write(f"**h-index:** {h_index}")
        st.write(f"**Total citations:** {citations}")
        st.write(f"**Research interests:** {', '.join(interests) if interests else 'None listed'}")

        st.subheader("⭐ KOL Score")
        st.metric("KOL Score (0–100)", kol_score)

        # ---------------------------------------------------------
        # Publications
        # ---------------------------------------------------------
        st.subheader("📄 Top Publications")
        for pub in publications:
            title = pub.get("bib", {}).get("title", "Unknown Title")
            st.write(f"- {title}")

        # ---------------------------------------------------------
        # Similar Academics
        # ---------------------------------------------------------
        st.subheader("🔍 Similar Academics")

        suggestions = suggest_similar_academics(profile)

        if suggestions:
            for s in suggestions:
                st.write(f"- **{s['name']}** — {s['affiliation']}  _({s['source']})_")
        else:
            st.write("No similar academics found.")

    except Exception as e:
        st.error(f"Error: {e}")
