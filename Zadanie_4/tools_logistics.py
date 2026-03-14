import os
import sys
from pathlib import Path
from datetime import datetime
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
    """Fill the railway logistics declaration with required data
    
    Returns:
        dict: Complete declaration with all required fields
    """
    declaration = {
        "sender_id": "450202122",
        "origin": "Gdańsk",
        "destination": "Żarnowiec",
        "weight_kg": 2800,
        "budget_pp": 0,
        "contents": "kasety z paliwem do reaktora"
    }
    return declaration

def save_declaration_to_file(declaration=None, session_id="default"):
    """Save the declaration to a markdown file in the documents folder
    
    Args:
        declaration: The declaration data to save (if None, will call fill_declaration())
        session_id: The session ID to use in the file name
    """
    # If no declaration provided, generate it
    if declaration is None:
        declaration = fill_declaration()
    
    file_name = f"declaration-{session_id}.md"
    file_path = Path(__file__).parent / "documents" / file_name
    
    # Get current date
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write("\n```\n")
        f.write("SYSTEM PRZESYŁEK KONDUKTORSKICH - DEKLARACJA ZAWARTOŚCI\n")
        f.write("======================================================\n")
        f.write(f"DATA: {current_date}\n")
        f.write(f"PUNKT NADAWCZY: {declaration['origin']}\n")
        f.write("------------------------------------------------------\n")
        f.write(f"NADAWCA: {declaration['sender_id']}\n")
        f.write(f"PUNKT DOCELOWY: {declaration['destination']}\n")
        f.write("TRASA: X-01\n")
        f.write("------------------------------------------------------\n")
        f.write("KATEGORIA PRZESYŁKI: A\n")
        f.write("------------------------------------------------------\n")
        f.write(f"OPIS ZAWARTOŚCI (max 200 znaków): {declaration['contents']}\n")
        f.write("------------------------------------------------------\n")
        f.write(f"DEKLAROWANA MASA (kg): {declaration['weight_kg']}\n")
        f.write("------------------------------------------------------\n")
        f.write("WDP: 4\n")
        f.write("------------------------------------------------------\n")
        f.write("UWAGI SPECJALNE: BRAK\n")
        f.write("------------------------------------------------------\n")
        f.write(f"KWOTA DO ZAPŁATY: {declaration['budget_pp']} PP\n")
        f.write("------------------------------------------------------\n")
        f.write("OŚWIADCZAM, ŻE PODANE INFORMACJE SĄ PRAWDZIWE.\n")
        f.write("BIORĘ NA SIEBIE KONSEKWENCJĘ ZA FAŁSZYWE OŚWIADCZENIE.\n")
        f.write("======================================================\n")
        f.write("```\n")
    
    print(f"Declaration saved to {file_path}")
    return file_path