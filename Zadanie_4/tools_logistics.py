import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

def get_documents_from_files(folder_path="documents"):
    """Extract the most recent documentation from session history
    
    Args:
        folder_path: The path to the folder containing the documents
    """
    # Convert to absolute path relative to this script's location
    if not os.path.isabs(folder_path):
        script_dir = Path(__file__).parent
        folder_path = script_dir / folder_path
    
    all_docs = []
    for file_name in os.listdir(folder_path):
        if file_name.endswith(".md"):
            file_path = os.path.join(folder_path, file_name)
            with open(file_path, 'r', encoding='utf-8') as f:
                doc_content = f.read()
                print(f"Document: {file_name}\nContent:\n{doc_content}\n{'-'*40}")
                all_docs.append(doc_content)
    return all_docs


def fill_declaration():
    
    pass