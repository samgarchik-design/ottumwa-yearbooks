import os
import re
import io
import fitz # PyMuPDF
import pandas as pd
from PIL import Image
import streamlit as st

# Configure Streamlit page
st.set_page_config(page_title="Ottumwa Yearbook Archive", layout="wide")

# Streamlit looks for yearbooks inside a folder named 'yearbooks' in your GitHub repository
YEARBOOK_DIR = "./yearbooks"

# Text Indexing (Cached so it only runs once to keep things fast)
@st.cache_resource
def load_and_index_archive():
    archive_index = []
    if os.path.exists(YEARBOOK_DIR):
        pdf_files = sorted([f for f in os.listdir(YEARBOOK_DIR) if f.lower().endswith(".pdf")])
        for fname in pdf_files:
            fpath = os.path.join(YEARBOOK_DIR, fname)
            try:
                doc = fitz.open(fpath)
                for pno in range(len(doc)):
                    txt = doc[pno].get_text("text")
                    if txt.strip():
                        archive_index.append({
                            "filename": fname,
                            "yearbook_name": fname.replace(".pdf", ""),
                            "filepath": fpath,
                            "page": pno + 1,
                            "text": txt
                        })
                doc.close()
            except Exception as e:
                st.warning(f"Skipping {fname}: {e}")
    return archive_index

# Display loading status
archive_index = load_and_index_archive()

# Streamlit Interface
st.title("📚 Ottumwa High School Yearbook Explorer")
st.markdown("Search across digitized history instantly.")

# Check if folder is empty
if not archive_index:
    st.warning("⚠️ No PDF yearbooks found. Ensure your PDF files are uploaded inside a folder named 'yearbooks' in your GitHub repository!")
else:
    st.success(f"✅ System ready! Loaded {len(os.listdir(YEARBOOK_DIR))} yearbooks ({len(archive_index):,} pages indexed).")

    # Layout Columns for input
    col1, col2 = st.columns([3, 1])
    with col1:
        query = st.text_input("🔍 Name or Search Term", placeholder="Enter a student, faculty, or club name...")
    with col2:
        match_case = st.checkbox("Match Case", value=False)

    if query.strip():
        flags = 0 if match_case else re.IGNORECASE
        escaped_query = re.escape(query.strip())
        results = []

        # Process matches
        for row in archive_index:
            text = row["text"]
            match = re.search(escaped_query, text, flags)
            if match:
                start = max(0, match.start() - 80)
                end = min(len(text), match.end() + 80)
                raw_snippet = text[start:end].replace("\n", " ").strip()

                # Create highlight HTML snippet
                highlighted = re.sub(
                    f"({escaped_query})",
                    r"<mark style='background-color: #ffeb3b; padding: 2px 5px; border-radius: 4px; font-weight: bold;'>\1</mark>",
                    raw_snippet,
                    flags=flags
                )

                results.append({
                    "Yearbook": row["yearbook_name"],
                    "Page": row["page"],
                    "Filepath": row["filepath"],
                    "Snippet": f"...{raw_snippet}...",
                    "highlighted_snippet": f"...{highlighted}..."
                })

        if results:
            st.markdown(f"Found **{len(results)}** match(es) across **{len(set(r['Yearbook'] for r in results))}** volume(s).")
            
            # Main workspace
            res_col, img_col = st.columns([3, 2])

            with res_col:
                st.markdown("### 📜 Search Results")
                for idx, r in enumerate(results):
                    st.markdown(f"""
                    <div style='background: #f8f9fa; border: 1px solid #e9ecef; border-left: 5px solid #2b6cb0; border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;'>
                        <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;'>
                            <span style='font-size: 15px; font-weight: 700; color: #1a202c;'>#{idx + 1} | 📖 {r['Yearbook']}</span>
                            <span style='background: #edf2f7; color: #4a5568; padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600;'>Page {r['Page']}</span>
                        </div>
                        <div style='font-family: Georgia, serif; font-size: 14px; color: #4a5568; line-height: 1.5;'>
                            {r['highlighted_snippet']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            with img_col:
                st.markdown("### 👁️ Scanned Page Viewer")
                preview_num = st.number_input("Preview Match #", min_value=1, max_value=len(results), value=1, step=1)
                
                # Load the page selected by user
                target = results[int(preview_num) - 1]
                try:
                    doc = fitz.open(target["Filepath"])
                    page = doc[target["Page"] - 1]
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
                    doc.close()
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    st.image(img, caption=f"{target['Yearbook']} - Page {target['Page']}", use_container_width=True)
                except Exception as e:
                    st.error(f"Error loading page preview: {e}")

            with st.expander("📊 Export / Table View"):
                df = pd.DataFrame(results)[["Yearbook", "Page", "Snippet"]]
                st.dataframe(df, use_container_width=True)
        else:
            st.info(f"No mentions found for '{query}'.")
