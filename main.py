import streamlit as st
from db import init_db, index_emojis, search_emojis
from utils import load_model, build_emoji_dataset

# Page configuration
st.set_page_config(
    page_title="Emoji Search",
    page_icon="🔍",
    layout="centered"
)

# Custom CSS for styling
st.markdown("""
<style>
    .main-title {
        text-align: center;
        font-size: 3rem;
        margin-bottom: 0;
    }
    .subtitle {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    .emoji-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        color: white;
        transition: transform 0.2s;
    }
    .emoji-card:hover {
        transform: translateY(-2px);
    }
    .emoji-display {
        font-size: 4rem;
        text-align: center;
    }
    .emoji-description {
        text-align: center;
        font-size: 1rem;
        opacity: 0.9;
        margin-top: 0.5rem;
    }
    .similarity-score {
        text-align: center;
        font-size: 0.8rem;
        opacity: 0.7;
        margin-top: 0.5rem;
    }
    .stTextInput > div > div > input {
        font-size: 1.2rem;
        padding: 0.75rem;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<h1 class="main-title">🔍 Emoji Search</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Find the perfect emoji using natural language</p>', unsafe_allow_html=True)

# Initialize model and database (cached)
@st.cache_resource(show_spinner="Loading AI model...")
def load_resources():
    model = load_model()
    return model

@st.cache_resource(show_spinner="Building emoji database...")
def setup_database(_model):
    db = init_db("emoji_vectors.db")  # Persistent file database
    
    # Check if already indexed
    count = db.execute("SELECT COUNT(*) FROM emojis").fetchone()[0]
    if count == 0:
        emojis = build_emoji_dataset()
        index_emojis(db, _model, emojis)
    else:
        print(f"Database already has {count} emojis, skipping indexing")
    
    return db

# Load resources
model = load_resources()
db = setup_database(model)

# Search input
query = st.text_input(
    "What emoji are you looking for?",
    placeholder="e.g., happy celebration, sad crying, love hearts...",
    label_visibility="collapsed"
)

# Number of results slider
col1, col2 = st.columns([3, 1])
with col2:
    k = st.slider("Results", min_value=1, max_value=20, value=5)

# Search and display results
if query:
    with st.spinner("Searching..."):
        results = search_emojis(db, model, query, k=k)
    
    if results:
        st.markdown(f"### Results for \"{query}\"")
        
        # Display results in columns
        cols = st.columns(min(len(results), 5))
        
        for idx, (emoji_char, description, distance) in enumerate(results):
            col_idx = idx % 5
            with cols[col_idx]:
                # Calculate similarity score (L2 distance for normalized vectors is 0-2)
                similarity = max(0, (1 - distance / 2)) * 100
                
                st.markdown(f"""
                <div class="emoji-card">
                    <div class="emoji-display">{emoji_char}</div>
                    <div class="emoji-description">{description[:50]}{'...' if len(description) > 50 else ''}</div>
                    <div class="similarity-score">Match: {similarity:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
        
        # If more than 5 results, show the rest below
        if len(results) > 5:
            st.markdown("---")
            remaining_cols = st.columns(min(len(results) - 5, 5))
            for idx, (emoji_char, description, distance) in enumerate(results[5:]):
                col_idx = idx % 5
                with remaining_cols[col_idx]:
                    similarity = max(0, (1 - distance / 2)) * 100
                    st.markdown(f"""
                    <div class="emoji-card">
                        <div class="emoji-display">{emoji_char}</div>
                        <div class="emoji-description">{description[:50]}{'...' if len(description) > 50 else ''}</div>
                        <div class="similarity-score">Match: {similarity:.1f}%</div>
                    </div>
                    """, unsafe_allow_html=True)
    else:
        st.warning("No emojis found. Try a different search term!")
else:
    st.info("👆 Type something above to search for emojis!")

# Footer
st.markdown("---")
st.markdown(
    "<p style='text-align: center; color: #888; font-size: 0.8rem;'>"
    "Powered by semantic search with sentence-transformers & sqlite-vec"
    "</p>",
    unsafe_allow_html=True
)
