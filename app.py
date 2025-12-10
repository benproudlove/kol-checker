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
        score += min((citations ** 0.5), 40)  # sqrt for scaling

    return min(int(score), 100)

def suggest_similar_academics(profile):
    """Suggests similar academics based on co-authors and interests."""
    suggestions = []

    # Add co-authors first
    for coauthor in profile.get("coauthors", [])[:5]:
        suggestions.append({
            "name": coauthor.get("name"),
            "affiliation": coauthor.get("affiliation", "Unknown"),
        })

    # Add people from same topics (approximate method)
    interests = set(profile.get("interests", []))

    if interests:
        topic = next(iter(interests))  # pick one interest
        # search academics on the same topic
        search = scholarly.search_authors(topic)
        for result in search:
            suggestions.append({
                "name": result.get("name"),
                "affiliation": result.get("affiliation", "Unknown"),
            })
            if len(suggestions) >= 10:
                break

    return suggestions[:10]

# ---------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------

st.title("📊 Academic KOL Checker (Google Scholar Version)")
st.write("Enter an academic's **name** OR **Google Scholar profile URL**.")

input_text = st.text_input("Name or Scholar URL")

if st.button("Analyse") and input_text.strip():
    try:
        # Decide if it's a URL or a name
        if "scholar.google.com" in input_text:
            author = fetch_profile_by_url(input_text)
        else:
            author = fetch_profile_by_name(input_text)

        if not author:
            st.error("No matching academic found. Try refining the name.")
            st.stop()

        # Load full profile
        profile = scholarly.fill(author)

        # Extract data
        name = profile.get("name", "Unknown")
        affiliation = profile.get("affiliation", "Unknown")
        h_index = profile.get("hindex")
        citations = profile.get("citedby", 0)
        interests = profile.get("interests", [])
        pubs = profile.get("publications", [])[:5]

        # Compute KOL Score
        kol_score = compute_kol_score(h_index, citations)

        # Display profile
        st.header(name)
        st.write(f"**Affiliation:** {affiliation}")
        st.write(f"**h-index:** {h_index}")
        st.write(f"**Total citations:** {citations}")
        st.write(f"**Research interests:** {', '.join(interests) if interests else 'None listed'}")

        st.subheader("⭐ KOL Score")
        st.metric("KOL Score (0–100)", kol_score)

        # Top publications
        st.subheader("📄 Top Publications")
        for pub in pubs:
            st.write(f"- {pub.get('bib', {}).get('title', 'Unknown Title')}")

        # Suggestions
        st.subheader("🔍 Similar Academics")
        suggestions = suggest_similar_academics(profile)

        if suggestions:
            for s in suggestions:
                st.write(f"- **{s['name']}**, {s['affiliation']}")
        else:
            st.write("No similar academics found.")

    except Exception as e:
        st.error(f"Error: {e}")
